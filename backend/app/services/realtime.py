import asyncio
from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    """Broadcasts JSON frames to every connected dashboard.

    Works for a single backend process. For multiple replicas, swap the internals
    for Redis pub/sub — callers only use `broadcast()`.
    """

    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    @property
    def connection_count(self) -> int:
        return len(self._connections)

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)

    async def broadcast(self, message: dict[str, Any]) -> None:
        async with self._lock:
            targets = list(self._connections)

        stale: list[WebSocket] = []
        for websocket in targets:
            try:
                await websocket.send_json(message)
            except Exception:  # connection closed mid-send
                stale.append(websocket)

        for websocket in stale:
            await self.disconnect(websocket)


manager = ConnectionManager()
