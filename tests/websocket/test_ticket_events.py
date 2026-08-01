import pytest
from starlette.websockets import WebSocketDisconnect


def test_ticket_update_is_broadcast(
    client, agent_token, agent_headers, seeded_ticket
):
    with client.websocket_connect(f"/ws/tickets?token={agent_token}") as socket:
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


def test_invalid_websocket_token_is_closed_with_4401(client):
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect("/ws/tickets?token=invalid") as socket:
            socket.receive_json()

    assert error.value.code == 4401

