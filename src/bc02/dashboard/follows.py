"""Durable workspace follows and read markers. No identity or conversation data."""

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path


class Follows:
    def __init__(self, path: Path, workspace: str) -> None:
        self.path = path
        self.workspace = workspace

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS follows ("
                "workspace TEXT, topic TEXT, PRIMARY KEY (workspace, topic))"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS seen ("
                "workspace TEXT, topic TEXT, story TEXT, revision TEXT, "
                "PRIMARY KEY (workspace, topic, story, revision))"
            )
            yield db

    def read(self) -> tuple[set[str], set[tuple[str, str, str]]]:
        if not self.path.exists():
            return set(), set()
        with self.connect() as db:
            topics = db.execute("SELECT topic FROM follows WHERE workspace=?", (self.workspace,))
            markers = db.execute(
                "SELECT topic, story, revision FROM seen WHERE workspace=?", (self.workspace,)
            )
            return {topic for (topic,) in topics}, set(markers)

    def followed_topics(self) -> set[str]:
        """Read the dashboard's topic priorities from the worker's read-only mount."""
        if not self.path.is_file():
            return set()
        uri = self.path.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            if not db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='follows'"
            ).fetchone():
                return set()
            return {
                topic
                for (topic,) in db.execute(
                    "SELECT topic FROM follows WHERE workspace=?", (self.workspace,)
                )
            }

    def toggle(self, topic: str, active: bool) -> None:
        with self.connect() as db:
            if active:
                db.execute("INSERT OR IGNORE INTO follows VALUES (?, ?)", (self.workspace, topic))
            else:
                db.execute(
                    "DELETE FROM follows WHERE workspace=? AND topic=?", (self.workspace, topic)
                )

    def mark(self, topic: str, story: str, revision: str) -> None:
        with self.connect() as db:
            db.execute(
                "INSERT OR IGNORE INTO seen VALUES (?, ?, ?, ?)",
                (self.workspace, topic, story, revision),
            )
