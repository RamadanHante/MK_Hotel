from datetime import date
import hmac

from fastapi import APIRouter, Depends, Query
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.api.deps import admin_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import hash_password
from app.database.session import get_db
from app.models.entities import AuditLog, User, UserSession
from app.repositories import orders as repo
from app.schemas.api import AdminUserUpdateIn, HistoryPurgeIn
from app.services import audit, orders, reports
from app.utils.common import iso
from app.websocket.manager import disconnect, manager, publish

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(admin_user)])


def _log(entry: AuditLog) -> dict:
    data = entry.new_data or entry.previous_data or {}
    target = data.get("label") or data.get("name") or (entry.meta or {}).get("label")
    return {"id": entry.id, "username": entry.user.username if entry.user else "system",
            "action": entry.action, "entity_type": entry.entity_type, "entity_id": entry.entity_id,
            "target": target, "previous_data": entry.previous_data, "new_data": entry.new_data,
            "meta": entry.meta, "created_at": iso(entry.created_at)}


def _logs(db: Session, page: int, page_size: int, *clauses) -> dict:
    total = db.scalar(select(func.count(AuditLog.id)).where(*clauses))
    rows = db.scalars(select(AuditLog).where(*clauses).order_by(AuditLog.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)).unique()
    return {"items": [_log(r) for r in rows], "total": total, "page": page, "page_size": page_size}


ORDER_ACTIONS = AuditLog.action.like("order.%")


@router.get("/dashboard")
def dashboard(user: User = Depends(admin_user), db: Session = Depends(get_db)):
    rows, _ = repo.search(db, view="history", include_deleted=False, number=None, creator=None,
                          status=None, date_from=None, date_to=None, page=1, page_size=5)
    now = orders.db_now(db)
    return {**reports.overview(db), "server_time": now.isoformat(),
            "active_users": db.scalar(select(func.count(User.id)).where(User.is_active)),
            "online_users": manager.online,
            "recent_orders": [orders.serialize(o, user, now) for o in rows],
            "recent_activities": _logs(db, 1, 10, ORDER_ACTIONS)["items"]}


@router.get("/reports/sales")
def sales_report(date_from: date | None = None, date_to: date | None = None,
                 db: Session = Depends(get_db)):
    return reports.sales(db, date_from, date_to)


@router.get("/reports/foods")
def food_report(date_from: date | None = None, date_to: date | None = None,
                db: Session = Depends(get_db)):
    return reports.food_sales(db, date_from, date_to)


@router.get("/activities")
def activities(username: str | None = Query(None, max_length=50), page: int = Query(1, ge=1),
               page_size: int = Query(30, ge=1, le=100), db: Session = Depends(get_db)):
    clauses = [ORDER_ACTIONS]
    if username:
        clauses.append(AuditLog.user_id.in_(select(User.id).where(User.username == username)))
    return _logs(db, page, page_size, *clauses)


@router.get("/audit-logs")
def audit_logs(action: str | None = Query(None, max_length=40), page: int = Query(1, ge=1),
               page_size: int = Query(30, ge=1, le=100), db: Session = Depends(get_db)):
    clauses = [AuditLog.action == action] if action else []
    return _logs(db, page, page_size, *clauses)


@router.get("/users")
def users(db: Session = Depends(get_db)):
    online = set(manager.online)
    return [{"id": u.id, "username": u.username, "role": u.role, "is_active": u.is_active,
             "online": u.username in online, "created_at": iso(u.created_at)}
            for u in db.scalars(select(User).order_by(User.id))]


@router.put("/users/{user_id}")
def update_user(user_id: int, data: AdminUserUpdateIn, admin: User = Depends(admin_user),
                db: Session = Depends(get_db)):
    target = db.get(User, user_id, with_for_update=True)
    if not target:
        raise AppError(404, "user_not_found", "Account not found.")
    if target.id == admin.id:
        raise AppError(400, "own_account", "Use Change password for your own account.")
    changed = {}
    if data.new_password:
        target.password_hash = hash_password(data.new_password)
        changed["password"] = "reset"
    if data.is_active is not None:
        target.is_active = data.is_active
        changed["is_active"] = data.is_active
    if changed:
        target.updated_at = func.now()
        db.execute(delete(UserSession).where(UserSession.user_id == target.id))
        audit.record(db, admin, "user.updated", "user", target.id,
                     new={"name": target.username, **changed})
        db.commit()
        disconnect(username=target.username)
    return {"ok": True}


def _verify_history_purge_key(provided: str) -> None:
    expected = get_settings().history_purge_key
    if not expected:
        raise AppError(503, "purge_key_not_configured",
                       "Permanent history purge is not configured on the server.")
    if not provided or not hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8")):
        raise AppError(403, "invalid_purge_key", "The confirmation key is incorrect.")


@router.post("/orders/reset")
def reset_orders(admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    result = orders.delete_all_and_reset(db, admin)
    publish("order.reset")
    return {
        "ok": True,
        **result,
        "message": "All orders have been deleted and order numbering was reset. "
                   "The next order will be AJAJA 1. Audit history has been preserved.",
    }


@router.post("/orders/purge-history")
def purge_order_history(data: HistoryPurgeIn, db: Session = Depends(get_db)):
    _verify_history_purge_key(data.confirmation_key)
    result = orders.purge_all_history(db)
    publish("order.history_purged")
    return {
        "ok": True,
        **result,
        "message": "All orders and order history have been permanently deleted "
                   "and order numbering was reset. The next order will be AJAJA 1.",
    }
