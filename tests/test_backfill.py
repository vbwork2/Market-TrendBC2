"""Stream-window gate, rebuilt past periods and the backfill crawl window."""

from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_process import SCOPES, STREAMS, VerifiedLLM, seed

from bc02.adapters.clients import FakeEmbeddingClient
from bc02.config import load_config
from bc02.db.models import CrawlRun, CrawlUrl, Domain, RawDocument, utcnow
from bc02.pipeline.collect import load_frontier, run_collection
from bc02.pipeline.process import run_processing, window_streams
from bc02.pipeline.runner import aware


def process(engine, config=None, as_of=None) -> str:
    return run_processing(
        engine,
        config or load_config(),
        llm=VerifiedLLM(),
        embedding=FakeEmbeddingClient(),
        as_of=as_of,
    )


def gate_value(engine, run_id: str, check: str) -> list:
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None
        return [
            next(item["value"] for item in checks if item["id"] == check)
            for checks in run.metrics["gate"].values()
        ]


def age(engine, source_id: str, days: int) -> None:
    with Session(engine) as session:
        for raw in session.scalars(select(RawDocument).where(RawDocument.source_id == source_id)):
            raw.details = {
                **raw.details,
                "published": (utcnow() - timedelta(days=days)).isoformat(),
            }
        session.commit()


def test_gate_counts_a_stream_verified_earlier_in_the_window(engine) -> None:
    seed(engine, {"live_community": "social_community"})
    age(engine, "live_community", 30)
    wide = load_config()
    wide.pipeline.prefilter["max_age_days"] = 60
    # The first run verifies only the 30-day-old community story, so it is held (1 stream).
    first = process(engine, wide)
    assert gate_value(engine, first, "source_streams") == [1] * SCOPES
    with Session(engine) as session:
        session.add(CrawlRun(id="collect-2", fixture=False, status="collected"))
        session.commit()
    seed_extra(
        engine,
        {"live_news": "newsletter_website", "live_web": "web_crawl"},
    )
    narrow = load_config()
    narrow.pipeline.prefilter["max_age_days"] = 20
    # The community story is outside this run's filter but inside the 42-day gate window.
    run_id = process(engine, narrow)
    assert gate_value(engine, run_id, "source_streams") == [3] * SCOPES
    with Session(engine) as session:
        assert session.get(CrawlRun, run_id).status == "published"


def test_gate_still_holds_when_the_stream_is_older_than_the_window(engine) -> None:
    seed(engine, {key: value for key, value in STREAMS.items() if value != "search_engine"})
    age(engine, "live_community", 50)
    wide = load_config()
    wide.pipeline.prefilter["max_age_days"] = 60
    process(engine, wide)
    run_id = process(engine)
    assert gate_value(engine, run_id, "source_streams") == [2] * SCOPES
    with Session(engine) as session:
        assert session.get(CrawlRun, run_id).status == "held"


def test_window_streams_ignore_fixture_and_later_runs(engine) -> None:
    seed(engine)
    run_id = process(engine)
    with Session(engine) as session:
        started = aware(session.get(CrawlRun, run_id).started_at)
        assert window_streams(session, "o_cu", started, load_config()) == set(STREAMS.values())
        # A period before the run cannot see stories that run verified.
        assert window_streams(session, "o_cu", started - timedelta(days=1), load_config()) == set()
        # Stories published long before the period fall outside the window.
        later = started + timedelta(days=60)
        assert window_streams(session, "o_cu", later, load_config()) == set()


def test_backfilled_period_uses_its_own_time_and_never_moves_the_pointer_back(engine) -> None:
    seed(engine, age_days=20)
    seed_recent = {"recent_news": "newsletter_website"}
    with Session(engine) as session:
        session.add(CrawlRun(id="collect-2", fixture=False, status="collected"))
        session.commit()
    seed_extra(engine, seed_recent)
    as_of = utcnow() - timedelta(days=10)
    past = process(engine, as_of=as_of)
    with Session(engine) as session:
        run = session.get(CrawlRun, past)
        assert run.status == "published" and run.metrics["backfill"] is True
        assert aware(run.started_at) == as_of
        # The document published 2 days ago belongs to a later period.
        assert run.metrics["after_period"] == 1
        assert all(domain.published_run_id == past for domain in session.scalars(select(Domain)))
    live = process(engine)
    older = process(engine, as_of=utcnow() - timedelta(days=12))
    with Session(engine) as session:
        assert session.get(CrawlRun, older).status == "published"
        assert all(domain.published_run_id == live for domain in session.scalars(select(Domain)))


def seed_extra(engine, streams: dict[str, str]) -> None:
    import hashlib

    from test_process import TEXT

    from bc02.db.models import SourceRow

    with Session(engine) as session:
        for source_id, stream in streams.items():
            session.add(
                SourceRow(
                    id=source_id,
                    name=source_id,
                    connector="rss",
                    publisher=f"{source_id}.example.invalid",
                    stream=stream,
                    tier="B",
                    enabled=True,
                )
            )
            session.flush()
            text = f"{TEXT}\nBài mới {source_id}."
            url = f"https://{source_id}.example.invalid/a"
            content_hash = hashlib.sha256(text.encode()).hexdigest()
            session.add(
                RawDocument(
                    id=hashlib.sha256((url + content_hash).encode()).hexdigest(),
                    source_id=source_id,
                    run_id="collect-2",
                    canonical_url=url,
                    content_hash=content_hash,
                    text=text,
                    details={
                        "title": "Tin mới",
                        "published": (utcnow() - timedelta(days=2)).isoformat(),
                        "language": "vi",
                    },
                )
            )
        session.commit()


def test_wrong_model_stops_the_run_instead_of_holding_every_story(engine) -> None:
    from bc02.adapters.openai import ProviderConfigError

    class MissingModel(VerifiedLLM):
        calls = 0

        def complete(self, *args):
            MissingModel.calls += 1
            raise ProviderConfigError("OpenAI extraction failed (HTTP 404). Check OPENAI_MODEL")

    seed(engine)
    with pytest.raises(ProviderConfigError):
        run_processing(engine, load_config(), llm=MissingModel(), embedding=FakeEmbeddingClient())
    assert MissingModel.calls == 1
    with Session(engine) as session:
        run = session.scalars(select(CrawlRun).where(CrawlRun.status != "collected")).one()
        assert run.status == "processing_failed"
        assert all(domain.published_run_id is None for domain in session.scalars(select(Domain)))


def test_backfill_reopens_only_too_old_links_inside_its_window(engine) -> None:
    now = utcnow()
    with Session(engine) as session:
        for name, days in (("inside", 60), ("outside", 100)):
            session.add(
                CrawlUrl(
                    canonical_url=f"https://news.example.invalid/{name}",
                    source_id="rss",
                    stream="newsletter_website",
                    status="too_old",
                    published=now - timedelta(days=days),
                    run_id="r",
                )
            )
        session.commit()
        regular = load_frontier(session, 3)
        assert regular.retry == {} and len(regular.final) == 2
        backfill = load_frontier(session, 3, now - timedelta(days=84))
    assert [c.url for c in backfill.retry["rss"]] == ["https://news.example.invalid/inside"]
    assert backfill.final == {"https://news.example.invalid/outside"}


def test_backfill_days_must_widen_the_window(engine) -> None:
    with pytest.raises(ValueError, match="backfill_days"):
        run_collection(engine, load_config(), None, backfill_days=42)  # type: ignore[arg-type]
