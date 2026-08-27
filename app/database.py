from collections.abc import Generator
from importlib.resources import files

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.models import Base


def create_database_engine(database_url: str) -> Engine:
    options = {"pool_pre_ping": True}
    if database_url.startswith("sqlite"):
        options["connect_args"] = {"check_same_thread": False}
    return create_engine(database_url, **options)


settings = get_settings()
engine = create_database_engine(settings.database_url)
SessionFactory = sessionmaker(bind=engine, expire_on_commit=False)


def create_schema(target_engine: Engine = engine) -> None:
    config = Config()
    config.set_main_option("script_location", str(files("migrations")))
    with target_engine.begin() as connection:
        Base.metadata.create_all(connection)
        config.attributes["connection"] = connection
        command.upgrade(config, "head")


def ensure_ticket_service_area(target_engine: Engine) -> None:
    create_schema(target_engine)


def get_session() -> Generator[Session, None, None]:
    with SessionFactory() as session:
        yield session
