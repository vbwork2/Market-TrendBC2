"""Database setup shared by commands and the dashboard."""

import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url


def database_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite:///data/bc02.db")


def fixture_database_url(url: str | None = None) -> str:
    """Keep explicit fixture commands in a dedicated test database, away from live data."""
    target = url or os.getenv("TEST_DATABASE_URL") or "sqlite:///data/bc02_test.db"
    parsed = make_url(target)
    database = parsed.database or ""
    if parsed.get_backend_name() not in {"sqlite", "postgresql"}:
        raise ValueError("Fixture commands support SQLite and PostgreSQL test databases only")
    name = Path(database).stem if parsed.get_backend_name() == "sqlite" else database
    if "test" not in name.casefold():
        raise ValueError("Fixture commands require a dedicated database with 'test' in its name")
    live = make_url(database_url())
    if parsed.get_backend_name() == live.get_backend_name() == "sqlite":
        same_database = Path(database).resolve() == Path(live.database or "").resolve()
    else:
        # Different credentials or driver spellings can still reach the same database.
        same_database = (parsed.get_backend_name(), parsed.host, parsed.port or 5432, database) == (
            live.get_backend_name(),
            live.host,
            live.port or 5432,
            live.database,
        )
    if same_database:
        raise ValueError("Fixture database must differ from DATABASE_URL")
    return target


def migrate(url: str) -> None:
    Path("data").mkdir(exist_ok=True)
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    previous = os.environ.pop("DATABASE_URL", None)
    try:
        command.upgrade(config, "head")
    finally:
        if previous is not None:
            os.environ["DATABASE_URL"] = previous


def engine_for(url: str | None = None) -> Engine:
    return create_engine(url or database_url())
