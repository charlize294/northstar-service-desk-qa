from collections.abc import Generator

from sqlalchemy import Engine, create_engine, inspect, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.models import Base
from app.service_areas import SERVICE_AREA_CHECK_CONSTRAINT


def create_database_engine(database_url: str) -> Engine:
    options = {"pool_pre_ping": True}
    if database_url.startswith("sqlite"):
        options["connect_args"] = {"check_same_thread": False}
    return create_engine(database_url, **options)


settings = get_settings()
engine = create_database_engine(settings.database_url)
SessionFactory = sessionmaker(bind=engine, expire_on_commit=False)


def create_schema(target_engine: Engine = engine) -> None:
    Base.metadata.create_all(target_engine)
    ensure_ticket_service_area(target_engine)


def ensure_ticket_service_area(target_engine: Engine) -> None:
    if target_engine.dialect.name != "sqlite":
        return

    inspector = inspect(target_engine)
    if "tickets" not in inspector.get_table_names():
        return
    ticket_columns = {column["name"] for column in inspector.get_columns("tickets")}
    if "service_area" not in ticket_columns:
        with target_engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE tickets ADD COLUMN service_area VARCHAR(48) "
                    "NOT NULL DEFAULT 'identity_access' "
                    f"CHECK ({SERVICE_AREA_CHECK_CONSTRAINT})"
                )
            )

    with target_engine.begin() as connection:
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_tickets_service_area "
                "ON tickets (service_area)"
            )
        )


def get_session() -> Generator[Session, None, None]:
    with SessionFactory() as session:
        yield session
