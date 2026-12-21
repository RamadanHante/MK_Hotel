"""All order business rules. The browser is never trusted for prices, users or time."""
import hashlib
import json
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import delete as sql_delete, func, or_, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.models.entities import (
    Approval, AuditLog, FoodItem, IdempotencyKey, Order, OrderCombination, OrderCounter, OrderItem, User,
)
from app.repositories import orders as repo
from app.schemas.api import CombinationIn, OrderCreateIn, OrderDeleteIn, OrderUpdateIn
from app.services import audit
from app.utils.common import iso, label, money

EDIT_WINDOW = timedelta(minutes=30)
ORDER_MAINTENANCE_LOCK_ID = 727275


def db_now(db: Session):
    return db.scalar(select(func.clock_timestamp()))


def permission(order: Order, user: User, now) -> tuple[bool, str | None]:
    """May this user edit/delete this order right now?"""
    if order.deleted_at:
        return False, "This order has been deleted."
    if user.role == "admin":
        return True, None
    if order.creator_id != user.id:
        return False, f"Only {order.creator.username} or the administrator can change this order."
    if now - order.created_at >= EDIT_WINDOW:
        return False, "The 30-minute window has ended. Ask the administrator to change this order."
    return True, None


def serialize(order: Order, user: User, now) -> dict:
    allowed, reason = permission(order, user, now)
    combos = []
    for combo in order.combinations:
        items = [{"food_id": i.food_item_id, "name": i.food_name_snapshot,
                  "unit_price": money(i.unit_price_snapshot), "quantity": i.quantity,
                  "subtotal": money(i.subtotal)} for i in combo.items]
        combos.append({"number": combo.combination_number, "items": items,
                       "subtotal": money(sum(i.subtotal for i in combo.items))})
    return {
        "id": order.id,
        "number": order.sequential_order_number,
        "label": label(order.sequential_order_number),
        "status": order.status,
        "total": money(order.total_amount),
        "version": order.version,
        "creator": order.creator.username,
        "created_at": iso(order.created_at),
        "updated_at": iso(order.updated_at),
        "combinations": combos,
        "approvals": [{"username": a.user.username, "approved_at": iso(a.approved_at)}
                      for a in order.approvals],
        "can_edit": allowed,
        "can_delete": allowed,
        "can_approve": not order.deleted_at and all(a.user_id != user.id for a in order.approvals),
        "permission_message": reason,
        "editable_until": iso(order.created_at + EDIT_WINDOW),
        "deleted_at": iso(order.deleted_at),
        "deleted_by": order.deleted_by.username if order.deleted_by else None,
        "delete_reason": order.delete_reason,
    }


def snapshot(order: Order) -> dict:
    """What the audit log keeps about an order."""
    return {
        "label": label(order.sequential_order_number),
        "status": order.status,
        "total": money(order.total_amount),
        "creator": order.creator.username,
        "combinations": [[{"name": i.food_name_snapshot, "quantity": i.quantity,
                           "unit_price": money(i.unit_price_snapshot)} for i in c.items]
                         for c in order.combinations],
    }


def _build_combinations(db: Session, combos: list[CombinationIn],
                        kept: dict[int, tuple[str, Decimal]]) -> tuple[list[OrderCombination], Decimal]:
    """Price every line on the server. `kept` holds the snapshots already on an edited order."""
    wanted = {item.food_id for combo in combos for item in combo.items}
    foods = {f.id: f for f in db.scalars(select(FoodItem).where(FoodItem.id.in_(wanted))).unique()}
    result, total = [], Decimal("0")
    for number, combo in enumerate(combos, start=1):
        quantities: dict[int, int] = {}
        for item in combo.items:
            quantities[item.food_id] = quantities.get(item.food_id, 0) + item.quantity
        lines = []
        for food_id, quantity in quantities.items():
            if quantity > 999:
                raise AppError(422, "invalid_quantity", "A quantity cannot be more than 999.")
            if food_id in kept:
                name, price = kept[food_id]
            else:
                food = foods.get(food_id)
                if food is None:
                    raise AppError(422, "missing_food", "A selected food item no longer exists.")
                if not food.is_active:
                    raise AppError(422, "inactive_food", f"{food.name} is no longer available.")
                name, price = food.name, food.price
            subtotal = price * quantity
            total += subtotal
            lines.append(OrderItem(food_item_id=food_id, food_name_snapshot=name,
                                   unit_price_snapshot=price, quantity=quantity, subtotal=subtotal))
        result.append(OrderCombination(combination_number=number, items=lines))
    if total >= Decimal("10000000000"):
        raise AppError(422, "total_too_large", "This order total is too large.")
    return result, total


def create(db: Session, user: User, data: OrderCreateIn, key: str) -> tuple[Order, bool]:
    """Returns (order, created). A retried request with the same key returns the first order."""
    # Shared lock lets concurrent orders run in parallel while blocking bulk reset/purge.
    db.execute(select(func.pg_advisory_xact_lock_shared(ORDER_MAINTENANCE_LOCK_ID)))
    digest = hashlib.sha256(json.dumps(data.model_dump(), sort_keys=True).encode()).hexdigest()
    # A concurrent request with the same key waits here until the first one commits.
    claimed = db.execute(insert(IdempotencyKey).values(user_id=user.id, key=key, request_hash=digest)
                         .on_conflict_do_nothing().returning(IdempotencyKey.key)).first()
    if not claimed:
        existing = db.get(IdempotencyKey, (user.id, key))
        if existing.request_hash != digest:
            raise AppError(409, "idempotency_mismatch",
                           "This submission key was already used for a different order.")
        return repo.get(db, existing.order_id), False

    combos, total = _build_combinations(db, data.combinations, kept={})
    number = db.scalar(update(OrderCounter).where(OrderCounter.id == 1)
                       .values(last_number=OrderCounter.last_number + 1)
                       .returning(OrderCounter.last_number))
    order = Order(sequential_order_number=number, creator_id=user.id, total_amount=total,
                  combinations=combos)
    db.add(order)
    db.flush()
    db.execute(update(IdempotencyKey).where(
        IdempotencyKey.user_id == user.id, IdempotencyKey.key == key).values(order_id=order.id))
    order = repo.get(db, order.id)
    audit.record(db, user, "order.created", "order", order.id, new=snapshot(order))
    db.commit()
    return repo.get(db, order.id), True


def _locked(db: Session, order_id: int) -> Order:
    db.execute(select(func.pg_advisory_xact_lock_shared(ORDER_MAINTENANCE_LOCK_ID)))
    order = repo.get(db, order_id, lock=True)
    if order is None or order.deleted_at:
        raise AppError(404, "order_not_found", "This order no longer exists.")
    return order


def _check_change(db: Session, order: Order, user: User, version: int) -> None:
    allowed, reason = permission(order, user, db_now(db))
    if not allowed:
        raise AppError(403, "not_permitted", reason)
    if order.version != version:
        raise AppError(409, "version_conflict",
                       "Someone else changed this order. Review the latest version and try again.",
                       {"current_version": order.version})


def edit(db: Session, user: User, order_id: int, data: OrderUpdateIn) -> Order:
    order = _locked(db, order_id)
    _check_change(db, order, user, data.version)
    before = snapshot(order)
    kept = {i.food_item_id: (i.food_name_snapshot, i.unit_price_snapshot)
            for c in order.combinations for i in c.items}
    combos, total = _build_combinations(db, data.combinations, kept)
    order.combinations.clear()
    db.flush()
    order.combinations.extend(combos)
    order.total_amount = total
    order.version += 1
    order.updated_at = db_now(db)
    meta = None
    if get_settings().reset_approval_on_edit and order.approvals:
        meta = {"approvals_cleared": [a.user.username for a in order.approvals]}
        order.approvals.clear()
        order.status = "pending"
    db.flush()
    audit.record(db, user, "order.edited", "order", order.id, before, snapshot(order), meta)
    db.commit()
    return repo.get(db, order.id)


def delete(db: Session, user: User, order_id: int, data: OrderDeleteIn) -> Order:
    order = _locked(db, order_id)
    _check_change(db, order, user, data.version)
    before = snapshot(order)
    order.deleted_at = db_now(db)
    order.deleted_by_id = user.id
    order.delete_reason = data.reason
    order.version += 1
    audit.record(db, user, "order.deleted", "order", order.id, before, None, {"reason": data.reason})
    db.commit()
    return repo.get(db, order.id)


def approve(db: Session, user: User, order_id: int, version: int | None) -> tuple[Order, bool]:
    """Idempotent: approving twice keeps the first record."""
    order = _locked(db, order_id)
    if any(a.user_id == user.id for a in order.approvals):
        return order, False
    if version is not None and order.version != version:
        raise AppError(409, "version_conflict",
                       "This order changed after you saw it. Review it before approving.",
                       {"current_version": order.version})
    previous = order.status
    order.approvals.append(Approval(user_id=user.id))
    order.status = "approved"
    audit.record(db, user, "order.approved", "order", order.id, {"status": previous},
                 {"status": "approved"}, {"label": label(order.sequential_order_number)})
    db.commit()
    return repo.get(db, order.id), True


def _clear_orders_and_reset_counter(db: Session) -> tuple[int, int]:
    """Delete all orders, dependents and idempotency keys, then reset the order counter to 0."""
    counter = db.scalar(select(OrderCounter).where(OrderCounter.id == 1).with_for_update())
    if counter is None:
        counter = OrderCounter(id=1, last_number=0)
        db.add(counter)
        db.flush()
    previous_last_number = counter.last_number
    deleted_orders = db.scalar(select(func.count(Order.id))) or 0
    db.execute(sql_delete(OrderItem))
    db.execute(sql_delete(OrderCombination))
    db.execute(sql_delete(Approval))
    db.execute(sql_delete(IdempotencyKey))
    db.execute(sql_delete(Order))
    counter.last_number = 0
    return deleted_orders, previous_last_number


def delete_all_and_reset(db: Session, admin: User) -> dict:
    """Atomically delete all orders and reset numbering to 0 while preserving order audit history."""
    try:
        db.execute(select(func.pg_advisory_xact_lock(ORDER_MAINTENANCE_LOCK_ID)))
        deleted_orders, previous_last_number = _clear_orders_and_reset_counter(db)
        audit.record(
            db, admin, "orders.reset", "order", None,
            previous={"deleted_orders": deleted_orders, "last_number": previous_last_number},
            new={"last_number": 0},
            meta={"label": f"All orders ({deleted_orders})"},
        )
        db.commit()
        return {
            "deleted_orders": deleted_orders,
            "previous_last_number": previous_last_number,
            "last_number": 0,
        }
    except Exception:
        db.rollback()
        raise


def purge_all_history(db: Session) -> dict:
    """Atomically delete all orders, order-related audit history, and reset numbering to 0."""
    try:
        db.execute(select(func.pg_advisory_xact_lock(ORDER_MAINTENANCE_LOCK_ID)))
        deleted_orders, previous_last_number = _clear_orders_and_reset_counter(db)
        db.execute(text("SET LOCAL app.allow_audit_purge = 'true'"))
        deleted_audit_logs = db.execute(
            sql_delete(AuditLog).where(
                or_(AuditLog.entity_type == "order", AuditLog.action.like("order.%"))
            )
        ).rowcount or 0
        db.commit()
        return {
            "deleted_orders": deleted_orders,
            "deleted_audit_logs": deleted_audit_logs,
            "previous_last_number": previous_last_number,
            "last_number": 0,
        }
    except Exception:
        db.rollback()
        raise
