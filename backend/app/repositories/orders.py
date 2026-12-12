from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import Order, User


def day_start(day: date) -> datetime:
    """Midnight at the hotel, as an aware datetime."""
    return datetime.combine(day, time.min, ZoneInfo(get_settings().report_timezone))


def date_filters(date_from: date | None, date_to: date | None) -> list:
    clauses = []
    if date_from:
        clauses.append(Order.created_at >= day_start(date_from))
    if date_to:
        clauses.append(Order.created_at < day_start(date_to) + timedelta(days=1))
    return clauses


def get(db: Session, order_id: int, lock: bool = False) -> Order | None:
    stmt = select(Order).where(Order.id == order_id)
    if lock:
        stmt = stmt.with_for_update(of=Order)
    return db.scalar(stmt.execution_options(populate_existing=True))


def search(db: Session, *, view: str, include_deleted: bool, number: int | None, creator: str | None,
           status: str | None, date_from: date | None, date_to: date | None,
           page: int, page_size: int) -> tuple[list[Order], int]:
    clauses = date_filters(date_from, date_to)
    if view == "deleted":
        clauses.append(Order.deleted_at.is_not(None))
    elif not include_deleted:
        clauses.append(Order.deleted_at.is_(None))
    if view == "active":
        # Today's orders (hotel time) plus anything still waiting for approval.
        today = datetime.now(ZoneInfo(get_settings().report_timezone)).date()
        clauses.append(or_(Order.status == "pending", Order.created_at >= day_start(today)))
    if number is not None:
        clauses.append(Order.sequential_order_number == number)
    if creator:
        clauses.append(Order.creator_id.in_(
            select(User.id).where(func.lower(User.username) == creator.lower())))
    if status:
        clauses.append(Order.status == status)
    total = db.scalar(select(func.count(Order.id)).where(*clauses))
    rows = db.scalars(select(Order).where(*clauses).order_by(Order.sequential_order_number.desc())
                      .offset((page - 1) * page_size).limit(page_size)).unique().all()
    return list(rows), total
