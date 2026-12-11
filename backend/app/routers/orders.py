import sqlite3
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException

from ..audit import log
from ..db import fmt_ts, get_db, now_str, now_utc, parse_ts
from ..events import notify
from ..schemas import OrderIn
from ..security import current_user, require_admin

router = APIRouter(prefix="/orders", tags=["orders"])

BASE = """SELECT o.*, cu.display_name created_by_name, au.display_name approved_by_name,
 eu.display_name edited_by_name, du.display_name deleted_by_name
 FROM orders o JOIN users cu ON cu.id=o.created_by
 LEFT JOIN users au ON au.id=o.approved_by
 LEFT JOIN users eu ON eu.id=o.edited_by
 LEFT JOIN users du ON du.id=o.deleted_by"""


def fetch(db, oid=None, include_deleted=False):
    conds, args = [], []
    if oid is not None:
        conds.append("o.id=?")
        args.append(oid)
    if not include_deleted:
        conds.append("o.deleted_at IS NULL")
    sql = BASE + (" WHERE " + " AND ".join(conds) if conds else "") + " ORDER BY o.id DESC"
    rows = db.execute(sql, args).fetchall()
    items = {}
    if oid is not None:
        it_rows = db.execute("SELECT * FROM order_items WHERE order_id=? ORDER BY combo_no,id", (oid,))
    else:
        it_rows = db.execute("SELECT * FROM order_items ORDER BY combo_no,id")
    for it in it_rows:
        items.setdefault(it["order_id"], {}).setdefault(it["combo_no"], []).append(
            {"food_id": it["food_id"], "name": it["food_name"], "price": it["unit_price"], "qty": it["qty"]})
    out = []
    for r in rows:
        c = items.get(r["id"], {})
        out.append({
            "id": r["id"], "status": r["status"], "total": r["total"],
            "created_by_name": r["created_by_name"], "created_at": r["created_at"],
            "approved_by_name": r["approved_by_name"], "approved_at": r["approved_at"],
            "edit_count": r["edit_count"], "edited_by_name": r["edited_by_name"], "edited_at": r["edited_at"],
            "deleted": r["deleted_at"] is not None, "deleted_by_name": r["deleted_by_name"],
            "deleted_at": r["deleted_at"],
            "combos": [c[k] for k in sorted(c)],
        })
    return out


def one(db, oid, user):
    rows = fetch(db, oid, include_deleted=user["role"] == "admin")
    if not rows:
        raise HTTPException(404, "Order not found")
    return rows[0]


def validate_foods(db, combos, allow_ids=()):
    ids = {i.food_id for c in combos for i in c.items}
    q = ",".join("?" * len(ids))
    foods = {r["id"]: r for r in db.execute(f"SELECT * FROM foods WHERE id IN ({q})", list(ids))}
    for fid in ids:
        f = foods.get(fid)
        if not f or (not f["active"] and fid not in allow_ids):
            raise HTTPException(400, f"Food #{fid} is not available")
    return foods


def write_items(db, oid, combos, foods, old_prices):
    total = 0.0
    for n, combo in enumerate(combos, start=1):
        merged = {}
        for it in combo.items:
            merged[it.food_id] = merged.get(it.food_id, 0) + it.qty
        for fid, qty in merged.items():
            if qty > 99:
                raise HTTPException(400, "Maximum 99 of one food in a combination")
            price = old_prices.get(fid, foods[fid]["price"])
            db.execute("INSERT INTO order_items(order_id,combo_no,food_id,food_name,unit_price,qty) VALUES(?,?,?,?,?,?)",
                       (oid, n, fid, foods[fid]["name"], price, qty))
            total += price * qty
    return round(total, 2)


def summary(db, oid):
    combos = {}
    for r in db.execute("SELECT combo_no,food_name,qty FROM order_items WHERE order_id=? ORDER BY combo_no,id", (oid,)):
        combos.setdefault(r["combo_no"], []).append(f"{r['qty']} {r['food_name']}")
    return " | ".join(" + ".join(v) for v in combos.values())


def created_time(s):
    if s:
        try:
            t = parse_ts(s)
            if now_utc() - timedelta(days=3) <= t <= now_utc() + timedelta(minutes=2):
                return fmt_ts(min(t, now_utc()))
        except ValueError:
            pass
    return now_str()


@router.get("")
def list_orders(include_deleted: bool = False, user=Depends(current_user), db=Depends(get_db)):
    return fetch(db, include_deleted=include_deleted and user["role"] == "admin")


@router.get("/{oid}")
def get_order(oid: int, user=Depends(current_user), db=Depends(get_db)):
    return one(db, oid, user)


@router.post("")
def create_order(body: OrderIn, user=Depends(current_user), db=Depends(get_db)):
    def existing():
        if not body.client_uuid:
            return None
        r = db.execute("SELECT id FROM orders WHERE client_uuid=?", (body.client_uuid,)).fetchone()
        return one(db, r["id"], user) if r else None

    found = existing()
    if found:
        return found
    foods = validate_foods(db, body.combos)
    try:
        with db:
            cur = db.execute("INSERT INTO orders(client_uuid,created_by,created_at,status,total) VALUES(?,?,?,'pending',0)",
                             (body.client_uuid, user["id"], created_time(body.created_at)))
            oid = cur.lastrowid
            total = write_items(db, oid, body.combos, foods, {})
            db.execute("UPDATE orders SET total=? WHERE id=?", (total, oid))
            log(db, user, "created", oid, f"{summary(db, oid)} (total {total} ETB)")
    except sqlite3.IntegrityError:
        found = existing()
        if found:
            return found
        raise HTTPException(409, "Could not save order, try again")
    notify("orders")
    return one(db, oid, user)


@router.put("/{oid}")
def edit_order(oid: int, body: OrderIn, user=Depends(current_user), db=Depends(get_db)):
    row = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not row or row["deleted_at"]:
        raise HTTPException(404, "Order not found")
    if user["role"] != "admin" and row["status"] == "approved":
        raise HTTPException(403, "Approved orders can only be edited by the admin")
    old_prices = {r["food_id"]: r["unit_price"] for r in
                  db.execute("SELECT food_id,unit_price FROM order_items WHERE order_id=?", (oid,))}
    foods = validate_foods(db, body.combos, allow_ids=set(old_prices))
    before = summary(db, oid)
    with db:
        db.execute("DELETE FROM order_items WHERE order_id=?", (oid,))
        total = write_items(db, oid, body.combos, foods, old_prices)
        db.execute("UPDATE orders SET total=?, edited_by=?, edited_at=?, edit_count=edit_count+1 WHERE id=?",
                   (total, user["id"], now_str(), oid))
        log(db, user, "edited", oid, f"Before: {before} ({row['total']} ETB) -> After: {summary(db, oid)} ({total} ETB)")
    notify("orders")
    return one(db, oid, user)


@router.delete("/{oid}")
def delete_order(oid: int, user=Depends(current_user), db=Depends(get_db)):
    row = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not row or row["deleted_at"]:
        raise HTTPException(404, "Order not found")
    if user["role"] != "admin" and now_utc() - parse_ts(row["created_at"]) > timedelta(minutes=30):
        raise HTTPException(403, "Deletion time expired. Only the admin can delete this order.")
    with db:
        db.execute("UPDATE orders SET deleted_by=?, deleted_at=? WHERE id=?", (user["id"], now_str(), oid))
        log(db, user, "deleted", oid, f"{summary(db, oid)} ({row['total']} ETB)")
    notify("orders")
    return {"ok": True}


@router.post("/{oid}/approve")
def approve(oid: int, user=Depends(current_user), db=Depends(get_db)):
    row = db.execute(BASE + " WHERE o.id=?", (oid,)).fetchone()
    if not row or row["deleted_at"]:
        raise HTTPException(404, "Order not found")
    with db:
        cur = db.execute("UPDATE orders SET status='approved', approved_by=?, approved_at=? WHERE id=? AND status='pending'",
                         (user["id"], now_str(), oid))
        if cur.rowcount == 0:
            raise HTTPException(409, f"Already approved by {row['approved_by_name']}")
        log(db, user, "approved", oid, "")
    notify("orders")
    return one(db, oid, user)


@router.post("/{oid}/unapprove")
def unapprove(oid: int, user=Depends(require_admin), db=Depends(get_db)):
    row = db.execute(BASE + " WHERE o.id=?", (oid,)).fetchone()
    if not row or row["deleted_at"]:
        raise HTTPException(404, "Order not found")
    if row["status"] != "approved":
        raise HTTPException(409, "Order is not approved")
    with db:
        db.execute("UPDATE orders SET status='pending', approved_by=NULL, approved_at=NULL WHERE id=?", (oid,))
        log(db, user, "approval_reverted", oid, f"Was approved by {row['approved_by_name']} at {row['approved_at']}")
    notify("orders")
    return one(db, oid, user)


@router.post("/{oid}/restore")
def restore(oid: int, user=Depends(require_admin), db=Depends(get_db)):
    row = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not row or not row["deleted_at"]:
        raise HTTPException(404, "Deleted order not found")
    with db:
        db.execute("UPDATE orders SET deleted_by=NULL, deleted_at=NULL WHERE id=?", (oid,))
        log(db, user, "restored", oid, "")
    notify("orders")
    return one(db, oid, user)
