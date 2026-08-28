"""Add the ticket service-area schema contract."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260827_add_ticket_service_area"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_SERVICE_AREA = "identity_access"
SERVICE_AREA_CHECK = (
    "service_area IN ("
    "'identity_access','network_remote_work','devices_peripherals',"
    "'collaboration_tools','workplace_technology')"
)
SERVICE_AREA_CHECK_NAME = "ck_tickets_service_area"
SERVICE_AREA_INDEX_NAME = "ix_tickets_service_area"


def _normalized(sql: object) -> str:
    return "".join(str(sql).lower().split()).strip("()")


def _service_area_column() -> sa.Column:
    return sa.Column(
        "service_area",
        sa.String(length=48),
        nullable=False,
        server_default=sa.text(f"'{DEFAULT_SERVICE_AREA}'"),
    )


def _upgrade_sqlite(inspector: sa.Inspector) -> None:
    columns = {column["name"]: column for column in inspector.get_columns("tickets")}
    constraints = inspector.get_check_constraints("tickets")
    indexes = inspector.get_indexes("tickets")
    service_constraints = [
        constraint
        for constraint in constraints
        if "service_area" in _normalized(constraint["sqltext"])
    ]
    expected_check = _normalized(SERVICE_AREA_CHECK)
    expected_index_exists = any(
        index["name"] == SERVICE_AREA_INDEX_NAME and index["column_names"] == ["service_area"]
        for index in indexes
    )
    column = columns.get("service_area")
    column_is_current = column is not None and (
        getattr(column["type"], "length", None) == 48
        and column["nullable"] is False
        and _normalized(column["default"]) == _normalized(f"'{DEFAULT_SERVICE_AREA}'")
    )
    check_is_current = any(
        _normalized(constraint["sqltext"]) == expected_check for constraint in service_constraints
    ) and all(
        _normalized(constraint["sqltext"]) == expected_check for constraint in service_constraints
    )
    if column_is_current and check_is_current and expected_index_exists:
        return

    if column is not None:
        op.execute(
            sa.text(
                "UPDATE tickets SET service_area = :default WHERE service_area IS NULL"
            ).bindparams(default=DEFAULT_SERVICE_AREA)
        )

    unnamed_unrelated_checks = tuple(
        sa.CheckConstraint(constraint["sqltext"])
        for constraint in constraints
        if constraint["name"] is None and "service_area" not in _normalized(constraint["sqltext"])
    )
    with op.batch_alter_table(
        "tickets",
        recreate="always",
        table_args=unnamed_unrelated_checks,
    ) as batch_op:
        if column is None:
            batch_op.add_column(_service_area_column())
        else:
            batch_op.alter_column(
                "service_area",
                existing_type=column["type"],
                type_=sa.String(length=48),
                nullable=False,
                server_default=sa.text(f"'{DEFAULT_SERVICE_AREA}'"),
            )
        for constraint in service_constraints:
            if constraint["name"] is not None:
                batch_op.drop_constraint(constraint["name"], type_="check")
        batch_op.create_check_constraint(SERVICE_AREA_CHECK_NAME, SERVICE_AREA_CHECK)

        target_index = next(
            (index for index in indexes if index["name"] == SERVICE_AREA_INDEX_NAME),
            None,
        )
        if target_index is not None and not expected_index_exists:
            batch_op.drop_index(SERVICE_AREA_INDEX_NAME)
        if not expected_index_exists:
            batch_op.create_index(SERVICE_AREA_INDEX_NAME, ["service_area"])


def _upgrade_mysql(inspector: sa.Inspector) -> None:
    columns = {column["name"]: column for column in inspector.get_columns("tickets")}
    constraints = inspector.get_check_constraints("tickets")
    indexes = inspector.get_indexes("tickets")
    column = columns.get("service_area")
    if column is None:
        op.add_column("tickets", _service_area_column())
    else:
        op.execute(
            sa.text(
                "UPDATE tickets SET service_area = :default WHERE service_area IS NULL"
            ).bindparams(default=DEFAULT_SERVICE_AREA)
        )
        op.alter_column(
            "tickets",
            "service_area",
            existing_type=column["type"],
            type_=sa.String(length=48),
            nullable=False,
            server_default=sa.text(f"'{DEFAULT_SERVICE_AREA}'"),
        )

    expected_check = _normalized(SERVICE_AREA_CHECK)
    matching_check = False
    for constraint in constraints:
        if "service_area" not in _normalized(constraint["sqltext"]):
            continue
        if _normalized(constraint["sqltext"]) == expected_check:
            matching_check = True
        elif constraint["name"] is not None:
            op.drop_constraint(constraint["name"], "tickets", type_="check")
    if not matching_check:
        op.create_check_constraint(
            SERVICE_AREA_CHECK_NAME,
            "tickets",
            SERVICE_AREA_CHECK,
        )

    target_index = next(
        (index for index in indexes if index["name"] == SERVICE_AREA_INDEX_NAME),
        None,
    )
    if target_index is not None and target_index["column_names"] != ["service_area"]:
        op.drop_index(SERVICE_AREA_INDEX_NAME, table_name="tickets")
        target_index = None
    if target_index is None:
        op.create_index(SERVICE_AREA_INDEX_NAME, "tickets", ["service_area"])


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "tickets" not in inspector.get_table_names():
        return
    if bind.dialect.name == "sqlite":
        _upgrade_sqlite(inspector)
    else:
        _upgrade_mysql(inspector)


def _downgrade_sqlite(inspector: sa.Inspector) -> None:
    constraints = inspector.get_check_constraints("tickets")
    indexes = inspector.get_indexes("tickets")
    unnamed_unrelated_checks = tuple(
        sa.CheckConstraint(constraint["sqltext"])
        for constraint in constraints
        if constraint["name"] is None and "service_area" not in _normalized(constraint["sqltext"])
    )
    with op.batch_alter_table(
        "tickets",
        recreate="always",
        table_args=unnamed_unrelated_checks,
    ) as batch_op:
        for constraint in constraints:
            if constraint["name"] is not None and "service_area" in _normalized(
                constraint["sqltext"]
            ):
                batch_op.drop_constraint(constraint["name"], type_="check")
        if any(index["name"] == SERVICE_AREA_INDEX_NAME for index in indexes):
            batch_op.drop_index(SERVICE_AREA_INDEX_NAME)
        batch_op.drop_column("service_area")


def _downgrade_mysql(inspector: sa.Inspector) -> None:
    for constraint in inspector.get_check_constraints("tickets"):
        if constraint["name"] is not None and "service_area" in _normalized(constraint["sqltext"]):
            op.drop_constraint(constraint["name"], "tickets", type_="check")
    if any(index["name"] == SERVICE_AREA_INDEX_NAME for index in inspector.get_indexes("tickets")):
        op.drop_index(SERVICE_AREA_INDEX_NAME, table_name="tickets")
    op.drop_column("tickets", "service_area")


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "tickets" not in inspector.get_table_names():
        return
    if "service_area" not in {column["name"] for column in inspector.get_columns("tickets")}:
        return
    if bind.dialect.name == "sqlite":
        _downgrade_sqlite(inspector)
    else:
        _downgrade_mysql(inspector)
