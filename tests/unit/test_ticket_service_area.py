import pytest
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.exc import IntegrityError

from app import database
from app.models import Base, Ticket, User
from app.schemas import TicketCreate
from app.services.tickets import create_ticket, update_ticket


def test_ticket_service_area_defaults_to_identity_access_when_saved(session_factory):
    with session_factory() as session:
        customer = session.scalar(select(User).where(User.role == "customer"))
        ticket = Ticket(
            title="Cannot access the account portal",
            description="Sign-in is rejected after password reset.",
            customer_id=customer.id,
        )

        session.add(ticket)
        session.commit()
        session.refresh(ticket)

        assert ticket.service_area == "identity_access"


def test_ticket_create_accepts_known_service_area():
    ticket = TicketCreate(
        title="Meeting room display is unavailable",
        description="The display remains blank when connected.",
        service_area="workplace_technology",
    )

    assert ticket.service_area == "workplace_technology"


def test_new_ticket_schema_has_service_area_database_default():
    engine = create_engine("sqlite://")

    Base.metadata.create_all(engine)

    columns = {column["name"]: column for column in inspect(engine).get_columns("tickets")}
    assert columns["service_area"]["default"] == "'identity_access'"


def test_create_ticket_defaults_service_area_for_legacy_callers(session_factory):
    with session_factory() as session:
        customer = session.scalar(select(User).where(User.role == "customer"))

        ticket = create_ticket(
            session,
            customer,
            title="Cannot access the account portal",
            description="Sign-in is rejected after password reset.",
            priority="medium",
        )

        assert ticket.service_area == "identity_access"


def test_update_ticket_preserves_service_area_for_legacy_callers(session_factory):
    with session_factory() as session:
        customer = session.scalar(select(User).where(User.role == "customer"))
        agent = session.scalar(select(User).where(User.role == "agent"))
        ticket = Ticket(
            title="VPN disconnects during meetings",
            description="Remote connections drop whenever a video call starts.",
            customer_id=customer.id,
            service_area="network_remote_work",
        )
        session.add(ticket)
        session.commit()

        updated_ticket = update_ticket(
            session,
            agent,
            ticket.id,
            status="in_progress",
            priority="high",
        )

        assert updated_ticket.service_area == "network_remote_work"


def test_ticket_service_area_is_added_to_existing_sqlite_ticket_tables():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(
            text("CREATE TABLE tickets (id INTEGER PRIMARY KEY, title VARCHAR(160) NOT NULL)")
        )
        connection.execute(
            text("INSERT INTO tickets (id, title) VALUES (:id, :title)"),
            {"id": 42, "title": "Legacy VPN connection failure"},
        )

    database.ensure_ticket_service_area(engine)

    columns = {column["name"]: column for column in inspect(engine).get_columns("tickets")}
    assert columns["service_area"]["default"] == "'identity_access'"
    assert columns["service_area"]["nullable"] is False
    indexes = {index["name"] for index in inspect(engine).get_indexes("tickets")}
    assert "ix_tickets_service_area" in indexes
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT version_num FROM alembic_version")) == (
            "20260827_add_ticket_service_area"
        )
    with engine.connect() as connection:
        legacy_ticket = (
            connection.execute(
                text("SELECT id, title, service_area FROM tickets WHERE id = :id"), {"id": 42}
            )
            .mappings()
            .one()
        )
    assert legacy_ticket == {
        "id": 42,
        "title": "Legacy VPN connection failure",
        "service_area": "identity_access",
    }

    with engine.connect() as connection:
        with pytest.raises(IntegrityError):
            connection.execute(
                text("UPDATE tickets SET service_area = :service_area WHERE id = :id"),
                {"id": 42, "service_area": "unsupported_service_area"},
            )


def test_ticket_service_area_index_is_added_when_legacy_column_exists():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE tickets ("
                "id INTEGER PRIMARY KEY, "
                "service_area VARCHAR(48) NOT NULL DEFAULT 'identity_access'"
                ")"
            )
        )

    database.ensure_ticket_service_area(engine)

    indexes = {index["name"] for index in inspect(engine).get_indexes("tickets")}
    assert "ix_tickets_service_area" in indexes
