import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from ..audit import log
from ..db import get_db
from ..events import notify
from ..schemas import FoodIn
from ..security import current_user, require_admin

router = APIRouter(prefix="/foods", tags=["foods"])


def out(r):
    return {"id": r["id"], "name": r["name"], "price": r["price"], "category": r["category"],
            "active": bool(r["active"])}


@router.get("")
def list_foods(include_inactive: bool = False, user=Depends(current_user), db=Depends(get_db)):
    sql = "SELECT * FROM foods"
    if not (include_inactive and user["role"] == "admin"):
        sql += " WHERE active=1"
    return [out(r) for r in db.execute(sql + " ORDER BY id")]


@router.post("")
def add_food(body: FoodIn, user=Depends(require_admin), db=Depends(get_db)):
    try:
        with db:
            cur = db.execute("INSERT INTO foods(name,price,category,active) VALUES(?,?,?,?)",
                             (body.name.strip(), body.price, body.category, int(body.active)))
            log(db, user, "food_added", None, f"{body.name.strip()} - {body.price} ETB")
    except sqlite3.IntegrityError:
        raise HTTPException(409, "A food with this name already exists")
    notify("foods")
    return out(db.execute("SELECT * FROM foods WHERE id=?", (cur.lastrowid,)).fetchone())


@router.put("/{food_id}")
def update_food(food_id: int, body: FoodIn, user=Depends(require_admin), db=Depends(get_db)):
    old = db.execute("SELECT * FROM foods WHERE id=?", (food_id,)).fetchone()
    if not old:
        raise HTTPException(404, "Food not found")
    try:
        with db:
            db.execute("UPDATE foods SET name=?, price=?, category=?, active=? WHERE id=?",
                       (body.name.strip(), body.price, body.category, int(body.active), food_id))
            changes = []
            if old["price"] != body.price:
                changes.append(f"price {old['price']} -> {body.price}")
            if old["name"] != body.name.strip():
                changes.append(f"name {old['name']} -> {body.name.strip()}")
            if old["category"] != body.category:
                changes.append(f"category {old['category']} -> {body.category}")
            if bool(old["active"]) != body.active:
                changes.append("restored" if body.active else "deactivated")
            log(db, user, "food_updated", None, f"{old['name']}: " + (", ".join(changes) or "no change"))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "A food with this name already exists")
    notify("foods")
    return out(db.execute("SELECT * FROM foods WHERE id=?", (food_id,)).fetchone())


@router.delete("/{food_id}")
def deactivate_food(food_id: int, user=Depends(require_admin), db=Depends(get_db)):
    old = db.execute("SELECT * FROM foods WHERE id=?", (food_id,)).fetchone()
    if not old:
        raise HTTPException(404, "Food not found")
    with db:
        db.execute("UPDATE foods SET active=0 WHERE id=?", (food_id,))
        log(db, user, "food_updated", None, f"{old['name']}: deactivated")
    notify("foods")
    return {"ok": True}
