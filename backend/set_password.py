"""Usage: python set_password.py admin NewPassword123"""
import sys

from app.db import connect
from app.security import hash_password

if len(sys.argv) != 3 or len(sys.argv[2]) < 8:
    sys.exit("Usage: python set_password.py <username> <new password (8+ chars)>")
db = connect()
cur = db.execute("UPDATE users SET password_hash=? WHERE username=?", (hash_password(sys.argv[2]), sys.argv[1].lower()))
db.commit()
print("Password changed." if cur.rowcount else "User not found.")
