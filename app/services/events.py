import asyncio
from dataclasses import asdict, dataclass
from datetime import UTC, datetime

from fastapi import WebSocket


@dataclass(frozen=True)
class TicketEvent:
    event: str
    ticket_id: int
    status: str
    updated_by: str
    occurred_at: str

    @classmethod
    def updated(cls, ticket_id: int, status: str, updated_by: str) -> "TicketEvent":
        return cls(
            event="ticket.updated",
            ticket_id=ticket_id,
            status=status,
            updated_by=updated_by,
            occurred_at=datetime.now(UTC).isoformat(),
        )

    def as_payload(self) -> dict[str, str | int]:
        return asdict(self)


class TicketEventManager:
    """Fan ticket events out to the WebSocket clients connected to one app instance."""

    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)

    async def publish(self, event: TicketEvent) -> None:
        async with self._lock:
            recipients = tuple(self._connections)
        stale: list[WebSocket] = []
        for websocket in recipients:
            try:
                await websocket.send_json(event.as_payload())
            except RuntimeError:
                stale.append(websocket)
        for websocket in stale:
            await self.disconnect(websocket)

