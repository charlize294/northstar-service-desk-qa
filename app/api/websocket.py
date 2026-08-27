from urllib.parse import urlsplit

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.models import User
from app.security import AuthenticationError, read_access_token

router = APIRouter(tags=["Realtime"])


def _is_same_origin(origin: str | None, host: str | None) -> bool:
    if not origin or not host:
        return False
    try:
        parsed_origin = urlsplit(origin)
        parsed_host = urlsplit(f"//{host}")
        if (
            parsed_origin.scheme not in {"http", "https"}
            or parsed_origin.hostname is None
            or parsed_host.hostname is None
            or parsed_origin.username is not None
            or parsed_origin.password is not None
            or parsed_host.username is not None
            or parsed_host.password is not None
        ):
            return False
        default_port = 443 if parsed_origin.scheme == "https" else 80
        origin_port = parsed_origin.port or default_port
        host_port = parsed_host.port or default_port
    except ValueError:
        return False
    return (
        parsed_origin.hostname.casefold() == parsed_host.hostname.casefold()
        and origin_port == host_port
    )


@router.websocket("/ws/tickets")
async def ticket_events(websocket: WebSocket) -> None:
    if not _is_same_origin(
        websocket.headers.get("origin"), websocket.headers.get("host")
    ):
        await websocket.close(code=4403, reason="Origin not allowed")
        return

    token = websocket.cookies.get("qafusion_session")
    if not token:
        await websocket.close(code=4401, reason="Invalid or expired session")
        return
    try:
        claims = read_access_token(token, websocket.app.state.settings.secret_key)
        with websocket.app.state.session_factory() as session:
            user = session.get(User, claims["sub"])
            if user is None or user.role != claims["role"]:
                raise AuthenticationError("invalid token identity")
    except AuthenticationError:
        await websocket.close(code=4401, reason="Invalid or expired session")
        return

    manager = websocket.app.state.ticket_events
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(websocket)
