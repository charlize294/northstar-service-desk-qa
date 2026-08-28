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
        payload = event.as_payload()

        async def send(websocket: WebSocket) -> WebSocket | None:
            try:
                await asyncio.wait_for(websocket.send_json(payload), timeout=2)
            except Exception:
                return websocket
            return None

        stale = await asyncio.gather(*(send(websocket) for websocket in recipients))
        for websocket in stale:
            if websocket is None:
                continue
            try:
                await websocket.close(code=1013)
            except Exception:
                pass
            finally:
                await self.disconnect(websocket)
