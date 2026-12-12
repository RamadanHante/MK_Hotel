"""Change any account password from the server: python -m scripts.set_password MKHotelB"""
import getpass
import sys

from sqlalchemy import delete, func, select

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.entities import User, UserSession
from app.services import audit

if len(sys.argv) != 2:
    sys.exit("Usage: python -m scripts.set_password USERNAME")
password = getpass.getpass("New password (min 8 characters): ")
if len(password) < 8 or password != getpass.getpass("Repeat it: "):
    sys.exit("Passwords are too short or do not match.")
with SessionLocal() as db:
    user = db.scalar(select(User).where(User.username == sys.argv[1]))
    if not user:
        sys.exit("No such account.")
    user.password_hash = hash_password(password)
    user.updated_at = func.now()
    db.execute(delete(UserSession).where(UserSession.user_id == user.id))
    audit.record(db, None, "user.password_changed", "user", user.id, meta={"via": "server script"})
    db.commit()
print(f"Password changed for {user.username}. Its sessions were signed out.")
