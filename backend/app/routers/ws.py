from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..events import manager
from ..security import user_from_token

router = APIRouter()


@router.websocket("/ws")
async def ws(websocket: WebSocket, token: str = ""):
    if not user_from_token(token):
        await websocket.close(code=4401)
        return
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
