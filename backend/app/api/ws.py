import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool

from app.api.deps import COOKIE_NAME, find_session
from app.core.config import get_settings
from app.database.session import SessionLocal
from app.websocket.manager import manager

router = APIRouter()


def _lookup(token: str | None):
    with SessionLocal() as db:
        session = find_session(db, token)
        if session and session.user.is_active:
            return session.user.username, session.token_hash
    return None


def _origin_ok(ws: WebSocket) -> bool:
    origin = ws.headers.get("origin")
    if not origin:
        return True  # not a browser
    host = ws.headers.get("host", "")
    return origin.rstrip("/") in get_settings().origins or origin.split("://")[-1] == host


@router.websocket("/api/ws")
async def websocket_endpoint(ws: WebSocket):
    token = ws.cookies.get(COOKIE_NAME)
    identity = await run_in_threadpool(_lookup, token) if _origin_ok(ws) else None
    await ws.accept()
    if not identity:
        await ws.close(code=4401)
        return
    manager.add(ws, *identity)
    try:
        await ws.send_json({"type": "connected"})
        while True:
            try:
                await asyncio.wait_for(ws.receive_text(), timeout=45)
            except asyncio.TimeoutError:
                break  # the client pings every 20 s; silence means the link is dead
            if not await run_in_threadpool(_lookup, token):
                await ws.close(code=4401)
                break
            await ws.send_json({"type": "pong"})
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        manager.remove(ws)
