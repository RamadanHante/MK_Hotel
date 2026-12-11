from typing import Optional

from fastapi import APIRouter, Depends, Query

from ..db import fmt_ts, get_db, parse_ts
from ..security import require_admin

router = APIRouter(prefix="/reports", tags=["reports"])


def where(start, end):
    conds, args = ["o.deleted_at IS NULL"], []
    if start:
        conds.append("o.created_at >= ?")
        args.append(fmt_ts(parse_ts(start)))
    if end:
        conds.append("o.created_at < ?")
        args.append(fmt_ts(parse_ts(end)))
    return " AND ".join(conds), args


@router.get("/overview")
def overview(start: Optional[str] = Query(None, alias="from"), end: Optional[str] = Query(None, alias="to"),
             user=Depends(require_admin), db=Depends(get_db)):
    w, a = where(start, end)
    r = db.execute(f"""SELECT COUNT(*) orders, COALESCE(SUM(o.status='approved'),0) approved,
        COALESCE(SUM(o.status='pending'),0) pending, COALESCE(SUM(o.total),0) sales
        FROM orders o WHERE {w}""", a).fetchone()
    q = db.execute(f"""SELECT COALESCE(SUM(i.qty),0) FROM order_items i JOIN orders o ON o.id=i.order_id
        WHERE {w}""", a).fetchone()[0]
    return {"orders": r["orders"], "approved": r["approved"], "pending": r["pending"],
            "sales": round(r["sales"], 2), "total_quantity": q}


@router.get("/foods")
def foods(start: Optional[str] = Query(None, alias="from"), end: Optional[str] = Query(None, alias="to"),
          user=Depends(require_admin), db=Depends(get_db)):
    w, a = where(start, end)
    rows = db.execute(f"""SELECT MAX(i.food_name) name, SUM(i.qty) qty, ROUND(SUM(i.qty*i.unit_price),2) revenue
        FROM order_items i JOIN orders o ON o.id=i.order_id WHERE {w}
        GROUP BY i.food_id ORDER BY qty DESC""", a)
    return [dict(r) for r in rows]


@router.get("/orders")
def by_user(start: Optional[str] = Query(None, alias="from"), end: Optional[str] = Query(None, alias="to"),
            user=Depends(require_admin), db=Depends(get_db)):
    w, a = where(start, end)
    rows = db.execute(f"""SELECT u.display_name name, COUNT(*) orders, ROUND(SUM(o.total),2) total
        FROM orders o JOIN users u ON u.id=o.created_by WHERE {w} GROUP BY o.created_by ORDER BY orders DESC""", a)
    return [dict(r) for r in rows]
