from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration shared by local, Docker, test, and hosted profiles."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Northstar Internal Services"
    app_env: Literal["demo", "test", "docker"] = "demo"
    secret_key: str = Field(min_length=32)
    database_url: str = "sqlite:///./qafusion-demo.db"
    redis_url: str | None = None
    demo_data_reset_on_start: bool = True


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance."""

    return Settings()
