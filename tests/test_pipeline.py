import shutil
from pathlib import Path

import pytest
import yaml
from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session

from bc02.config import load_config
from bc02.dashboard.repository import published_rows, save_feedback
from bc02.db.models import (
    Article,
    CrawlRun,
    Domain,
    Feedback,
    RawDocument,
    Story,
    StoryDomain,
)
from bc02.pipeline.runner import publish_scope, run_fixture


def counts(engine):
    with Session(engine) as session:
        return [
            session.scalar(select(func.count()).select_from(table))
            for table in [RawDocument, Article, Story]
        ]


def test_migration_has_business_and_frontier_tables(engine) -> None:
    tables = set(inspect(engine).get_table_names()) - {"alembic_version"}
    assert tables == {
        "sources",
        "crawl_runs",
        "raw_documents",
        "domains",
        "articles",
        "stories",
        "story_domains",
        "enrichment_runs",
        "feedback",
        "report_deliveries",
        "crawl_urls",
        "job_locks",
        "translations",
        "rag_story_docs",
        "rag_chunks",
        "chat_sessions",
        "chat_messages",
        "chat_memories",
        "user_profiles",
        "user_events",
        "user_visits",
        "watched_questions",
        "topic_summaries",
        "summary_reads",
        "market_summaries",
        "approved_entities",
        "dashboard_accounts",
    }


def test_rerun_idempotency_and_shared_story(engine) -> None:
    config = load_config()
    run_fixture(engine, config)
    before = counts(engine)
    run = run_fixture(engine, config)
    # Five fixture articles: four identical texts merge; the community post is its own story.
    assert before == counts(engine) == [5, 5, 2]
    with Session(engine) as session:
        rows = list(session.scalars(select(StoryDomain).where(StoryDomain.run_id == run)))
        scopes = {pack.domain_id for pack in load_config().domains}
        assert len(rows) == 2 * len(scopes)
        by_story: dict[str, list[StoryDomain]] = {}
        for row in rows:
            by_story.setdefault(row.story_id, []).append(row)
        for shared in by_story.values():
            assert {row.domain_id for row in shared} == scopes
            # Relevance differs by scope, so one story has more than one score.
            assert len({row.score for row in shared}) > 1
        assert all(domain.published_run_id == run for domain in session.scalars(select(Domain)))


def test_explicit_fixture_is_offline_with_live_environment(engine, monkeypatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("EMBEDDING_PROVIDER", "bge_m3")
    run_id = run_fixture(engine, load_config())
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and run.fixture and run.status == "published"
        assert run.config["runtime"]["llm_client"] == "FakeLLMClient"


def test_gate_failure_preserves_previous_period(engine) -> None:
    config = load_config()
    old = run_fixture(engine, config)
    new = run_fixture(engine, config)
    with Session(engine) as session:
        domain = session.get(Domain, "o_cu")
        domain.published_run_id = old
        assert not publish_scope(
            session,
            domain,
            new,
            {"search_engine", "web_crawl"},
            0,
            1,
            config,
        )
        session.commit()
    rows = published_rows(engine, demo=True)
    assert next(row["run_id"] for row in rows if row["domain_id"] == "o_cu") == old
    assert next(row["run_id"] for row in rows if row["domain_id"] != "o_cu") == new


@pytest.mark.parametrize("reason", ["links", "llm"])
def test_publish_gate_rejects_bad_snapshots(engine, tmp_path: Path, reason: str) -> None:
    config = load_config()
    old = run_fixture(engine, config)
    new = run_fixture(engine, config)
    with Session(engine) as session:
        domain = session.get(Domain, "o_cu")
        domain.published_run_id = old
        if reason == "links":
            row = session.scalar(
                select(StoryDomain).where(
                    StoryDomain.domain_id == "o_cu", StoryDomain.run_id == new
                )
            )
            row.links = []
            session.flush()
        checks = []
        assert not publish_scope(
            session,
            domain,
            new,
            {"newsletter_website", "web_crawl", "search_engine"},
            1 if reason == "llm" else 0,
            10,
            config,
            checks,
        )
        assert [check["id"] for check in checks if not check["passed"]] == [
            "link_coverage" if reason == "links" else "llm_error_rate"
        ]
        assert domain.published_run_id == old


def test_sample_domain_requires_no_core_changes(engine, tmp_path: Path) -> None:
    root = tmp_path / "config"
    shutil.copytree("config", root)
    value = yaml.safe_load((root / "domains/o_cu.yaml").read_text(encoding="utf-8"))
    value["domain_id"] = "test_only_pack"
    (root / "domains/test_only.yaml").write_text(yaml.safe_dump(value), encoding="utf-8")
    run_fixture(engine, load_config(root), root)
    with Session(engine) as session:
        assert session.get(Domain, "test_only_pack").published_run_id is not None


def test_dashboard_projection_and_feedback(engine) -> None:
    run_fixture(engine, load_config())
    rows = published_rows(engine, demo=True)
    assert len(rows) == 2 * len(load_config().domains)
    assert not {"text", "content", "embedding"} & rows[0].keys()
    assert published_rows(engine, demo=False) == []
    save_feedback(engine, rows[0], "useful", "developer")
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Feedback)) == 1


def test_invalid_llm_holds_scope(engine) -> None:
    class InvalidLLM:
        def complete(self, *args):
            return '{"summary": "invalid"}'

    old = run_fixture(engine, load_config())
    run = run_fixture(engine, load_config(), llm=InvalidLLM())
    with Session(engine) as session:
        assert session.get(CrawlRun, run).status == "held"
        assert all(domain.published_run_id == old for domain in session.scalars(select(Domain)))


def test_only_published_history_is_visible(engine) -> None:
    config = load_config()
    first = run_fixture(engine, config)
    second = run_fixture(engine, config)
    history = published_rows(engine, demo=True, include_history=True)
    assert {row["run_id"] for row in history} == {first, second}
    assert len(published_rows(engine, demo=True)) == 2 * len(load_config().domains)
    save_feedback(
        engine, next(row for row in history if row["run_id"] == first), "selected", "developer"
    )
