from typing import Optional

from fastapi import APIRouter, Depends

from ..db import get_db
from ..security import require_admin

router = APIRouter(prefix="/activities", tags=["activities"])


@router.get("")
def activities(q: Optional[str] = None, limit: int = 300, user=Depends(require_admin), db=Depends(get_db)):
    sql, args = "SELECT * FROM activities", []
    if q and q.strip():
        t = q.strip().lstrip("#")
        like = f"%{t}%"
        sql += " WHERE action LIKE ? OR user_name LIKE ? OR details LIKE ? OR CAST(order_id AS TEXT)=?"
        args = [like, like, like, t]
    sql += " ORDER BY id DESC LIMIT ?"
    args.append(max(1, min(limit, 1000)))
    return [dict(r) for r in db.execute(sql, args)]
