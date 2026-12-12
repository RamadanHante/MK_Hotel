from fastapi import Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import hash_token
from app.database.session import get_db
from app.models.entities import User, UserSession

COOKIE_NAME = "mk_session"


def find_session(db: Session, token: str | None) -> UserSession | None:
    if not token:
        return None
    return db.scalar(select(UserSession).where(
        UserSession.token_hash == hash_token(token), UserSession.expires_at > func.now()))


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    session = find_session(db, request.cookies.get(COOKIE_NAME))
    if not session or not session.user.is_active:
        raise AppError(401, "not_authenticated", "Please log in to continue.")
    return session.user


def admin_user(user: User = Depends(current_user)) -> User:
    if user.role != "admin":
        raise AppError(403, "admin_only", "Only the administrator can do this.")
    return user
