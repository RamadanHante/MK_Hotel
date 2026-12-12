"""Every figure is computed by the database from stored order lines.
Deleted (voided) orders are excluded from all totals and counted separately."""
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import Order, OrderCombination, OrderItem, User
from app.repositories.orders import date_filters
from app.utils.common import money


def _live(date_from, date_to):
    return [Order.deleted_at.is_(None), *date_filters(date_from, date_to)]


def overview(db: Session, date_from: date | None = None, date_to: date | None = None) -> dict:
    where = _live(date_from, date_to)
    by_status = {s: (c, t) for s, c, t in db.execute(
        select(Order.status, func.count(), func.sum(Order.total_amount))
        .where(*where).group_by(Order.status))}
    items = db.scalar(select(func.coalesce(func.sum(OrderItem.quantity), 0))
                      .join(OrderCombination, OrderCombination.id == OrderItem.combination_id)
                      .join(Order, Order.id == OrderCombination.order_id).where(*where))
    deleted_count, deleted_value = db.execute(
        select(func.count(), func.coalesce(func.sum(Order.total_amount), 0))
        .where(Order.deleted_at.is_not(None), *date_filters(date_from, date_to))).one()
    pending = by_status.get("pending", (0, 0))
    approved = by_status.get("approved", (0, 0))
    return {
        "total_orders": pending[0] + approved[0],
        "pending_orders": pending[0],
        "approved_orders": approved[0],
        "total_sales": money((pending[1] or 0) + (approved[1] or 0)),
        "pending_sales": money(pending[1]),
        "approved_sales": money(approved[1]),
        "items_sold": int(items),
        "deleted_orders": deleted_count,
        "deleted_value": money(deleted_value),
    }


def food_sales(db: Session, date_from: date | None, date_to: date | None) -> list[dict]:
    rows = db.execute(
        select(OrderItem.food_item_id, func.max(OrderItem.food_name_snapshot),
               func.sum(OrderItem.quantity), func.sum(OrderItem.subtotal),
               func.count(func.distinct(Order.id)))
        .join(OrderCombination, OrderCombination.id == OrderItem.combination_id)
        .join(Order, Order.id == OrderCombination.order_id)
        .where(*_live(date_from, date_to))
        .group_by(OrderItem.food_item_id)
        .order_by(func.sum(OrderItem.quantity).desc(), OrderItem.food_item_id))
    return [{"food_id": f, "name": n, "quantity": int(q), "sales": money(s), "orders": o}
            for f, n, q, s, o in rows]


def sales(db: Session, date_from: date | None, date_to: date | None) -> dict:
    where = _live(date_from, date_to)

    def period(unit: str) -> list[dict]:
        bucket = func.date_trunc(unit, func.timezone(get_settings().report_timezone, Order.created_at))
        rows = db.execute(select(bucket.label("p"), func.count(), func.sum(Order.total_amount))
                          .where(*where).group_by("p").order_by(bucket.desc()).limit(366))
        return [{"period": p.date().isoformat(), "orders": c, "sales": money(t)} for p, c, t in rows]

    by_user = db.execute(
        select(User.username, func.count(), func.sum(Order.total_amount))
        .join(Order, Order.creator_id == User.id).where(*where)
        .group_by(User.username).order_by(User.username))
    return {
        "summary": overview(db, date_from, date_to),
        "daily": period("day"),
        "weekly": period("week"),
        "monthly": period("month"),
        "by_user": [{"username": u, "orders": c, "sales": money(t)} for u, c, t in by_user],
    }
