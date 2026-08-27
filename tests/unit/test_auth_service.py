import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import Base, User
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


def test_authenticate_rejects_missing_user_even_if_dummy_verification_succeeds(monkeypatch):
    monkeypatch.setattr("app.services.auth.verify_password", lambda _password, _hash: True)

    with make_seeded_session() as session:
        with pytest.raises(AuthenticationError, match="Invalid email or password"):
            authenticate(session, "missing@qafusion.demo", "anything")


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


def test_concurrent_duplicate_email_is_normalized_to_domain_conflict(tmp_path, monkeypatch):
    database_path = tmp_path / "concurrent-users.db"
    engine = create_engine(
        f"sqlite:///{database_path.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        seed_demo_data(session)
        session.commit()

    from app.services import auth as auth_service

    real_hash_password = auth_service.hash_password
    ready_to_insert = threading.Barrier(2)

    def synchronized_hash(password):
        encoded = real_hash_password(password)
        ready_to_insert.wait(timeout=10)
        return encoded

    monkeypatch.setattr(auth_service, "hash_password", synchronized_hash)

    def create_concurrently(email):
        with factory() as session:
            admin = session.scalar(select(User).where(User.role == "admin"))
            try:
                create_user(
                    session,
                    admin,
                    email=email,
                    name="Concurrent User",
                    role="agent",
                    password="Demo123!",
                )
            except Exception as exc:  # Return the public outcome from each request.
                return exc
            return "created"

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(
            executor.map(
                create_concurrently,
                (" Race@Example.Test ", "race@example.test"),
            )
        )

    assert outcomes.count("created") == 1
    duplicates = [outcome for outcome in outcomes if isinstance(outcome, DuplicateUserError)]
    assert len(duplicates) == 1
    assert str(duplicates[0]) == "A user with that email already exists"
    with factory() as session:
        assert len(
            session.scalars(select(User).where(User.email == "race@example.test")).all()
        ) == 1

    engine.dispose()


def test_require_role_accepts_listed_role_and_rejects_other_roles():
    with make_seeded_session() as session:
        agent = authenticate(session, "agent@qafusion.demo", "Demo123!")

        assert require_role(agent, "agent", "admin") is agent
        with pytest.raises(AuthorizationError, match="Administrator role required"):
            require_role(agent, "admin")
