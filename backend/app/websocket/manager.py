"""In-process broadcaster. Events only say WHAT changed; clients refetch from the database.
Run a single backend process (see README) or replace this with a shared broker."""
import asyncio

from anyio import from_thread
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.connections: dict[WebSocket, tuple[str, str]] = {}  # socket -> (username, token_hash)

    def add(self, ws: WebSocket, username: str, token_hash: str):
        self.connections[ws] = (username, token_hash)

    def remove(self, ws: WebSocket):
        self.connections.pop(ws, None)

    @property
    def online(self) -> list[str]:
        return sorted({u for u, _ in self.connections.values()})

    async def _send(self, ws: WebSocket, event: dict):
        try:
            await asyncio.wait_for(ws.send_json(event), timeout=3)
        except Exception:
            self.remove(ws)

    async def broadcast(self, event: dict, exclude_username: str | None = None):
        recipients = [ws for ws, (username, _) in list(self.connections.items())
                      if username != exclude_username]
        await asyncio.gather(*(self._send(ws, event) for ws in recipients))

    async def close_where(self, *, username: str | None = None, token_hash: str | None = None):
        for ws, (user, token) in list(self.connections.items()):
            if user == username or token == token_hash:
                self.remove(ws)
                try:
                    await ws.close(code=4401)
                except Exception:
                    pass


manager = ConnectionManager()


def publish(event_type: str, *, exclude_username: str | None = None, **data):
    """Call from a normal (threaded) endpoint AFTER the database commit."""
    from_thread.run(manager.broadcast, {"type": event_type, **data}, exclude_username)


def disconnect(**who):
    from_thread.run(lambda: manager.close_where(**who))
