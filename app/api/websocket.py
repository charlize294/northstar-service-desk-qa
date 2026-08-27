from urllib.parse import urlsplit

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.datastructures import URL

from app.models import User
from app.security import AuthenticationError, read_access_token

router = APIRouter(tags=["Realtime"])


def _is_same_origin(
    origin: str | None,
    websocket_url: URL,
) -> bool:
    if not origin:
        return False
    origin_scheme = {"ws": "http", "wss": "https"}.get(websocket_url.scheme)
    if origin_scheme is None:
        return False
    try:
        parsed_origin = urlsplit(origin)
        if (
            parsed_origin.scheme != origin_scheme
            or parsed_origin.hostname is None
            or websocket_url.hostname is None
            or parsed_origin.username is not None
            or parsed_origin.password is not None
        ):
            return False
        default_port = 443 if origin_scheme == "https" else 80
        origin_port = (
            parsed_origin.port if parsed_origin.port is not None else default_port
        )
        websocket_port = (
            websocket_url.port if websocket_url.port is not None else default_port
        )
    except ValueError:
        return False
    return (
        parsed_origin.hostname.casefold() == websocket_url.hostname.casefold()
        and origin_port == websocket_port
    )


@router.websocket("/ws/tickets")
async def ticket_events(websocket: WebSocket) -> None:
    if not _is_same_origin(
        websocket.headers.get("origin"),
        websocket.url,
    ):
        await websocket.accept()
        await websocket.close(code=4403, reason="Origin not allowed")
        return

    token = websocket.cookies.get("qafusion_session")
    if not token:
        await websocket.accept()
        await websocket.close(code=4401, reason="Invalid or expired session")
        return
    try:
        claims = read_access_token(token, websocket.app.state.settings.secret_key)
        with websocket.app.state.session_factory() as session:
            user = session.get(User, claims["sub"])
            if user is None or user.role != claims["role"]:
                raise AuthenticationError("invalid token identity")
    except AuthenticationError:
        await websocket.accept()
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
