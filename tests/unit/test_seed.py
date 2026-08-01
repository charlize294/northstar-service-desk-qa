from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import Base, Ticket, User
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
