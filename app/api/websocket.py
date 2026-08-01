from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.models import User
from app.security import AuthenticationError, read_access_token

router = APIRouter(tags=["Realtime"])


@router.websocket("/ws/tickets")
async def ticket_events(websocket: WebSocket, token: str) -> None:
    try:
        claims = read_access_token(token, websocket.app.state.settings.secret_key)
        with websocket.app.state.session_factory() as session:
            user = session.get(User, claims["sub"])
            if user is None or user.role != claims["role"]:
                raise AuthenticationError("invalid token identity")
    except AuthenticationError:
        await websocket.close(code=4401, reason="Invalid or expired token")
        return

    manager = websocket.app.state.ticket_events
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect(websocket)

