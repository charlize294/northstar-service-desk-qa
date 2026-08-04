from sqlalchemy import select

from app.models import AuditEvent, Ticket, User


def test_customer_creates_and_reads_own_ticket(client, customer_headers):
    create_response = client.post(
        "/api/tickets",
        headers=customer_headers,
        json={
            "title": "Printer offline",
            "description": "The printer on floor four is unavailable.",
            "priority": "high",
            "service_area": "workplace_technology",
        },
    )

    assert create_response.status_code == 201
    created = create_response.json()
    assert created["status"] == "open"
    assert created["priority"] == "high"
    assert created["service_area"] == "workplace_technology"
    assert created["customer"]["email"] == "customer@qafusion.demo"

    read_response = client.get(f"/api/tickets/{created['id']}", headers=customer_headers)
    assert read_response.status_code == 200
    assert read_response.json()["title"] == "Printer offline"


def test_agent_filters_queue_by_service_area_without_cross_area_cache(
    client, agent_headers
):
    identity_response = client.get(
        "/api/tickets",
        headers=agent_headers,
        params={"service_area": "identity_access"},
    )

    assert identity_response.status_code == 200
    identity_tickets = identity_response.json()
    assert identity_tickets
    assert {ticket["service_area"] for ticket in identity_tickets} == {"identity_access"}

    network_response = client.get(
        "/api/tickets",
        headers=agent_headers,
        params={"service_area": "network_remote_work"},
    )

    assert network_response.status_code == 200
    network_tickets = network_response.json()
    assert network_tickets
    assert {ticket["service_area"] for ticket in network_tickets} == {
        "network_remote_work"
    }
    assert {ticket["id"] for ticket in network_tickets} != {
        ticket["id"] for ticket in identity_tickets
    }


def test_agent_filters_ticket_queue(client, agent_headers):
    response = client.get(
        "/api/tickets",
        headers=agent_headers,
        params={"status": "in_progress", "priority": "medium", "search": "VPN"},
    )

    assert response.status_code == 200
    tickets = response.json()
    assert len(tickets) == 1
    assert tickets[0]["title"] == "VPN disconnects during calls"


def test_ticket_queue_cache_is_invalidated_after_create(
    client, customer_headers, session_factory
):
    first_response = client.get("/api/tickets", headers=customer_headers)
    assert first_response.status_code == 200

    with session_factory() as session:
        customer = session.scalar(
            select(User).where(User.email == "customer@qafusion.demo")
        )
        session.add(
            Ticket(
                title="Database-only ticket",
                description="Created outside the route to expose a cached queue response.",
                priority="low",
                status="open",
                customer_id=customer.id,
            )
        )
        session.commit()

    cached_response = client.get("/api/tickets", headers=customer_headers)
    cached_titles = {ticket["title"] for ticket in cached_response.json()}
    assert "Database-only ticket" not in cached_titles

    create_response = client.post(
        "/api/tickets",
        headers=customer_headers,
        json={
            "title": "Route-created ticket",
            "description": "Creating through the route invalidates cached ticket queues.",
            "priority": "medium",
        },
    )
    assert create_response.status_code == 201

    refreshed_response = client.get("/api/tickets", headers=customer_headers)
    refreshed_titles = {ticket["title"] for ticket in refreshed_response.json()}
    assert {"Database-only ticket", "Route-created ticket"} <= refreshed_titles


def test_agent_updates_ticket_status(client, agent_headers, seeded_ticket):
    response = client.patch(
        f"/api/tickets/{seeded_ticket.id}",
        headers=agent_headers,
        json={"status": "in_progress"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"


def test_agent_updates_ticket_service_area_and_audits_change(
    client, agent_headers, seeded_ticket, session_factory
):
    response = client.patch(
        f"/api/tickets/{seeded_ticket.id}",
        headers=agent_headers,
        json={"service_area": "workplace_technology"},
    )

    assert response.status_code == 200
    assert response.json()["service_area"] == "workplace_technology"

    with session_factory() as session:
        audit_event = session.scalar(
            select(AuditEvent)
            .where(
                AuditEvent.ticket_id == seeded_ticket.id,
                AuditEvent.action == "ticket.updated",
            )
            .order_by(AuditEvent.id.desc())
        )

    assert audit_event is not None
    assert audit_event.detail == "service_area:identity_access->workplace_technology"


def test_admin_assigns_ticket_to_agent(
    client, admin_headers, seeded_ticket, agent_user, session_factory
):
    response = client.post(
        f"/api/tickets/{seeded_ticket.id}/assign",
        headers=admin_headers,
        json={"assignee_id": agent_user.id},
    )

    assert response.status_code == 200
    with session_factory() as session:
        persisted = session.get(type(seeded_ticket), seeded_ticket.id)
        assert persisted.assignee_id == agent_user.id
    assert response.json()["assignee"]["email"] == "agent@qafusion.demo"


def test_invalid_ticket_payload_returns_validation_errors(client, customer_headers):
    response = client.post(
        "/api/tickets",
        headers=customer_headers,
        json={"title": "x", "description": "short", "priority": "urgent"},
    )

    assert response.status_code == 422
    invalid_fields = {error["loc"][-1] for error in response.json()["detail"]}
    assert invalid_fields == {"title", "description", "priority"}
