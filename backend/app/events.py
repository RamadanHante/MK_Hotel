import asyncio

from fastapi import WebSocket

_loop = None


class Manager:
    def __init__(self):
        self.conns = set()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.conns.add(ws)

    def disconnect(self, ws):
        self.conns.discard(ws)

    async def broadcast(self, kind):
        for ws in list(self.conns):
            try:
                await ws.send_json({"type": kind})
            except Exception:
                self.conns.discard(ws)


manager = Manager()


def set_loop(loop):
    global _loop
    _loop = loop


def notify(kind="orders"):
    if _loop:
        asyncio.run_coroutine_threadsafe(manager.broadcast(kind), _loop)
