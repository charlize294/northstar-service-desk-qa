import os
import socket
import threading
import time
from collections.abc import Generator
from urllib.request import urlopen

import pytest
import uvicorn
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.testclient import TestClient

os.environ.setdefault("SECRET_KEY", "t" * 32)

from app.config import Settings
from app.main import create_app
from app.models import Base, Ticket, User
from app.services.seed import seed_demo_data


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Run sync Playwright tests after pytest-asyncio tests in the shared process."""
    non_ui_items = [item for item in items if "ui" not in item.keywords]
    ui_items = [item for item in items if "ui" in item.keywords]
    items[:] = [*non_ui_items, *ui_items]


@pytest.fixture
def session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        seed_demo_data(session)
        session.commit()
    return factory


@pytest.fixture
def client(session_factory) -> Generator[TestClient, None, None]:
    settings = Settings(
        app_env="test",
        secret_key="t" * 32,
        database_url="sqlite://",
        demo_data_reset_on_start=False,
    )
    application = create_app(settings=settings, session_factory=session_factory)
    with TestClient(application) as test_client:
        yield test_client


def login_headers(client: TestClient, email: str) -> dict[str, str]:
    response = client.post(
        "/api/auth/token",
        json={"email": email, "password": "Demo123!"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def login_token(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/auth/token",
        json={"email": email, "password": "Demo123!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def customer_headers(client: TestClient) -> dict[str, str]:
    return login_headers(client, "customer@qafusion.demo")


@pytest.fixture
def agent_headers(client: TestClient) -> dict[str, str]:
    return login_headers(client, "agent@qafusion.demo")


@pytest.fixture
def agent_token(client: TestClient) -> str:
    return login_token(client, "agent@qafusion.demo")


@pytest.fixture
def admin_headers(client: TestClient) -> dict[str, str]:
    return login_headers(client, "admin@qafusion.demo")


@pytest.fixture
def agent_user(session_factory) -> User:
    with session_factory() as session:
        return session.scalar(select(User).where(User.role == "agent"))


@pytest.fixture
def seeded_ticket(session_factory) -> Ticket:
    with session_factory() as session:
        return session.scalar(select(Ticket).order_by(Ticket.id))


def _shutdown_live_server(server, thread, port_socket) -> None:
    server.should_exit = True
    thread.join(timeout=5)
    if not thread.is_alive():
        port_socket.close()
        return
    server.force_exit = True
    port_socket.close()
    thread.join(timeout=5)
    if thread.is_alive():
        raise RuntimeError("UI test server did not shut down")


@pytest.fixture
def live_server_url(tmp_path_factory) -> Generator[str, None, None]:
    database_path = tmp_path_factory.mktemp("qafusion-ui") / "ui-tests.db"
    engine = create_engine(
        f"sqlite:///{database_path.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        seed_demo_data(session)
        session.commit()
    settings = Settings(
        app_env="test",
        secret_key="t" * 32,
        database_url=f"sqlite:///{database_path.as_posix()}",
        demo_data_reset_on_start=False,
    )
    application = create_app(settings=settings, session_factory=factory)
    port_socket = socket.socket()
    port_socket.bind(("127.0.0.1", 0))
    port_socket.listen()
    port = port_socket.getsockname()[1]
    server = uvicorn.Server(
        uvicorn.Config(application, host="127.0.0.1", port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, kwargs={"sockets": [port_socket]}, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(40):
            try:
                with urlopen(f"{url}/api/health", timeout=1) as response:
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(0.1)
        else:
            server.should_exit = True
            raise RuntimeError("UI test server did not become ready")
        yield url
    finally:
        _shutdown_live_server(server, thread, port_socket)
