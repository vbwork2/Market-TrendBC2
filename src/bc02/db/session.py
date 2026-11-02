"""Database setup shared by commands and the dashboard."""

import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine


def database_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite:///data/bc02.db")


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
