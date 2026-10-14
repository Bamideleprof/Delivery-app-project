"""
WebSocket connection manager.

Maintains a room per order id. Buyers, riders, and admins join rooms
they are authorized for (enforced by the handler). Broadcasting is
in-memory only — a single-process deployment is assumed.

For multi-process deployments, replace this with a Redis pub/sub
backed broadcaster.
"""

import asyncio
import logging
from collections import defaultdict
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Tracks active WebSocket connections grouped by order id.

    Thread safety: FastAPI's asyncio loop is single-threaded, but
    concurrent broadcasts can still race on iterating the same set
    while a disconnect removes from it. We snapshot rooms before
    iterating to avoid mutation-during-iteration errors.
    """

    def __init__(self) -> None:
        self._rooms: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock: asyncio.Lock = asyncio.Lock()

    async def join(self, order_id: str, websocket: WebSocket) -> None:
        """Register a WebSocket in an order's room."""
        async with self._lock:
            self._rooms[order_id].add(websocket)
            size = len(self._rooms[order_id])
        logger.info("WS joined order %s (room size=%d)", order_id, size)

    async def leave(self, order_id: str, websocket: WebSocket) -> None:
        """Remove a WebSocket from an order's room."""
        async with self._lock:
            room = self._rooms.get(order_id)
            if room is not None:
                room.discard(websocket)
                size = len(room)
                if size == 0:
                    self._rooms.pop(order_id, None)
            else:
                size = 0
        logger.info("WS left order %s (room size=%d)", order_id, size)

    async def broadcast(
        self,
        order_id: str,
        payload: dict[str, Any],
    ) -> int:
        """
        Send a JSON payload to every connection in an order's room.

        Returns the number of sockets the message reached. Sockets that
        error during send are dropped silently.
        """
        async with self._lock:
            targets = list(self._rooms.get(order_id, set()))

        if not targets:
            return 0

        delivered = 0
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_json(payload)
                delivered += 1
            except Exception:
                dead.append(ws)

        if dead:
            async with self._lock:
                room = self._rooms.get(order_id)
                if room is not None:
                    for ws in dead:
                        room.discard(ws)
                    if not room:
                        self._rooms.pop(order_id, None)

        return delivered


# Module-level singleton imported by the WS handler and by services
# that need to push events (e.g. order status changes).
manager: ConnectionManager = ConnectionManager()