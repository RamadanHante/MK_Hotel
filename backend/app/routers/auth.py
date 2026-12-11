from fastapi import APIRouter, Depends, HTTPException

from ..db import get_db
from ..schemas import LoginIn
from ..security import create_token, current_user, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


def public(u):
    return {"id": u["id"], "username": u["username"], "name": u["display_name"], "role": u["role"]}


@router.post("/login")
def login(body: LoginIn, db=Depends(get_db)):
    row = db.execute("SELECT * FROM users WHERE LOWER(username)=LOWER(?)", (body.username.strip(),)).fetchone()
    if not row or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(401, "Wrong username or password")
    return {"token": create_token(row["id"]), "user": public(row)}


@router.get("/me")
def me(user=Depends(current_user)):
    return public(user)
