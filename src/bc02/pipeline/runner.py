"""Fixture batch: collect, extract, deduplicate, merge, enrich, rank and publish."""

import hashlib
import logging
import os
from pathlib import Path
from uuid import uuid4

import httpx
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.adapters.clients import (
    EmbeddingClient,
    LLMClient,
    embedding_client,
    enrich,
    llm_client,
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
from bc02.pipeline.processing import canonicalize, cosine, extract, rank
from bc02.policy.gate import Blocklist, PolicyClient, PolicyDenied

logger = logging.getLogger(__name__)


def publish_scope(
    session: Session,
    domain: Domain,
    run_id: str,
    streams: set[str],
    errors: int,
    attempts: int,
    config: Configuration,
    blocklist: Blocklist,
) -> bool:
    rows = list(
        session.scalars(
            select(StoryDomain).where(
                StoryDomain.domain_id == domain.id, StoryDomain.run_id == run_id
            )
        )
    )
    gate = config.pipeline.publish_gate
    if not rows or not attempts or errors / attempts >= gate.max_llm_error_rate:
        return False
    if len(streams) < gate.min_source_streams_per_scope:
        return False
    if sum(bool(row.links) for row in rows) / len(rows) < gate.min_story_link_coverage:
        return False
    try:
        for row in rows:
            for url in row.links:
                blocklist.check(url)
    except PolicyDenied:
        return False
    domain.published_run_id = run_id
    return True


def run_fixture(
    engine: Engine,
    config: Configuration,
    root: Path = Path("config"),
    llm: LLMClient | None = None,
    embedding: EmbeddingClient | None = None,
) -> str:
    # Constructing the blocklist first makes a missing file fatal before any DB writes.
    blocklist = Blocklist(root / "blocklist.txt")
    llm = llm or llm_client()
    embedding = embedding or embedding_client()
    run_id = str(uuid4())
    with Session(engine) as session, httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = PolicyClient(
            http,
            blocklist,
            config.pipeline.crawler,
            os.getenv("CONTACT_EMAIL", "developer@example.invalid"),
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
        metrics = {"discovered": 0, "fetched": 0, "duplicates": 0, "rejected": 0, "llm_errors": 0}
        seen: set[str] = set()
        source_metrics: dict[str, dict[str, int | str]] = {}
        for connector, plan, stream, publisher in connectors(client):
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
                    blocklist.check(url)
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
                    vector = embedding.embed(text)
                    if len(vector) != config.pipeline.embedding["dimensions"]:
                        raise ValueError("Embedding dimension mismatch")
                    story_id = raw_id
                    for prior in session.scalars(select(Article)):
                        prior_story = session.get(Story, prior.story_id)
                        assert prior_story is not None
                        created = prior_story.created_at
                        if created.tzinfo is None:
                            created = created.replace(tzinfo=utcnow().tzinfo)
                        if (utcnow() - created).days > config.pipeline.story_merge["window_days"]:
                            continue
                        if (
                            cosine(vector, prior.embedding)
                            >= config.pipeline.story_merge["cosine_threshold"]
                        ):
                            story_id = prior.story_id
                            break
                    if session.get(Story, story_id) is None:
                        session.add(Story(id=story_id))
                        session.flush()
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
        session.flush()
        articles = list(session.scalars(select(Article).where(Article.id.in_(seen))))
        grouped: dict[str, list[Article]] = {}
        for article in articles:
            grouped.setdefault(article.story_id, []).append(article)
        publication = {}
        for pack, domain in domains:
            streams: set[str] = set()
            errors = 0
            for story_id, members in grouped.items():
                raw = session.get(RawDocument, members[0].id)
                assert raw is not None
                try:
                    result = enrich(
                        llm, raw.text, pack, raw.canonical_url, config.rubrics[pack.domain_id].text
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
                        result=result.model_dump(),
                    )
                )
                if result.relevance == 0:
                    continue
                links = []
                publishers = set()
                for member in members:
                    member_raw = session.get(RawDocument, member.id)
                    assert member_raw is not None
                    source = session.get(SourceRow, member_raw.source_id)
                    assert source is not None
                    links.append(member_raw.canonical_url)
                    publishers.add(source.publisher)
                    streams.add(source.stream)
                score = rank(
                    result.relevance, None, len(publishers), "B", result.flags, pack, config
                )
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
                        published_date=config.pipeline.extraction["missing_value"],
                    )
                )
            session.flush()
            # Select a bounded diversified list. Snapshot rows preserve older published periods.
            rows = list(
                session.scalars(
                    select(StoryDomain)
                    .where(StoryDomain.domain_id == domain.id, StoryDomain.run_id == run_id)
                    .order_by(StoryDomain.score.desc())
                )
            )
            counts: dict[str, int] = {}
            selected: list[StoryDomain] = []
            vectors = {key: values[0].embedding for key, values in grouped.items()}
            while rows and len(selected) < max(config.pipeline.ranking["top_k"]):
                weight = config.pipeline.ranking["mmr_lambda"]
                row = max(
                    rows,
                    key=lambda item: (
                        weight * item.score
                        - (1 - weight)
                        * max(
                            (
                                cosine(vectors[item.story_id], vectors[other.story_id])
                                for other in selected
                            ),
                            default=0,
                        )
                    ),
                )
                rows.remove(row)
                if (
                    counts.get(row.dimension, 0)
                    >= config.pipeline.ranking["max_stories_per_dimension"]
                ):
                    continue
                row.selected = True
                selected.append(row)
                counts[row.dimension] = counts.get(row.dimension, 0) + 1
            publication[domain.id] = publish_scope(
                session, domain, run_id, streams, errors, len(grouped), config, blocklist
            )
        run.status = "published" if all(publication.values()) and publication else "held"
        run.metrics = {**metrics, "sources": source_metrics, "publication": publication}
        session.commit()
    return run_id
