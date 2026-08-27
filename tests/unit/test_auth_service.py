import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import Base
from app.security import AuthenticationError
from app.services.auth import (
    AuthorizationError,
    DuplicateUserError,
    authenticate,
    create_user,
    require_role,
)
from app.services.seed import seed_demo_data


def make_seeded_session() -> Session:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = Session(engine)
    seed_demo_data(session)
    return session


def test_authenticate_returns_matching_demo_user():
    with make_seeded_session() as session:
        user = authenticate(session, "agent@qafusion.demo", "Demo123!")

        assert user.role == "agent"
        assert user.name == "Agent Demo"


@pytest.mark.parametrize("email,password", [
    ("missing@qafusion.demo", "Demo123!"),
    ("agent@qafusion.demo", "wrong"),
])
def test_authenticate_rejects_invalid_credentials(email: str, password: str):
    with make_seeded_session() as session:
        with pytest.raises(AuthenticationError, match="Invalid email or password"):
            authenticate(session, email, password)


def test_authenticate_verifies_password_against_dummy_hash_for_missing_email(monkeypatch):
    calls = []

    def record_verify(password, encoded):
        calls.append((password, encoded))
        return False

    monkeypatch.setattr("app.services.auth.verify_password", record_verify)
    with make_seeded_session() as session:
        with pytest.raises(AuthenticationError, match="Invalid email or password"):
            authenticate(session, "missing@qafusion.demo", "wrong")

    assert calls == [
        (
            "wrong",
            "scrypt$00112233445566778899aabbccddeeff$2130ce473762dcaa8676b24ae8ef2b9e4b8382c2b1f49d8d6ff6dd8392d381e581bb891366fa807d7dde50fa582f6c99d44c29b63ecf5087e59e0b51be7d2943",
        )
    ]


def test_duplicate_email_is_a_domain_conflict():
    with make_seeded_session() as session:
        admin = authenticate(session, "admin@qafusion.demo", "Demo123!")
        with pytest.raises(DuplicateUserError, match="already exists"):
            create_user(
                session,
                admin,
                email=" AGENT@QAFUSION.DEMO ",
                name="Other",
                role="agent",
                password="Demo123!",
            )


def test_require_role_accepts_listed_role_and_rejects_other_roles():
    with make_seeded_session() as session:
        agent = authenticate(session, "agent@qafusion.demo", "Demo123!")

        assert require_role(agent, "agent", "admin") is agent
        with pytest.raises(AuthorizationError, match="Administrator role required"):
            require_role(agent, "admin")
