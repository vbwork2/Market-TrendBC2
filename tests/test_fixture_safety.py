"""Fixture commands must never change a live database or merge into live stories."""

from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_process import process, seed

from bc02 import cli
from bc02.config import load_config
from bc02.db.models import Article, CrawlRun, Domain, RawDocument
from bc02.db.session import fixture_database_url
from bc02.pipeline.runner import run_fixture


@pytest.mark.parametrize(
    "target",
    [
        "sqlite:///data/bc02.db",
        "sqlite:///test_folder/live.db",
        "sqlite:///:memory:",
        "postgresql+psycopg://user:secret@localhost/live",
    ],
)
def test_fixture_rejects_databases_without_a_test_name(monkeypatch, target):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValueError, match="test") as error:
        fixture_database_url(target)
    assert "secret" not in str(error.value)


@pytest.mark.parametrize(
    "live,target",
    [
        ("sqlite:///data/shared_test.db", "sqlite:///data/../data/shared_test.db"),
        ("sqlite:///data/shared_test.db", "sqlite+pysqlite:///data/shared_test.db"),
        (
            "postgresql+psycopg://live:secret@localhost/shared_test",
            "postgresql://other:password@localhost:5432/shared_test",
        ),
    ],
)
def test_fixture_rejects_live_database_even_when_its_name_contains_test(monkeypatch, live, target):
    monkeypatch.setenv("DATABASE_URL", live)
    with pytest.raises(ValueError, match="differ") as error:
        fixture_database_url(target)
    assert "secret" not in str(error.value) and "password" not in str(error.value)


def test_default_fixture_database_is_independent_of_live_database(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///data/live.db")
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    assert fixture_database_url() == "sqlite:///data/bc02_test.db"
    monkeypatch.setenv("TEST_DATABASE_URL", "sqlite:///data/another_test.db")
    assert fixture_database_url() == "sqlite:///data/another_test.db"


@pytest.mark.parametrize("command", ["dry-run", "fixture"])
def test_invalid_fixture_target_is_rejected_before_migration(monkeypatch, command):
    monkeypatch.setenv("TEST_DATABASE_URL", "sqlite:///data/live.db")

    def unexpected(*args):
        pytest.fail("A rejected fixture command must not migrate or connect to a database")

    monkeypatch.setattr(cli, "migrate", unexpected)
    monkeypatch.setattr(cli, "engine_for", unexpected)
    with pytest.raises(ValueError, match="test"):
        cli.dry_run() if command == "dry-run" else cli.fixture_job()


def test_fixture_api_refuses_live_data_and_preserves_published_period(engine):
    seed(engine)
    live = process(engine)
    with pytest.raises(ValueError, match="containing live"):
        run_fixture(engine, load_config())
    with Session(engine) as session:
        assert not list(session.scalars(select(CrawlRun).where(CrawlRun.fixture.is_(True))))
        assert all(domain.published_run_id == live for domain in session.scalars(select(Domain)))


def test_live_processing_never_merges_with_fixture_stories(engine):
    run_fixture(engine, load_config())
    with Session(engine) as session:
        fixture_stories = set(session.scalars(select(Article.story_id)))
    seed(engine)
    process(engine)
    with Session(engine) as session:
        live_stories = set(
            session.scalars(
                select(Article.story_id)
                .join(RawDocument, RawDocument.id == Article.id)
                .where(RawDocument.run_id == "collect-1")
            )
        )
    assert live_stories and fixture_stories.isdisjoint(live_stories)


def test_fixture_launcher_uses_only_test_database(monkeypatch, tmp_path: Path):
    target = f"sqlite:///{tmp_path / 'fixture_test.db'}"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'live.db'}")
    monkeypatch.setenv("TEST_DATABASE_URL", target)
    cli.fixture_job()
    assert (tmp_path / "fixture_test.db").is_file()
    assert not (tmp_path / "live.db").exists()
