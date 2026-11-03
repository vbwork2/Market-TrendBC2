import hashlib
import json
from datetime import timedelta
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from bc02.adapters.clients import FakeEmbeddingClient, FakeLLMClient
from bc02.config import load_config
from bc02.dashboard.repository import published_rows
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

TEXT = (
    "Một chuỗi dịch vụ ở cữ và chăm sóc sau sinh công bố gói lưu trú mới cho mẹ sau sinh.\n"
    "Bài viết mô tả mô hình chăm sóc tại nhà và nhu cầu phục hồi sau sinh của gia đình trẻ."
)
STREAMS = {
    "live_news": "newsletter_website",
    "live_web": "web_crawl",
    "live_search": "search_engine",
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


def test_verified_stories_publish_with_topics(engine) -> None:
    seed(engine)
    run_id = process(engine)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and run.status == "published" and not run.fixture
        assert run.metrics["articles"] == 3 and run.metrics["llm_errors"] == 0
        rows = list(session.scalars(select(StoryDomain).where(StoryDomain.run_id == run_id)))
        assert {row.domain_id for row in rows} == {"o_cu", "cham_soc_sau_sinh"}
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


def test_single_stream_scope_is_held(engine) -> None:
    seed(engine, streams={"live_news": "newsletter_website", "live_more": "newsletter_website"})
    run_id = process(engine)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and run.status == "held"
        assert run.metrics["publication"] == {"o_cu": False, "cham_soc_sau_sinh": False}


def test_rerun_processes_only_new_raw_documents(engine) -> None:
    seed(engine)
    process(engine)
    second = process(engine)
    with Session(engine) as session:
        run = session.get(CrawlRun, second)
        assert run is not None and run.metrics["pending"] == 0
        assert len(list(session.scalars(select(Article)))) == 3


def test_old_documents_are_skipped(engine) -> None:
    seed(engine, age_days=400)
    run_id = process(engine)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and run.metrics["too_old"] == 3
        assert run.metrics["llm_attempts"] == 0


def test_llm_budget_defers_extra_stories(engine) -> None:
    seed(engine)
    config = load_config()
    config.pipeline.llm.max_stories_per_scope = 1
    # The fake embedding is a hash, so the three articles stay separate stories.
    run_id = process(engine, config=config)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None
        assert run.metrics["llm_attempts"] == 2 and run.metrics["deferred"] == 4
