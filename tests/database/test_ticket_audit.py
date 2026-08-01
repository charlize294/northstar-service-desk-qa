from sqlalchemy import select

from app.models import AuditEvent


def test_ticket_create_and_update_are_audited(
    client, customer_headers, agent_headers, session_factory
):
    created = client.post(
        "/api/tickets",
        headers=customer_headers,
        json={
            "title": "Access badge inactive",
            "description": "The issued badge is not opening the office turnstile.",
            "priority": "high",
        },
    ).json()

    response = client.patch(
        f"/api/tickets/{created['id']}",
        headers=agent_headers,
        json={"status": "in_progress"},
    )
    assert response.status_code == 200

    with session_factory() as session:
        events = session.scalars(
            select(AuditEvent)
            .where(AuditEvent.ticket_id == created["id"])
            .order_by(AuditEvent.id)
        ).all()

    assert [event.action for event in events] == ["ticket.created", "ticket.updated"]
    assert events[1].detail == "status:open->in_progress"
