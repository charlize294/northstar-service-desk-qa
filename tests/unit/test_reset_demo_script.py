import pytest

from app.config import Settings
from scripts.reset_demo import reset_demo_database


def test_reset_demo_database_requires_explicit_confirmation() -> None:
    settings = Settings(
        app_env="demo",
        secret_key="test-secret",
        database_url="sqlite://",
    )

    with pytest.raises(RuntimeError, match="--yes"):
        reset_demo_database(settings, confirmed=False)
