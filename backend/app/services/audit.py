from sqlalchemy.orm import Session

from app.models.entities import AuditLog, User


def record(db: Session, user: User | None, action: str, entity_type: str, entity_id: int | None,
           previous: dict | None = None, new: dict | None = None, meta: dict | None = None) -> None:
    """Added to the caller's transaction, so the change and its log commit together."""
    db.add(AuditLog(user_id=user.id if user else None, action=action, entity_type=entity_type,
                    entity_id=entity_id, previous_data=previous, new_data=new, meta=meta))
