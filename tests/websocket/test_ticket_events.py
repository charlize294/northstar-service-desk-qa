import asyncio
from contextlib import suppress
from types import SimpleNamespace

import pytest
from starlette.websockets import WebSocketDisconnect

from app.api.websocket import ticket_events
from app.security import create_access_token
from app.services.events import TicketEvent, TicketEventManager


def test_cookie_authenticated_websocket_receives_ticket_event(
    client, agent_headers, seeded_ticket
):
    login = client.post(
        "/login",
        data={"email": "agent@qafusion.demo", "password": "Demo123!"},
        follow_redirects=False,
    )
    assert login.status_code == 303

    with client.websocket_connect(
        "/ws/tickets", headers={"Origin": "http://testserver"}
    ) as socket:
        response = client.patch(
            f"/api/tickets/{seeded_ticket.id}",
            headers=agent_headers,
            json={"status": "in_progress"},
        )

        assert response.status_code == 200
        event = socket.receive_json()
        assert event["event"] == "ticket.updated"
        assert event["ticket_id"] == seeded_ticket.id
        assert event["status"] == "in_progress"
        assert event["updated_by"] == "agent@qafusion.demo"
        assert event["occurred_at"].endswith("+00:00")


def test_websocket_query_token_cannot_replace_missing_session_cookie(client, agent_token):
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect(
            f"/ws/tickets?token={agent_token}",
            headers={"Origin": "http://testserver"},
        ) as socket:
            socket.receive_json()

    assert error.value.code == 4401


def test_invalid_websocket_session_cookie_is_closed_with_4401(client):
    client.cookies.set("qafusion_session", "invalid")

    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect(
            "/ws/tickets", headers={"Origin": "http://testserver"}
        ) as socket:
            socket.receive_json()

    assert error.value.code == 4401


@pytest.mark.parametrize("origin", [None, "https://attacker.example"])
def test_websocket_rejects_missing_or_cross_origin_with_4403(client, origin):
    login = client.post(
        "/login",
        data={"email": "agent@qafusion.demo", "password": "Demo123!"},
        follow_redirects=False,
    )
    assert login.status_code == 303
    headers = {"Origin": origin} if origin is not None else {}

    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect("/ws/tickets", headers=headers) as socket:
            socket.receive_json()

    assert error.value.code == 4403


def test_accepted_websocket_is_disconnected_after_unexpected_receive_error(
    session_factory, agent_user
):
    class FailingWebSocket:
        def __init__(self, application, token):
            self.app = application
            self.cookies = {"qafusion_session": token}
            self.headers = {"origin": "http://testserver", "host": "testserver"}
            self.accepted = False
            self.sent_payloads = []

        async def accept(self):
            self.accepted = True

        async def receive_text(self):
            raise RuntimeError("receive failed")

        async def send_json(self, payload):
            self.sent_payloads.append(payload)

    manager = TicketEventManager()
    settings = SimpleNamespace(secret_key="t" * 32)
    application = SimpleNamespace(
        state=SimpleNamespace(
            settings=settings,
            session_factory=session_factory,
            ticket_events=manager,
        )
    )
    token = create_access_token(agent_user.id, agent_user.role, settings.secret_key)
    websocket = FailingWebSocket(application, token)

    with pytest.raises(RuntimeError, match="receive failed"):
        asyncio.run(ticket_events(websocket))

    asyncio.run(manager.publish(TicketEvent.updated(1, "resolved", agent_user.email)))
    assert websocket.accepted
    assert websocket.sent_payloads == []


@pytest.mark.asyncio
async def test_publish_sends_concurrently_and_disconnects_timed_out_clients():
    started = set()
    all_started = asyncio.Event()
    never_complete = asyncio.Event()

    class RecordingWebSocket:
        def __init__(self, name, blocks):
            self.name = name
            self.blocks = blocks
            self.send_count = 0

        async def accept(self):
            return None

        async def send_json(self, _payload):
            self.send_count += 1
            started.add(self.name)
            if len(started) == 3:
                all_started.set()
            if self.blocks:
                await never_complete.wait()

    manager = TicketEventManager()
    slow_one = RecordingWebSocket("slow-one", blocks=True)
    slow_two = RecordingWebSocket("slow-two", blocks=True)
    healthy = RecordingWebSocket("healthy", blocks=False)
    for websocket in (slow_one, slow_two, healthy):
        await manager.connect(websocket)

    publish_task = asyncio.create_task(
        manager.publish(TicketEvent.updated(1, "in_progress", "agent@qafusion.demo"))
    )
    try:
        await asyncio.wait_for(all_started.wait(), timeout=0.5)
        await asyncio.wait_for(publish_task, timeout=3)
    finally:
        if not publish_task.done():
            publish_task.cancel()
            with suppress(asyncio.CancelledError):
                await publish_task

    await asyncio.wait_for(
        manager.publish(TicketEvent.updated(1, "resolved", "agent@qafusion.demo")),
        timeout=0.5,
    )
    assert slow_one.send_count == 1
    assert slow_two.send_count == 1
    assert healthy.send_count == 2
