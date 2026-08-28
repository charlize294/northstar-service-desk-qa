import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.services.seed as seed_module
from app.models import AuditEvent, Base, Ticket, User
from app.services.seed import DEMO_PASSWORD, DEMO_TICKETS, reset_demo_data, seed_demo_data


def make_session() -> Session:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return Session(engine)


def test_seed_demo_users_is_idempotent():
    with make_session() as session:
        seed_demo_data(session)
        seed_demo_data(session)

        roles = sorted(session.scalars(select(User.role)).all())

        assert roles == ["admin", "agent", "customer"]
        assert DEMO_PASSWORD == "Demo123!"


def test_seed_demo_data_creates_recruiter_ready_tickets():
    with make_session() as session:
        seed_demo_data(session)

        tickets = session.scalars(select(Ticket).order_by(Ticket.id)).all()

        assert [ticket.status for ticket in tickets] == ["open", "in_progress", "resolved"]
        assert {ticket.priority for ticket in tickets} == {"low", "medium", "high"}
        assert all(ticket.customer_id for ticket in tickets)


def test_seed_demo_data_models_service_areas_and_audit_lifecycles():
    with make_session() as session:
        seed_demo_data(session)

        tickets = session.scalars(select(Ticket).order_by(Ticket.id)).all()
        events = session.scalars(select(AuditEvent).order_by(AuditEvent.id)).all()
        events_by_ticket = {
            ticket.id: [event for event in events if event.ticket_id == ticket.id]
            for ticket in tickets
        }

        assert {ticket.service_area for ticket in tickets} >= {
            "identity_access",
            "network_remote_work",
            "collaboration_tools",
        }
        assert sum(event.action == "ticket.created" for event in events) == len(tickets)
        for ticket in tickets:
            created_events = [
                event
                for event in events_by_ticket[ticket.id]
                if event.action == "ticket.created"
            ]
            assert len(created_events) == 1
            assert created_events[0].actor_id == ticket.customer_id
            assert "business impact" in created_events[0].detail.lower()

        payroll_access = next(
            ticket for ticket in tickets if ticket.title == "Payroll portal access"
        )
        assert (payroll_access.service_area, payroll_access.priority, payroll_access.status) == (
            "identity_access",
            "high",
            "open",
        )
        assert payroll_access.assignee_id is None

        vpn_calls = next(
            ticket for ticket in tickets if ticket.title == "VPN disconnects during calls"
        )
        assert (vpn_calls.service_area, vpn_calls.priority, vpn_calls.status) == (
            "network_remote_work",
            "medium",
            "in_progress",
        )
        assert vpn_calls.assignee_id is not None

        workspace_access = next(
            ticket for ticket in tickets if ticket.title == "Update distribution list"
        )
        assert (
            workspace_access.service_area,
            workspace_access.priority,
            workspace_access.status,
        ) == ("collaboration_tools", "low", "resolved")
        assert workspace_access.assignee_id is not None
        assert any(
            event.action == "ticket.updated"
            and "status:in_progress->resolved" in event.detail
            and "resolution:" in event.detail
            for event in events_by_ticket[workspace_access.id]
        )


def test_reset_demo_data_preserves_unrelated_records():
    with make_session() as session:
        seed_demo_data(session)
        external_user = User(
            email="real.customer@example.com",
            name="External Customer",
            role="customer",
            password_hash="not-a-demo-password",
        )
        session.add(external_user)
        session.flush()
        external_ticket = Ticket(
            title="Keep this ticket",
            description="This record is outside the known demo-data boundary.",
            status="open",
            priority="high",
            customer_id=external_user.id,
        )
        session.add(external_ticket)
        session.commit()

        reset_demo_data(session)

        remaining_external = session.scalar(
            select(Ticket).where(Ticket.title == "Keep this ticket")
        )
        demo_titles = set(
            session.scalars(
                select(Ticket.title)
                .join(User, Ticket.customer_id == User.id)
                .where(User.email == "customer@qafusion.demo")
            ).all()
        )
        assert remaining_external is not None
        assert demo_titles == {ticket[0] for ticket in DEMO_TICKETS}


def test_reset_demo_data_rolls_back_when_reseeding_hash_fails(monkeypatch):
    with make_session() as session:
        seed_demo_data(session)
        session.commit()
        original_users = {
            user.email: user.password_hash
            for user in session.scalars(select(User)).all()
            if user.email in seed_module.DEMO_EMAILS
        }
        original_ticket_titles = session.scalars(
            select(Ticket.title).order_by(Ticket.id)
        ).all()
        original_audit_details = session.scalars(
            select(AuditEvent.detail).order_by(AuditEvent.id)
        ).all()
        session.rollback()

        def fail_hash(_password: str) -> str:
            raise RuntimeError("hashing failed")

        monkeypatch.setattr(seed_module, "hash_password", fail_hash)

        with pytest.raises(RuntimeError, match="hashing failed"):
            reset_demo_data(session)

        assert {
            user.email: user.password_hash
            for user in session.scalars(select(User)).all()
            if user.email in seed_module.DEMO_EMAILS
        } == original_users
        assert (
            session.scalars(select(Ticket.title).order_by(Ticket.id)).all()
            == original_ticket_titles
        )
        assert (
            session.scalars(select(AuditEvent.detail).order_by(AuditEvent.id)).all()
            == original_audit_details
        )
