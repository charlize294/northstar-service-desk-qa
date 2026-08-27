import pytest

from app.config import Settings
from scripts.reset_demo import main, reset_demo_database


def test_reset_demo_database_requires_explicit_confirmation() -> None:
    settings = Settings(
        app_env="demo",
        secret_key="t" * 32,
        database_url="sqlite://",
    )

    with pytest.raises(RuntimeError, match="--yes"):
        reset_demo_database(settings, confirmed=False)


def test_reset_demo_cli_uses_northstar_request_language(monkeypatch, capsys) -> None:
    monkeypatch.setattr("scripts.reset_demo.get_settings", lambda: object())
    monkeypatch.setattr(
        "scripts.reset_demo.reset_demo_database",
        lambda _settings, confirmed: "sqlite:///demo.db" if confirmed else "",
    )

    assert main(["--yes"]) == 0

    output = capsys.readouterr().out
    assert output == (
        "Reset Northstar Internal Services demo requests in sqlite:///demo.db\n"
    )


def test_reset_demo_help_uses_northstar_request_language(capsys) -> None:
    with pytest.raises(SystemExit) as error:
        main(["--help"])

    assert error.value.code == 0
    help_text = capsys.readouterr().out
    assert "Northstar" in help_text
    assert "requests" in help_text
    assert "QAFusion" not in help_text
    assert "tickets" not in help_text
