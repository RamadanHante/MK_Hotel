import time
from collections import defaultdict, deque
from datetime import timedelta
from threading import Lock

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.api.deps import COOKIE_NAME, current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import hash_password, hash_token, new_token, verify_password
from app.database.session import get_db
from app.models.entities import User, UserSession
from app.schemas.api import LoginIn, PasswordChangeIn
from app.services import audit
from app.websocket.manager import disconnect

router = APIRouter(prefix="/api/auth", tags=["auth"])

MAX_FAILURES, WINDOW_SECONDS = 8, 300
_failures: dict[str, deque] = defaultdict(deque)
_lock = Lock()


def _recent(key: str) -> deque:
    attempts = _failures[key]
    while attempts and time.monotonic() - attempts[0] > WINDOW_SECONDS:
        attempts.popleft()
    return attempts


def public(user: User) -> dict:
    return {"id": user.id, "username": user.username, "role": user.role}


@router.post("/login")
def login(data: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    key = f"{request.client.host if request.client else '?'}:{data.username.lower()}"
    with _lock:
        if len(_recent(key)) >= MAX_FAILURES:
            raise AppError(429, "too_many_attempts", "Too many failed attempts. Wait a few minutes.")
    user = db.scalar(select(User).where(User.username == data.username))
    if not verify_password(data.password, user.password_hash if user else None):
        with _lock:
            _recent(key).append(time.monotonic())
        raise AppError(401, "bad_credentials", "Incorrect username or password.")
    if not user.is_active:
        raise AppError(403, "inactive_account", "This account is inactive. Contact the administrator.")
    with _lock:
        _failures.pop(key, None)

    settings = get_settings()
    token = new_token()
    db.execute(delete(UserSession).where(UserSession.expires_at <= func.now()))
    db.add(UserSession(token_hash=hash_token(token), user_id=user.id,
                       expires_at=func.now() + timedelta(hours=settings.session_hours)))
    audit.record(db, user, "auth.login", "user", user.id)
    db.commit()
    # The frontend and API are hosted on different Render subdomains. Use a
    # cross-origin cookie configuration so credentialed fetch/WebSocket requests
    # can send the session cookie over HTTPS.
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=settings.session_hours * 3600,
        httponly=True,
        samesite="none",
        secure=settings.cookie_secure,
        path="/",
    )
    return public(user)


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE_NAME)
    if token:
        session = db.get(UserSession, hash_token(token))
        if session:
            audit.record(db, session.user, "auth.logout", "user", session.user_id)
            db.delete(session)
            db.commit()
        disconnect(token_hash=hash_token(token))
    settings = get_settings()
    response.delete_cookie(
        COOKIE_NAME,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="none",
    )
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return public(user)


@router.post("/change-password")
def change_password(data: PasswordChangeIn, request: Request, user: User = Depends(current_user),
                    db: Session = Depends(get_db)):
    if not verify_password(data.current_password, user.password_hash):
        raise AppError(400, "bad_password", "The current password is not correct.")
    user = db.get(User, user.id)
    user.password_hash = hash_password(data.new_password)
    user.updated_at = func.now()
    mine = hash_token(request.cookies[COOKIE_NAME])
    db.execute(delete(UserSession).where(UserSession.user_id == user.id,
                                         UserSession.token_hash != mine))
    audit.record(db, user, "user.password_changed", "user", user.id)
    db.commit()
    return {"ok": True}
