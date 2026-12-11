import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, Header, HTTPException

from .db import connect, get_db


def _secret():
    s = os.environ.get("SECRET_KEY")
    if s:
        return s
    if not os.path.exists("secret.key"):
        with open("secret.key", "w") as f:
            f.write(secrets.token_hex(32))
    return open("secret.key").read().strip()


SECRET = _secret()


def hash_password(pw):
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000)
    return f"{salt}${dk.hex()}"


def verify_password(pw, stored):
    try:
        salt, h = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000)
        return hmac.compare_digest(dk.hex(), h)
    except ValueError:
        return False


def create_token(user_id):
    exp = datetime.now(timezone.utc) + timedelta(days=30)
    return jwt.encode({"sub": str(user_id), "exp": exp}, SECRET, algorithm="HS256")


def user_from_token(token, db=None):
    try:
        uid = int(jwt.decode(token, SECRET, algorithms=["HS256"])["sub"])
    except Exception:
        return None
    own = db is None
    db = db or connect()
    try:
        row = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        return dict(row) if row else None
    finally:
        if own:
            db.close()


def current_user(authorization: str = Header(None), db=Depends(get_db)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Not signed in")
    user = user_from_token(authorization[7:], db)
    if not user:
        raise HTTPException(401, "Session expired, please sign in again")
    return user


def require_admin(user=Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Admin only")
    return user
