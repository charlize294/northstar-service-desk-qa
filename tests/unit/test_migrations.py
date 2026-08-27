import os
import subprocess
import sys
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from app import database
from app.service_areas import SERVICE_AREA_CHECK_CONSTRAINT

REVISION = "20260827_add_ticket_service_area"
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _revision(engine) -> str:
    with engine.connect() as connection:
        return connection.scalar(text("SELECT version_num FROM alembic_version"))


def _service_area_schema(engine) -> tuple[dict, list[dict], list[dict]]:
    inspector = inspect(engine)
    columns = {column["name"]: column for column in inspector.get_columns("tickets")}
    return (
        columns["service_area"],
        inspector.get_check_constraints("tickets"),
        (inspector.get_indexes("tickets")),
    )


def _assert_service_area_contract(engine) -> None:
    column, constraints, indexes = _service_area_schema(engine)
    normalized_default = str(column["default"]).strip("()")

    assert str(column["type"]).upper() == "VARCHAR(48)"
    assert column["nullable"] is False
    assert normalized_default == "'identity_access'"
    assert any(
        constraint["sqltext"].replace(" ", "") == SERVICE_AREA_CHECK_CONSTRAINT.replace(" ", "")
        for constraint in constraints
    )
    assert any(
        index["name"] == "ix_tickets_service_area" and index["column_names"] == ["service_area"]
        for index in indexes
    )


def _downgrade_to_base(engine) -> None:
    config = Config(PROJECT_ROOT / "alembic.ini")
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "base")


def test_create_schema_migrates_fresh_sqlite_on_the_supplied_engine_connection():
    engine = create_engine("sqlite://")

    database.create_schema(engine)

    assert _revision(engine) == REVISION
    _assert_service_area_contract(engine)


def test_create_schema_upgrades_a_legacy_sqlite_table_and_preserves_rows():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(
            text("CREATE TABLE tickets (id INTEGER PRIMARY KEY, title VARCHAR(160) NOT NULL)")
        )
        connection.execute(
            text("INSERT INTO tickets (id, title) VALUES (42, 'Legacy VPN failure')")
        )

    database.create_schema(engine)

    assert _revision(engine) == REVISION
    _assert_service_area_contract(engine)
    with engine.connect() as connection:
        row = (
            connection.execute(text("SELECT id, title, service_area FROM tickets WHERE id = 42"))
            .mappings()
            .one()
        )
    assert row == {
        "id": 42,
        "title": "Legacy VPN failure",
        "service_area": "identity_access",
    }


def test_create_schema_repairs_an_incomplete_preexisting_service_area_column():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(
            text("CREATE TABLE tickets (id INTEGER PRIMARY KEY, service_area VARCHAR(48))")
        )
        connection.execute(text("INSERT INTO tickets (id, service_area) VALUES (7, NULL)"))

    database.create_schema(engine)

    _assert_service_area_contract(engine)
    with engine.connect() as connection:
        assert (
            connection.scalar(text("SELECT service_area FROM tickets WHERE id = 7"))
            == "identity_access"
        )
        with pytest.raises(IntegrityError):
            connection.execute(text("UPDATE tickets SET service_area = 'unsupported' WHERE id = 7"))


def test_alembic_cli_upgrades_the_configured_database_url(tmp_path):
    database_path = tmp_path / "configured-cli.db"
    database_url = f"sqlite:///{database_path.as_posix()}"
    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.execute(
            text("CREATE TABLE tickets (id INTEGER PRIMARY KEY, title VARCHAR(160) NOT NULL)")
        )
        connection.execute(text("INSERT INTO tickets (id, title) VALUES (3, 'CLI legacy')"))
    engine.dispose()

    environment = os.environ.copy()
    environment.update(
        {
            "DATABASE_URL": database_url,
            "SECRET_KEY": "t" * 32,
            "DEMO_DATA_RESET_ON_START": "false",
        }
    )
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    configured_engine = create_engine(database_url)
    assert _revision(configured_engine) == REVISION
    _assert_service_area_contract(configured_engine)
    with configured_engine.connect() as connection:
        assert connection.scalar(text("SELECT service_area FROM tickets WHERE id = 3")) == (
            "identity_access"
        )
    configured_engine.dispose()


def test_downgrade_removes_service_area_schema_and_preserves_ticket_rows():
    engine = create_engine("sqlite://")
    database.create_schema(engine)
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO users "
                "(id, email, name, password_hash, role, created_at) "
                "VALUES (1, 'legacy@example.test', 'Legacy', 'hash', 'customer', CURRENT_TIMESTAMP)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO tickets "
                "(id, title, description, status, priority, service_area, customer_id, "
                "created_at, updated_at) "
                "VALUES (9, 'Legacy ticket', 'Preserve me', 'open', 'medium', "
                "'identity_access', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
        )

    _downgrade_to_base(engine)

    inspector = inspect(engine)
    assert "service_area" not in {column["name"] for column in inspector.get_columns("tickets")}
    assert "ix_tickets_service_area" not in {
        index["name"] for index in inspector.get_indexes("tickets")
    }
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT title FROM tickets WHERE id = 9")) == (
            "Legacy ticket"
        )

    database.create_schema(engine)

    assert _revision(engine) == REVISION
    _assert_service_area_contract(engine)
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT service_area FROM tickets WHERE id = 9")) == (
            "identity_access"
        )


@pytest.mark.skipif(
    not os.environ.get("MYSQL_TEST_DATABASE_URL"),
    reason="MYSQL_TEST_DATABASE_URL is not configured",
)
def test_create_schema_applies_service_area_migration_to_mysql():
    engine = database.create_database_engine(os.environ["MYSQL_TEST_DATABASE_URL"])

    database.create_schema(engine)

    assert _revision(engine) == REVISION
    _assert_service_area_contract(engine)
