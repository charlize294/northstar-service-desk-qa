from starlette.testclient import TestClient

import app.main as main_module
from app.config import Settings


def test_startup_resets_demo_data_when_configured(monkeypatch, session_factory) -> None:
    startup_actions: list[str] = []
    monkeypatch.setattr(main_module, "SessionFactory", session_factory)
    monkeypatch.setattr(
        main_module,
        "create_schema",
        lambda: startup_actions.append("migrate"),
    )
    monkeypatch.setattr(
        main_module,
        "seed_demo_data",
        lambda _session: startup_actions.append("seed"),
    )
    monkeypatch.setattr(
        main_module,
        "reset_demo_data",
        lambda _session: startup_actions.append("reset"),
        raising=False,
    )
    settings = Settings(
        app_env="demo",
        secret_key="t" * 32,
        database_url="sqlite://",
        demo_data_reset_on_start=True,
    )

    with TestClient(main_module.create_app(settings=settings)):
        pass

    assert startup_actions == ["migrate", "reset"]
