import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import Base
from app.security import AuthenticationError
from app.services.auth import AuthorizationError, authenticate, require_role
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


def test_require_role_accepts_listed_role_and_rejects_other_roles():
    with make_seeded_session() as session:
        agent = authenticate(session, "agent@qafusion.demo", "Demo123!")

        assert require_role(agent, "agent", "admin") is agent
        with pytest.raises(AuthorizationError, match="Administrator role required"):
            require_role(agent, "admin")
