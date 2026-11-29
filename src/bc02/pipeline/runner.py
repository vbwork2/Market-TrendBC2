"""Fixture batch: collect, extract, deduplicate, merge, enrich, rank and publish."""

import hashlib
import logging
import os
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.adapters.clients import (
    EmbeddingClient,
    FakeEmbeddingClient,
    FakeLLMClient,
    LLMClient,
    enrich,
)
from bc02.config import Configuration
from bc02.db.models import (
    Article,
    CrawlRun,
    Domain,
    EnrichmentRun,
    RawDocument,
    SourceRow,
    Story,
    StoryDomain,
    utcnow,
)
from bc02.fixtures import connectors, handler
from bc02.pipeline.processing import (
    canonicalize,
    cosine,
    extract,
    independent_sources,
    rank,
    report_fields,
)
from bc02.pipeline.progress import CollectionProgress, ProgressCallback
from bc02.pipeline.report import stream_totals
from bc02.policy.gate import PolicyClient, PolicyDenied, check_url

logger = logging.getLogger(__name__)


def assign_story(session: Session, raw_id: str, vector: list[float], config: Configuration) -> str:
    """Join the most similar recent story above the merge threshold, or start a new one."""
    story_id = raw_id
    best = config.pipeline.story_merge["cosine_threshold"]
    raw = session.get(RawDocument, raw_id)
    assert raw is not None
    run = session.get(CrawlRun, raw.run_id)
    assert run is not None
    prior_articles = session.scalars(
        select(Article)
        .join(RawDocument, RawDocument.id == Article.id)
        .join(CrawlRun, CrawlRun.id == RawDocument.run_id)
        .where(CrawlRun.fixture == run.fixture)
    )
    for prior in prior_articles:
        prior_story = session.get(Story, prior.story_id)
        assert prior_story is not None
        created = prior_story.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=utcnow().tzinfo)
        if (utcnow() - created).days > config.pipeline.story_merge["window_days"]:
            continue
        # The first match depended on row order: a verbatim syndicated copy could join an older
        # same-topic story instead of its original (audit 24/11/2026).
        similarity = cosine(vector, prior.embedding)
        if similarity >= best:
            best = similarity
            story_id = prior.story_id
    if session.get(Story, story_id) is None:
        session.add(Story(id=story_id))
        session.flush()
    return story_id


def select_diverse(
    session: Session,
    domain_id: str,
    run_id: str,
    vectors: dict[str, list[float]],
    config: Configuration,
    as_of: datetime,
) -> None:
    # Select a bounded diversified list. Snapshot rows preserve older published periods.
    settings = config.pipeline.ranking
    missing = config.pipeline.extraction["missing_value"]
    oldest = as_of.date() - timedelta(days=settings["max_selected_age_days"])

    def eligible(row: StoryDomain) -> bool:
        # Low relevance or old stories must not fill the list just because slots are free.
        # Undated stories stay eligible: they rank with freshness 0 and carry a review flag.
        try:
            recent = date.fromisoformat(row.published_date) >= oldest
        except ValueError:
            recent = True
        return (
            row.relevance >= settings["min_selected_relevance"]
            and row.title.strip() not in ("", missing)
            and recent
        )

    rows = [
        row
        for row in session.scalars(
            select(StoryDomain)
            .where(StoryDomain.domain_id == domain_id, StoryDomain.run_id == run_id)
            .order_by(StoryDomain.score.desc())
        )
        if eligible(row)
    ]
    counts: dict[str, int] = {}
    selected: list[StoryDomain] = []
    weight = config.pipeline.ranking["mmr_lambda"]
    while rows and len(selected) < max(config.pipeline.ranking["top_k"]):
        row = max(
            rows,
            key=lambda item: (
                weight * item.score
                - (1 - weight)
                * max(
                    (cosine(vectors[item.story_id], vectors[other.story_id]) for other in selected),
                    default=0,
                )
            ),
        )
        rows.remove(row)
        if counts.get(row.dimension, 0) >= config.pipeline.ranking["max_stories_per_dimension"]:
            continue
        row.selected = True
        selected.append(row)
        counts[row.dimension] = counts.get(row.dimension, 0) + 1


def publish_scope(
    session: Session,
    domain: Domain,
    run_id: str,
    streams: set[str],
    errors: int,
    attempts: int,
    config: Configuration,
    checks: list[dict[str, Any]] | None = None,
) -> bool:
    """Publish only when every check passes; `checks` receives each result for operators."""
    rows = list(
        session.scalars(
            select(StoryDomain).where(
                StoryDomain.domain_id == domain.id, StoryDomain.run_id == run_id
            )
        )
    )
    gate = config.pipeline.publish_gate
    error_rate = errors / attempts if attempts else 1.0
    coverage = sum(bool(row.links) for row in rows) / len(rows) if rows else 0.0
    results = [
        ("stories", "Có tin đạt độ liên quan", len(rows), ">= 1", bool(rows)),
        (
            "llm_error_rate",
            "Tỷ lệ LLM lỗi",
            round(error_rate, 3),
            f"< {gate.max_llm_error_rate}",
            bool(attempts) and error_rate < gate.max_llm_error_rate,
        ),
        (
            "source_streams",
            "Số luồng nguồn",
            len(streams),
            f">= {gate.min_source_streams_per_scope}",
            len(streams) >= gate.min_source_streams_per_scope,
        ),
        (
            "link_coverage",
            "Tỷ lệ tin có link",
            round(coverage, 3),
            f">= {gate.min_story_link_coverage}",
            bool(rows) and coverage >= gate.min_story_link_coverage,
        ),
    ]
    if checks is not None:
        checks.extend(
            {"id": key, "label": label, "value": value, "threshold": limit, "passed": passed}
            for key, label, value, limit, passed in results
        )
    if not all(passed for *_, passed in results):
        return False
    # A backfilled past period passes the gate but must not replace a newer published one.
    current = session.get(CrawlRun, domain.published_run_id) if domain.published_run_id else None
    run = session.get(CrawlRun, run_id)
    if (
        current is None
        or current.fixture
        or run is None
        or aware(current.started_at) <= aware(run.started_at)
    ):
        domain.published_run_id = run_id
    return True


def aware(value: datetime) -> datetime:
    # SQLite returns naive datetimes; stored values are UTC.
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def run_fixture(
    engine: Engine,
    config: Configuration,
    root: Path = Path("config"),
    llm: LLMClient | None = None,
    embedding: EmbeddingClient | None = None,
    on_progress: ProgressCallback | None = None,
) -> str:
    # Explicit fixture jobs must remain offline even on hosts configured with real providers.
    llm = llm or FakeLLMClient()
    embedding = embedding or FakeEmbeddingClient()
    run_id = str(uuid4())
    with Session(engine) as session, httpx.Client(transport=httpx.MockTransport(handler)) as http:
        if session.scalar(select(CrawlRun.id).where(CrawlRun.fixture.is_(False)).limit(1)):
            raise ValueError("Fixture jobs cannot run in a database containing live runs")
        client = PolicyClient(
            http,
            config.pipeline.crawler,
            os.getenv("CONTACT_EMAIL", ""),
            sleep=lambda _: None,
        )
        snapshot = config.model_dump(mode="json")
        snapshot["runtime"] = {
            "llm_client": type(llm).__name__,
            "embedding_model": getattr(embedding, "model", type(embedding).__name__),
            "embedding_prompt_version": getattr(embedding, "prompt_version", "not-applicable"),
            "embedding_cost": getattr(embedding, "cost", 0.0),
        }
        run = CrawlRun(id=run_id, fixture=True, config=snapshot)
        session.add(run)
        session.flush()
        domains = []
        for pack in config.domains:
            if pack.status != "active":
                continue
            domain = session.get(Domain, pack.domain_id)
            if domain is None:
                domain = Domain(id=pack.domain_id, name=pack.name, pack=pack.model_dump())
                session.add(domain)
            domains.append((pack, domain))
        metrics = {
            "discovered": 0,
            "fetched": 0,
            "new": 0,
            "duplicates": 0,
            "rejected": 0,
            "llm_errors": 0,
        }
        seen: set[str] = set()
        source_metrics: dict[str, dict[str, int | str]] = {}
        fixture_connectors = connectors(client)
        for index, (connector, plan, stream, publisher) in enumerate(fixture_connectors):
            if on_progress:
                on_progress(
                    CollectionProgress(
                        "discovering", plan.source_id, index, len(fixture_connectors)
                    )
                )
            before = metrics.copy()
            error = ""
            if session.get(SourceRow, plan.source_id) is None:
                session.add(
                    SourceRow(
                        id=plan.source_id,
                        name=plan.source_id,
                        connector=type(connector).__name__,
                        publisher=publisher,
                        stream=stream,
                        tier="B",
                        enabled=False,
                    )
                )
                session.flush()
            try:
                for candidate in connector.discover(plan):
                    metrics["discovered"] += 1
                    document = connector.fetch(candidate)
                    metrics["fetched"] += 1
                    text = extract(document.content, document.content_type, "vi", config)
                    if len(text) < config.pipeline.prefilter["min_chars"]:
                        metrics["rejected"] += 1
                        continue
                    url = canonicalize(document.url)
                    check_url(url)
                    content_hash = hashlib.sha256(text.encode()).hexdigest()
                    raw_id = hashlib.sha256((url + content_hash).encode()).hexdigest()
                    raw = session.get(RawDocument, raw_id)
                    if raw:
                        raw.last_seen_at = utcnow()
                        metrics["duplicates"] += 1
                        seen.add(raw_id)
                        continue
                    session.add(
                        RawDocument(
                            id=raw_id,
                            source_id=plan.source_id,
                            run_id=run_id,
                            canonical_url=url,
                            content_hash=content_hash,
                            text=text,
                        )
                    )
                    metrics["new"] += 1
                    vector = embedding.embed(text)
                    if len(vector) != config.pipeline.embedding["dimensions"]:
                        raise ValueError("Embedding dimension mismatch")
                    story_id = assign_story(session, raw_id, vector, config)
                    session.add(
                        Article(
                            id=raw_id,
                            story_id=story_id,
                            title=candidate.title,
                            language="vi",
                            published_at=None,
                            embedding=vector,
                        )
                    )
                    session.flush()
                    seen.add(raw_id)
            except PolicyDenied as exc:
                metrics["rejected"] += 1
                error = str(exc)
                logger.warning("Source skipped: %s", exc)
            source_metrics[plan.source_id] = {
                "stream": stream,
                "error": error,
                **{key: metrics[key] - before[key] for key in before},
            }
            if on_progress:
                stats = source_metrics[plan.source_id]
                on_progress(
                    CollectionProgress(
                        "source_complete",
                        plan.source_id,
                        index + 1,
                        len(fixture_connectors),
                        int(stats["discovered"]),
                        int(stats["fetched"]),
                        int(stats["new"]) + int(stats["duplicates"]),
                        int(bool(error)),
                    )
                )
        if on_progress:
            on_progress(
                CollectionProgress(
                    "processing", "", len(fixture_connectors), len(fixture_connectors)
                )
            )
        session.flush()
        articles = list(session.scalars(select(Article).where(Article.id.in_(seen))))
        grouped: dict[str, list[Article]] = {}
        for article in articles:
            grouped.setdefault(article.story_id, []).append(article)
        publication = {}
        gate: dict[str, list[dict[str, Any]]] = {}
        for pack, domain in domains:
            streams: set[str] = set()
            errors = 0
            for story_id, members in grouped.items():
                raws = [session.get(RawDocument, member.id) for member in members]
                assert all(raws)
                raw, *others = [item for item in raws if item]
                related = [
                    (other.canonical_url, other.text)
                    for other in others[: config.pipeline.llm.max_documents_per_story - 1]
                ]
                try:
                    result = enrich(
                        llm,
                        raw.text,
                        pack,
                        raw.canonical_url,
                        config.rubrics[pack.domain_id].text,
                        related,
                    )
                except ValueError:
                    errors += 1
                    metrics["llm_errors"] += 1
                    continue
                session.add(
                    EnrichmentRun(
                        id=str(uuid4()),
                        story_id=story_id,
                        domain_id=domain.id,
                        run_id=run_id,
                        model=result.model,
                        prompt_version=result.prompt_version,
                        cost=result.cost,
                        valid=True,
                        result={
                            **result.model_dump(),
                            "article_ids": [
                                item.id
                                for item in [raw, *others][
                                    : config.pipeline.llm.max_documents_per_story
                                ]
                            ],
                        },
                    )
                )
                if result.relevance == 0:
                    continue
                links = []
                documents = []
                for member_raw in [raw, *others]:
                    source = session.get(SourceRow, member_raw.source_id)
                    assert source is not None
                    links.append(member_raw.canonical_url)
                    documents.append((member_raw.canonical_url, source.publisher, member_raw.text))
                    streams.add(source.stream)
                independent = independent_sources(documents, result.seeding_urls, config)
                score = rank(result.relevance, None, independent, "B", result.flags, pack, config)
                session.add(
                    StoryDomain(
                        story_id=story_id,
                        domain_id=domain.id,
                        run_id=run_id,
                        dimension=result.dimension,
                        relevance=result.relevance,
                        score=score,
                        title=result.title,
                        summary=result.summary,
                        country=result.country,
                        language="vi",
                        tier="B",
                        flags=result.flags,
                        links=links,
                        topics=result.topics,
                        published_date=config.pipeline.extraction["missing_value"],
                        collected_date=run.started_at.date().isoformat(),
                        independent_sources=independent,
                        **report_fields(result, ["Dữ liệu giả lập không có ngày đăng"]),
                    )
                )
            session.flush()
            vectors = {key: values[0].embedding for key, values in grouped.items()}
            select_diverse(session, domain.id, run_id, vectors, config, aware(run.started_at))
            gate[domain.id] = []
            publication[domain.id] = publish_scope(
                session,
                domain,
                run_id,
                streams,
                errors,
                len(grouped),
                config,
                gate[domain.id],
            )
        run.status = "published" if all(publication.values()) and publication else "held"
        run.metrics = {
            **metrics,
            "sources": source_metrics,
            "streams": stream_totals(source_metrics),
            "publication": publication,
            "published_at": utcnow().isoformat(),
            "gate": gate,
        }
        session.commit()
    if on_progress:
        on_progress(
            CollectionProgress("complete", "", len(fixture_connectors), len(fixture_connectors))
        )
    return run_id
