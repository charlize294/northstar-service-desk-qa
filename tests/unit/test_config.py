from app.config import Settings


def test_demo_profile_uses_sqlite_and_memory_events():
    settings = Settings(app_env="demo", secret_key="test-secret")

    assert settings.database_url.startswith("sqlite:///")
    assert settings.redis_url is None


def test_docker_profile_accepts_mysql_and_redis():
    settings = Settings(
        app_env="docker",
        secret_key="test-secret",
        database_url="mysql+pymysql://qafusion:qafusion@db/qafusion",
        redis_url="redis://redis:6379/0",
    )

    assert settings.database_url.startswith("mysql+pymysql://")
    assert settings.redis_url == "redis://redis:6379/0"
