"""Safely replace Northstar Internal Services demo records in the configured database.

Run from the repository root with explicit confirmation:

    python -m scripts.reset_demo --yes

Only records tied to the fictional ``@qafusion.demo`` identities are replaced;
unrelated users and requests are preserved.
"""

import argparse
from collections.abc import Sequence

from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import create_database_engine, create_schema
from app.services.seed import reset_demo_data


def reset_demo_database(settings: Settings, *, confirmed: bool) -> str:
    """Reset the configured demo dataset and return a credential-safe DB label."""

    if not confirmed:
        raise RuntimeError("Refusing to reset demo data without --yes")

    engine = create_database_engine(settings.database_url)
    try:
        create_schema(engine)
        with Session(engine) as session:
            reset_demo_data(session)
    finally:
        engine.dispose()
    return make_url(settings.database_url).render_as_string(hide_password=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Replace only the known fictional Northstar Internal Services demo users, "
            "their requests, "
            "and related audit events in the configured database."
        )
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="confirm the targeted demo-data reset",
    )
    args = parser.parse_args(argv)
    try:
        database_label = reset_demo_database(get_settings(), confirmed=args.yes)
    except RuntimeError as exc:
        parser.error(str(exc))
    print(f"Reset Northstar Internal Services demo requests in {database_label}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
