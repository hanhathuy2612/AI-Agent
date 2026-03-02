from __future__ import annotations

from typing import Dict, Set

from fastapi import WebSocket

from .models import AgentEvent


class ConnectionManager:
    """Manage WebSocket connections per job and broadcast AgentEvent instances."""

    def __init__(self) -> None:
        self._connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, job_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.setdefault(job_id, set()).add(websocket)

    def disconnect(self, job_id: str, websocket: WebSocket) -> None:
        conns = self._connections.get(job_id)
        if not conns:
            return
        conns.discard(websocket)
        if not conns:
            self._connections.pop(job_id, None)

    async def send_event(self, job_id: str, event: AgentEvent) -> None:
        """Broadcast an event to all active connections for a job."""

        text = event.model_dump_json()
        conns = list(self._connections.get(job_id, set()))
        dead: list[WebSocket] = []

        for ws in conns:
            try:
                await ws.send_text(text)
            except Exception:
                # If a socket is broken, mark it for cleanup.
                dead.append(ws)

        for ws in dead:
            self.disconnect(job_id, ws)
