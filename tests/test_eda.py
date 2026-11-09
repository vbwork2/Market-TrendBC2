"""Diagnostics must preserve source data and keep rule outputs separate from human labels."""

import csv
import hashlib
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from bc02 import cli
from bc02.config import load_config
from bc02.db.models import Base, CrawlRun, CrawlUrl, RawDocument, SourceRow
from bc02.pipeline.eda import DISCLAIMER, context, ledger_coverage, readonly_engine, run_eda
from bc02.pipeline.filtering import screen_document

NOW = datetime(2026, 11, 6, 8, tzinfo=UTC)
BODY = "Dịch vụ chăm sóc sau sinh tại nhà ra mắt giá gói mới. " * 12


def seed(engine) -> None:
    config = load_config()
    assessment = screen_document("Chăm sóc sau sinh", BODY, NOW.isoformat(), config, now=NOW)
    with Session(engine) as session:
        session.add(
            SourceRow(
                id="source",
                name="Source",
                connector="rss",
                publisher="example.invalid",
                stream="newsletter_website",
                tier="B",
                config={},
            )
        )
        session.add_all(
            [
                CrawlRun(
                    id="legacy",
                    fixture=False,
                    started_at=datetime(2026, 11, 2, tzinfo=UTC),
                    status="collected",
                ),
                CrawlRun(
                    id="live",
                    fixture=False,
                    started_at=NOW,
                    status="running",
                    metrics={
                        "sources": {
                            "source": {"stream": "newsletter_website", "discovered": 3, "new": 2}
                        }
                    },
                ),
                CrawlRun(id="fixture", fixture=True, started_at=NOW, status="published"),
            ]
        )
        session.flush()
        for number, run_id in enumerate(["legacy", "live", "live", "fixture"]):
            details = (
                {}
                if run_id == "legacy"
                else {
                    "title": "=source title",
                    "published": NOW.isoformat(),
                    "language": "vi",
                    "region": "VN",
                    "relevance_filter": assessment.model_dump(),
                }
            )
            if number == 2:
                details["published"] = "not-a-date"
                details.pop("region")
            session.add(
                RawDocument(
                    id=f"doc-{number}",
                    source_id="source",
                    run_id=run_id,
                    canonical_url=f"https://example.invalid/{number}",
                    content_hash="identical",
                    text=BODY if number != 3 else "FIXTURE PRIVATE BODY",
                    details=details,
                )
            )
        session.add_all(
            [
                CrawlUrl(
                    canonical_url="https://example.invalid/1",
                    source_id="source",
                    stream="newsletter_website",
                    status="stored",
                    raw_id="doc-1",
                    run_id="live",
                ),
                CrawlUrl(
                    canonical_url="https://example.invalid/old",
                    source_id="source",
                    stream="newsletter_website",
                    status="too_old",
                    run_id="live",
                ),
            ]
        )
        session.commit()


def test_report_reconciles_and_never_mutates_database(engine, tmp_path: Path) -> None:
    seed(engine)
    database = Path(engine.url.database)
    before = hashlib.sha256(database.read_bytes()).hexdigest()
    output = run_eda(engine, load_config(), tmp_path / "eda", now=NOW)
    report = json.loads((output / "summary.json").read_text(encoding="utf-8"))
    assert report["live_documents"] == 3
    assert report["db_counts_all_modes"]["raw_documents"] == 4
    assert sum(row["documents"] for row in report["quality"]) == 3
    assert sum(row["links"] for row in report["frontier"]) == report["frontier_unique_links"] == 2
    assert report["cohorts"] == {"legacy": 1, "unassigned": 2}
    assert sum(row.get("invalid_date", 0) for row in report["quality"]) == 1
    assert report["runs_needing_review"][0]["status"] == "running"
    assert report["near_duplicates"]["pairs"]
    assert report["exact_duplicate_groups"][0]["document_ids"] == ["doc-0", "doc-1", "doc-2"]
    assert report["funnel"][0]["fetch_attempts"] is None
    assert report["saved_filter_statuses"] == {"unassessed": 1, "candidate": 2}
    assert DISCLAIMER in (output / "report.md").read_text(encoding="utf-8")
    for path in output.iterdir():
        content = path.read_text(encoding="utf-8-sig")
        assert BODY not in content and "FIXTURE PRIVATE BODY" not in content
    with (output / "review_samples.csv").open(encoding="utf-8-sig", newline="") as file:
        samples = list(csv.DictReader(file))
    assert any(row["title"] == "'=source title" for row in samples)
    assert all(not row["human_relevance"] and not row["annotator"] for row in samples)
    assert all(len(row["context"]) <= load_config().pipeline.eda.context_chars for row in samples)
    assert hashlib.sha256(database.read_bytes()).hexdigest() == before
    with Session(engine) as session:
        assert session.get(CrawlRun, "live").status == "running"
        assert len(list(session.scalars(select(RawDocument)))) == 4
    # The connection's read-only setting must not leak into later application jobs.
    with engine.begin() as connection:
        connection.execute(text("UPDATE crawl_runs SET status='running' WHERE id='live'"))


def test_empty_and_old_schema_do_not_trigger_migration(tmp_path: Path) -> None:
    database = tmp_path / "old.db"
    engine = create_engine(f"sqlite:///{database}")
    Base.metadata.create_all(
        engine,
        tables=[
            SourceRow.__table__,
            CrawlRun.__table__,
            RawDocument.__table__,
        ],
    )
    before = hashlib.sha256(database.read_bytes()).hexdigest()
    reader = readonly_engine(str(engine.url))
    try:
        output = run_eda(reader, load_config(), tmp_path / "out", now=NOW)
        report = json.loads((output / "summary.json").read_text(encoding="utf-8"))
        assert report["live_documents"] == 0
        assert report["frontier_available"] is False
        assert report["review_samples"] == []
        assert report["near_duplicates"]["sample_n"] == 0
        assert "crawl_urls" not in inspect(reader).get_table_names()
        with reader.begin() as connection, pytest.raises(OperationalError, match="readonly"):
            connection.execute(text("DELETE FROM crawl_runs"))
    finally:
        reader.dispose()
        engine.dispose()
    assert hashlib.sha256(database.read_bytes()).hexdigest() == before


def test_missing_database_is_not_created(tmp_path: Path) -> None:
    path = tmp_path / "missing.db"
    with pytest.raises(ValueError, match="existing database"):
        readonly_engine(f"sqlite:///{path}")
    assert not path.exists()


def test_bounded_sampling_is_reproducible_and_not_ground_truth(engine, tmp_path: Path) -> None:
    seed(engine)
    config = load_config()
    config.pipeline.eda.excluded_samples_per_scope = 2
    config.pipeline.eda.near_duplicate_documents = 2
    with Session(engine) as session:
        for number in range(8):
            session.add(
                RawDocument(
                    id=f"excluded-{number}",
                    source_id="source",
                    run_id="live",
                    canonical_url=f"https://example.invalid/excluded/{number}",
                    content_hash=f"hash-{number}",
                    text="Unrelated material. " * 30,
                    details={
                        "title": "Unrelated",
                        "language": "en",
                        "published": NOW.isoformat(),
                        "relevance_filter": {
                            "version": "saved-v0",
                            "status": "excluded",
                            "scopes": {
                                scope: {"status": "excluded", "reason": "outside_scope"}
                                for scope in ["o_cu", "cham_soc_sau_sinh"]
                            },
                        },
                    },
                )
            )
        session.commit()
    first = run_eda(engine, config, tmp_path / "first", now=NOW)
    second = run_eda(engine, config, tmp_path / "second", now=NOW)
    assert (first / "review_samples.csv").read_bytes() == (
        second / "review_samples.csv"
    ).read_bytes()
    report = json.loads((first / "summary.json").read_text(encoding="utf-8"))
    for scope in ["o_cu", "cham_soc_sau_sinh"]:
        selected = [
            row
            for row in report["review_samples"]
            if row["scope"] == scope and row["document_id"].startswith("excluded-")
        ]
        assert len(selected) == 2
        assert all(row["selection_probability"] == 2 / row["stratum_n"] for row in selected)
        assert all(
            row["rule_version"] == "saved-v0" and row["human_relevance"] == "" for row in selected
        )
    assert report["near_duplicates"]["sample_n"] == 2


def test_context_does_not_export_full_short_articles() -> None:
    assert context("short article", ["article"], 120) == ""
    assert context("long article " * 100, ["absent"], 120) == ""


def test_ledger_missing_mismatch_and_corruption_are_reported(tmp_path: Path) -> None:
    runs = {"run": {"metrics": {"sources": {"source": {"discovered": 1}}}}}
    assert ledger_coverage(runs, tmp_path)[0]["matches"] is None
    path = tmp_path / "run.links.jsonl"
    path.write_text(
        json.dumps(
            {
                "run_id": "run",
                "source_id": "source",
                "rule_version": "frontier-v1",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    assert ledger_coverage(runs, tmp_path)[0]["matches"] is True
    with path.open("a", encoding="utf-8") as file:
        file.write('{"run_id": "wrong-run"}\nnot valid json\n')
    result = ledger_coverage(runs, tmp_path)[0]
    assert result["matches"] is False and result["invalid_lines"] == 2


def test_cli_eda_uses_existing_database_without_migration(engine, tmp_path, monkeypatch, capsys):
    seed(engine)
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    monkeypatch.setattr("sys.argv", ["bc02", "eda"])
    monkeypatch.setattr(cli, "load_environment", lambda: None)
    config = load_config()
    config.pipeline.eda.output_dir = tmp_path / "reports"
    monkeypatch.setattr(cli, "load_config", lambda: config)
    monkeypatch.setattr(cli, "migrate", lambda _: pytest.fail("EDA must not migrate"))
    cli.main()
    result = json.loads(capsys.readouterr().out)
    assert Path(result["report_dir"]).joinpath("report.md").is_file()
    with sqlite3.connect(engine.url.database) as connection:
        assert connection.execute("SELECT status FROM crawl_runs WHERE id='live'").fetchone() == (
            "running",
        )
