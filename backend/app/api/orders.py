from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Header, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.errors import AppError
from app.database.session import get_db
from app.models.entities import User
from app.repositories import orders as repo
from app.schemas.api import OrderCreateIn, OrderDeleteIn, OrderUpdateIn
from app.services import orders as service
from app.websocket.manager import publish

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("")
def list_orders(
    view: Literal["active", "history", "deleted"] = "active",
    number: int | None = Query(None, ge=1, le=10**15),
    creator: str | None = Query(None, max_length=50),
    status: Literal["pending", "approved"] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    page: int = Query(1, ge=1, le=100_000),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if view == "deleted" and user.role != "admin":
        raise AppError(403, "admin_only", "Only the administrator can view deleted orders.")
    rows, total = repo.search(db, view=view, include_deleted=False, number=number, creator=creator,
                              status=status, date_from=date_from, date_to=date_to,
                              page=page, page_size=page_size)
    now = service.db_now(db)
    return {"items": [service.serialize(o, user, now) for o in rows], "total": total,
            "page": page, "page_size": page_size, "server_time": now.isoformat()}


@router.get("/{order_id}")
def get_order(order_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    order = repo.get(db, order_id)
    if not order or (order.deleted_at and user.role != "admin"):
        raise AppError(404, "order_not_found", "This order no longer exists.")
    now = service.db_now(db)
    return {**service.serialize(order, user, now), "server_time": now.isoformat()}


@router.post("", status_code=201)
def create_order(data: OrderCreateIn, response: Response,
                 idempotency_key: str = Header(min_length=8, max_length=64),
                 user: User = Depends(current_user), db: Session = Depends(get_db)):
    order, created = service.create(db, user, data, idempotency_key)
    if created:
        publish("order.created", id=order.id, sender=user.username, exclude_username=user.username)
    else:
        response.status_code = 200
    return service.serialize(order, user, service.db_now(db))


@router.put("/{order_id}")
def edit_order(order_id: int, data: OrderUpdateIn, user: User = Depends(current_user),
               db: Session = Depends(get_db)):
    order = service.edit(db, user, order_id, data)
    publish("order.updated", id=order.id)
    return service.serialize(order, user, service.db_now(db))


@router.delete("/{order_id}")
def delete_order(order_id: int, data: OrderDeleteIn, user: User = Depends(current_user),
                 db: Session = Depends(get_db)):
    order = service.delete(db, user, order_id, data)
    publish("order.deleted", id=order.id)
    return {"ok": True, "label": f"AJAJA {order.sequential_order_number}"}


@router.post("/{order_id}/approve")
def approve_order(order_id: int, version: int | None = Query(None, ge=1),
                  user: User = Depends(current_user), db: Session = Depends(get_db)):
    order, added = service.approve(db, user, order_id, version)
    if added:
        publish("order.approved", id=order.id)
    return service.serialize(order, user, service.db_now(db))
