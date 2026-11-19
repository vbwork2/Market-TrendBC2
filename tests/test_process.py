import hashlib
import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from bc02.adapters.clients import FakeEmbeddingClient, FakeLLMClient
from bc02.config import load_config
from bc02.dashboard.repository import period_status, published_rows
from bc02.db.models import (
    Article,
    CrawlRun,
    Domain,
    EnrichmentRun,
    RawDocument,
    SourceRow,
    StoryDomain,
    utcnow,
)
from bc02.pipeline.process import run_processing
from bc02.pipeline.trends import week_start

TEXT = (
    "Một chuỗi dịch vụ ở cữ và chăm sóc sau sinh công bố gói lưu trú mới cho mẹ sau sinh.\n"
    "Bài viết mô tả mô hình chăm sóc tại nhà và nhu cầu phục hồi sau sinh của gia đình trẻ.\n"
    "Gói dịch vụ mới bao gồm lưu trú, hỗ trợ tại nhà và theo dõi trải nghiệm khách hàng.\n"
    # 11/11/2026: one line per new scope so the four-scope fixture publishes every scope.
    "Chuỗi cũng công bố gói dịch vụ thai sản và gói hỗ trợ sinh sản mới cho khách hàng."
)
SCOPES = len(load_config().domains)  # Scope count in config; four since 11/11/2026
STREAMS = {
    "live_news": "newsletter_website",
    "live_web": "web_crawl",
    "live_search": "search_engine",
    "live_community": "social_community",
}


class VerifiedLLM(FakeLLMClient):
    """Stands in for a provider that passed its second verification call."""

    def complete(self, prompt, domain, source_url):
        result = json.loads(super().complete(prompt, domain, source_url))
        return json.dumps({**result, "verified": True}, ensure_ascii=False)


def seed(engine, streams: dict[str, str] = STREAMS, age_days: int = 1) -> str:
    published = (utcnow() - timedelta(days=age_days)).isoformat()
    run_id = "collect-1"
    with Session(engine) as session:
        session.add(CrawlRun(id=run_id, fixture=False, status="collected"))
        for index, (source_id, stream) in enumerate(streams.items()):
            session.add(
                SourceRow(
                    id=source_id,
                    name=source_id,
                    connector="rss",
                    publisher=f"p{index}.example.invalid",
                    stream=stream,
                    tier="B",
                    enabled=True,
                )
            )
            session.flush()
            text = f"{TEXT}\nNguồn {source_id}."
            url = f"https://p{index}.example.invalid/a"
            content_hash = hashlib.sha256(text.encode()).hexdigest()
            session.add(
                RawDocument(
                    id=hashlib.sha256((url + content_hash).encode()).hexdigest(),
                    source_id=source_id,
                    run_id=run_id,
                    canonical_url=url,
                    content_hash=content_hash,
                    text=text,
                    details={
                        "title": "Tin thật",
                        "published": published,
                        "language": "vi",
                        "candidate_scopes": ["o_cu", "cham_soc_sau_sinh"],
                    },
                )
            )
        session.commit()
    return run_id


def process(engine, llm=None, config=None) -> str:
    return run_processing(
        engine, config or load_config(), Path("config"), llm or VerifiedLLM(), FakeEmbeddingClient()
    )


def test_llm_budget_gives_another_source_stream_a_turn(engine) -> None:
    seed(
        engine,
        {
            "news_first": "newsletter_website",
            "news_second": "newsletter_website",
            "community": "social_community",
        },
    )
    with Session(engine) as session:
        for raw in session.scalars(select(RawDocument)):
            if raw.source_id == "community":
                raw.details = {
                    **raw.details,
                    "published": (utcnow() - timedelta(days=2)).isoformat(),
                }
        session.commit()
    config = load_config()
    config.pipeline.llm.max_stories_per_scope = 2
    run_id = process(engine, config=config)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run.status == "held"
        for checks in run.metrics["gate"].values():
            assert next(check["value"] for check in checks if check["id"] == "source_streams") == 2


@pytest.mark.parametrize("missing_stream", STREAMS.values())
def test_any_three_streams_can_publish(engine, missing_stream: str) -> None:
    seed(engine, {key: value for key, value in STREAMS.items() if value != missing_stream})
    run_id = process(engine)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and run.status == "published"
        assert all(run.metrics["publication"].values())
        for checks in run.metrics["gate"].values():
            streams = next(check for check in checks if check["id"] == "source_streams")
            assert (streams["value"], streams["threshold"], streams["passed"]) == (3, ">= 3", True)


def test_verified_stories_publish_with_topics(engine) -> None:
    seed(engine)
    run_id = process(engine)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and run.status == "published" and not run.fixture
        assert run.metrics["articles"] == len(STREAMS) and run.metrics["llm_errors"] == 0
        rows = list(session.scalars(select(StoryDomain).where(StoryDomain.run_id == run_id)))
        assert {row.domain_id for row in rows} == {pack.domain_id for pack in load_config().domains}
        for row in rows:
            pack = next(p for p in load_config().domains if p.domain_id == row.domain_id)
            assert row.topics and set(row.topics) <= pack.topics.keys()
            assert row.published_date != "[Chưa có thông tin]"
        assert all(e.valid for e in session.scalars(select(EnrichmentRun)))
    live = published_rows(engine, demo=False)
    assert live and all("topics" in row for row in live)
    assert published_rows(engine, demo=True) == []


def test_unverified_output_never_publishes(engine) -> None:
    seed(engine)
    run_id = process(engine, llm=FakeLLMClient())
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and run.status == "held"
        assert run.metrics["unverified"] == run.metrics["llm_attempts"] > 0
        assert all(domain.published_run_id is None for domain in session.scalars(select(Domain)))
        assert not any(e.valid for e in session.scalars(select(EnrichmentRun)))
    assert published_rows(engine, demo=False) == []


@pytest.mark.parametrize("provider", ["llm", "embedding"])
def test_live_processing_does_not_fall_back_to_fake_clients(engine, monkeypatch, provider):
    seed(engine)
    monkeypatch.setenv("LLM_PROVIDER", "openai" if provider == "embedding" else "fake")
    monkeypatch.setenv("EMBEDDING_PROVIDER", "fake")
    with pytest.raises(ValueError, match="giả"):
        run_processing(engine, load_config())
    with Session(engine) as session:
        assert list(session.scalars(select(CrawlRun.id))) == ["collect-1"]
        assert not list(session.scalars(select(Article)))


def test_single_stream_scope_is_held(engine) -> None:
    seed(engine, streams={"live_news": "newsletter_website", "live_more": "newsletter_website"})
    run_id = process(engine)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and run.status == "held"
        assert run.metrics["publication"] == {p.domain_id: False for p in load_config().domains}


def test_rerun_processes_only_new_raw_documents(engine) -> None:
    seed(engine)
    process(engine)
    second = process(engine)
    with Session(engine) as session:
        run = session.get(CrawlRun, second)
        assert run is not None and run.metrics["pending"] == 0
        assert len(list(session.scalars(select(Article)))) == len(STREAMS)


def test_old_documents_are_skipped(engine) -> None:
    seed(engine, age_days=400)
    run_id = process(engine)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and run.metrics["too_old"] == len(STREAMS)
        assert run.metrics["llm_attempts"] == 0


def test_story_snapshot_has_sheet_one_fields(engine) -> None:
    seed(engine)
    with Session(engine) as session:
        # A verbatim copy on a fourth site merges into the first story as a repost.
        original = session.scalars(select(RawDocument)).first()
        assert original is not None
        session.add(
            SourceRow(
                id="live_copy",
                name="live_copy",
                connector="rss",
                publisher="copy.example.invalid",
                stream="newsletter_website",
                tier="B",
                enabled=True,
            )
        )
        session.flush()
        session.add(
            RawDocument(
                id="copy",
                source_id="live_copy",
                run_id="collect-1",
                canonical_url="https://copy.example.invalid/a",
                content_hash=original.content_hash,
                text=original.text,
                details={**original.details, "published": None},
            )
        )
        session.commit()
        lead_url = original.canonical_url

    class DetailedLLM(VerifiedLLM):
        def complete(self, prompt, domain, source_url):
            result = json.loads(super().complete(prompt, domain, source_url))
            # Whichever copy leads, the other one reaches the LLM as a related report.
            pair = {lead_url, "https://copy.example.invalid/a"}
            if source_url in pair:
                assert all(url in prompt for url in pair)
            spec = {
                "product": "Gói lưu trú",
                "attribute": "Mô hình",
                "value": "chăm sóc tại nhà",
                "evidence": "mô hình chăm sóc tại nhà",
            }
            return json.dumps({**result, "product_specs": [spec]}, ensure_ascii=False)

    run_id = process(engine, llm=DetailedLLM())
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and run.status == "published"
        assert run.metrics["streams"]["newsletter_website"] == {
            "pending": 2,
            "too_old": 0,
            "articles": 2,
        }
        rows = list(session.scalars(select(StoryDomain).where(StoryDomain.run_id == run_id)))
        merged = [row for row in rows if len(row.links) == 2]
        assert merged and all(row.independent_sources == 1 for row in merged)
        for row in rows:
            assert row.collected_date == utcnow().date().isoformat()
            assert row.product_specs[0]["value"] == "chăm sóc tại nhà"
            assert row.flag_reasons and "Cần kiểm tra" in row.flags
    shown = published_rows(engine, demo=False)
    assert all(
        {"independent_sources", "flag_reasons", "collected_date"} <= row.keys() for row in shown
    )


def test_quiet_week_keeps_previous_period_with_notice(engine) -> None:
    seed(engine)
    first = process(engine)
    second = process(engine)
    started_at = datetime(2026, 10, 4, 18, tzinfo=UTC)
    with Session(engine) as session:
        session.get(CrawlRun, first).started_at = started_at
        session.get(CrawlRun, second).started_at = started_at + timedelta(minutes=1)
        session.commit()
    local_day = date(2026, 10, 5)
    status = period_status(engine, demo=False, today=local_day)
    assert {item["domain_id"] for item in status} == {
        pack.domain_id for pack in load_config().domains
    }
    week = week_start(local_day)
    for item in status:
        assert item["no_news"] and not item["published"]
        assert item["latest_week"] == week
        assert item["shown_week"] == week
        assert (item["covered_weeks"], item["total_weeks"]) == (1, 1)


def test_failed_llm_week_is_not_a_quiet_week(engine) -> None:
    seed(engine)
    run_id = process(engine, llm=FakeLLMClient())
    with Session(engine) as session:
        run_date = session.get(CrawlRun, run_id).started_at.date()
    for item in period_status(engine, demo=False, today=run_date):
        assert not item["no_news"] and not item["published"]
        assert item["shown_week"] is None
        assert (item["covered_weeks"], item["total_weeks"]) == (0, 1)


def test_llm_budget_defers_extra_stories(engine) -> None:
    seed(engine)
    config = load_config()
    config.pipeline.llm.max_stories_per_scope = 1
    # The fake embedding is a hash, so the four articles stay separate stories.
    run_id = process(engine, config=config)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None
        # One story per scope is processed; the other three wait.
        assert run.metrics["llm_attempts"] == SCOPES and run.metrics["deferred"] == 3 * SCOPES


class ForeignCountryLLM(VerifiedLLM):
    def complete(self, prompt, domain, source_url):
        result = json.loads(super().complete(prompt, domain, source_url))
        return json.dumps({**result, "country": "대한민국"}, ensure_ascii=False)


def test_country_aliases_give_one_name_per_market(engine) -> None:
    # Real run b0dd9c93: 17 spellings such as Hàn Quốc, 대한민국 and 한국 split Sheet 2 counts.
    seed(engine)
    run_id = process(engine, ForeignCountryLLM())
    with Session(engine) as session:
        countries = set(
            session.scalars(select(StoryDomain.country).where(StoryDomain.run_id == run_id))
        )
    assert countries == {"Hàn Quốc"}
