from datetime import UTC, datetime

from sqlalchemy import select

from app.models import AuditEvent, Ticket, User
from app.services.tickets import list_ticket_activity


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


def test_ticket_activity_is_ticket_scoped_newest_first_and_loads_actors(session_factory):
    with session_factory() as session:
        ticket = session.scalar(select(Ticket).order_by(Ticket.id))
        actor = session.scalar(select(User).where(User.email == "agent@qafusion.demo"))
        created_at = datetime(2026, 8, 1, 9, 0, tzinfo=UTC)
        first = AuditEvent(
            ticket_id=ticket.id,
            actor_id=actor.id,
            action="ticket.updated",
            detail="status:open->in_progress",
            created_at=created_at,
        )
        second = AuditEvent(
            ticket_id=ticket.id,
            actor_id=actor.id,
            action="ticket.updated",
            detail="priority:medium->high",
            created_at=created_at,
        )
        session.add_all((first, second))
        session.commit()
        first_id, second_id = first.id, second.id
        session.expunge_all()

        activity = list_ticket_activity(session, ticket.id)

    added_activity = [event for event in activity if event.id in {first_id, second_id}]
    assert [event.id for event in added_activity] == [second_id, first_id]
    assert [event.actor.email for event in added_activity] == [
        "agent@qafusion.demo",
        "agent@qafusion.demo",
    ]
