from pydantic import ValidationError
import pytest

from app.config import Settings


TEST_SECRET_KEY = "t" * 32


def test_secret_key_rejects_values_shorter_than_32_characters():
    with pytest.raises(ValidationError, match="secret_key"):
        Settings(app_env="test", secret_key="too-short")


def test_secret_key_is_required_when_no_environment_value_is_available(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)

    with pytest.raises(ValidationError, match="secret_key"):
        Settings(_env_file=None, app_env="test")


def test_default_product_name_is_northstar():
    settings = Settings(app_env="test", secret_key=TEST_SECRET_KEY)

    assert settings.app_name == "Northstar Internal Services"


def test_demo_profile_uses_sqlite_and_memory_events():
    settings = Settings(app_env="demo", secret_key=TEST_SECRET_KEY)

    assert settings.database_url.startswith("sqlite:///")
    assert settings.redis_url is None


def test_docker_profile_accepts_mysql_and_redis():
    settings = Settings(
        app_env="docker",
        secret_key=TEST_SECRET_KEY,
        database_url="mysql+pymysql://qafusion:qafusion@db/qafusion",
        redis_url="redis://redis:6379/0",
    )

    assert settings.database_url.startswith("mysql+pymysql://")
    assert settings.redis_url == "redis://redis:6379/0"
