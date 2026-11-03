"""Live batch: merge collected raw text into stories, enrich and verify, rank and publish."""

import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.adapters.clients import (
    EmbeddingClient,
    LLMClient,
    enrich,
    live_clients,
)
from bc02.config import Configuration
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
from bc02.pipeline.processing import independent_sources, rank, report_fields
from bc02.pipeline.runner import assign_story, publish_scope, select_diverse
from bc02.policy.gate import Blocklist

logger = logging.getLogger(__name__)

# Room left in the LLM input limit for instructions, topic list and delimiters.
PROMPT_OVERHEAD_CHARS = 3000
# Marker and URL in front of each related document.
RELATED_OVERHEAD_CHARS = 300


def parse_date(value: Any) -> datetime | None:
    if not value:
        return None
    parsed = datetime.fromisoformat(str(value))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=utcnow().tzinfo)


def run_processing(
    engine: Engine,
    config: Configuration,
    root: Path = Path("config"),
    llm: LLMClient | None = None,
    embedding: EmbeddingClient | None = None,
) -> str:
    # Constructing the blocklist first makes a missing file fatal before any DB writes.
    blocklist = Blocklist(root / "blocklist.txt")
    if llm is None or embedding is None:
        real_llm, real_embedding = live_clients()
        llm = llm or real_llm
        embedding = embedding or real_embedding
    settings = config.pipeline
    missing = settings.extraction["missing_value"]
    review_flag = settings.extraction["review_flag"]
    oldest = utcnow() - timedelta(days=settings.prefilter["max_age_days"])
    run_id = str(uuid4())
    with Session(engine) as session:
        snapshot = config.model_dump(mode="json")
        snapshot["runtime"] = {
            "llm_client": type(llm).__name__,
            "embedding_model": getattr(embedding, "model", type(embedding).__name__),
        }
        run = CrawlRun(id=run_id, fixture=False, status="processing", config=snapshot)
        session.add(run)
        session.flush()
        metrics: dict[str, Any] = {
            "pending": 0,
            "too_old": 0,
            "articles": 0,
            "llm_attempts": 0,
            "llm_errors": 0,
            "unverified": 0,
            "deferred": 0,
            "llm_cost": 0.0,
            # Raw documents entering processing per collection stream (BRD Sheet 2).
            "streams": {},
        }
        # Live raw documents that have not become articles yet, from any collection run.
        pending = list(
            session.scalars(
                select(RawDocument)
                .join(CrawlRun, CrawlRun.id == RawDocument.run_id)
                .outerjoin(Article, Article.id == RawDocument.id)
                .where(CrawlRun.fixture.is_(False), Article.id.is_(None))
            )
        )
        members: dict[str, list[RawDocument]] = {}
        vectors: dict[str, list[float]] = {}
        for raw in pending:
            metrics["pending"] += 1
            source = session.get(SourceRow, raw.source_id)
            funnel = metrics["streams"].setdefault(
                source.stream if source else missing, {"pending": 0, "too_old": 0, "articles": 0}
            )
            funnel["pending"] += 1
            published = parse_date(raw.details.get("published"))
            if published is not None and published < oldest:
                metrics["too_old"] += 1
                funnel["too_old"] += 1
                continue
            vector = embedding.embed(raw.text[: int(settings.embedding["max_chars"])])
            if len(vector) != settings.embedding["dimensions"]:
                raise ValueError("Embedding dimension mismatch")
            story_id = assign_story(session, raw.id, vector, config)
            session.add(
                Article(
                    id=raw.id,
                    story_id=story_id,
                    title=str(raw.details.get("title", missing)),
                    language=str(raw.details.get("language", missing)),
                    published_at=published,
                    embedding=vector,
                )
            )
            session.flush()
            members.setdefault(story_id, []).append(raw)
            vectors.setdefault(story_id, vector)
            metrics["articles"] += 1
            funnel["articles"] += 1
        publication: dict[str, bool] = {}
        gate: dict[str, list[dict[str, Any]]] = {}
        for pack in config.domains:
            if pack.status != "active":
                continue
            domain = session.get(Domain, pack.domain_id)
            if domain is None:
                domain = Domain(id=pack.domain_id, name=pack.name, pack=pack.model_dump())
                session.add(domain)
                session.flush()
            # Keyword hints from collection decide which stories are worth an LLM call.
            candidates = [
                story_id
                for story_id, docs in members.items()
                if any(pack.domain_id in doc.details.get("candidate_scopes", []) for doc in docs)
            ]
            # Prefer stories covered by more publishers, then the most recent ones.
            candidates.sort(
                key=lambda story_id: (
                    len({doc.source_id for doc in members[story_id]}),
                    max(
                        (str(doc.details.get("published") or "") for doc in members[story_id]),
                    ),
                ),
                reverse=True,
            )
            metrics["deferred"] += max(0, len(candidates) - settings.llm.max_stories_per_scope)
            candidates = candidates[: settings.llm.max_stories_per_scope]
            rubric = config.rubrics[pack.domain_id].text
            budget = settings.llm.max_input_chars - len(rubric) - PROMPT_OVERHEAD_CHARS
            streams: set[str] = set()
            errors = 0
            for story_id in candidates:
                docs = members[story_id]
                lead = max(docs, key=lambda doc: len(doc.text))
                related = [doc for doc in docs if doc is not lead][
                    : settings.llm.max_documents_per_story - 1
                ]
                # Split the input budget so the LLM can compare reports for contradictions.
                share = (budget - RELATED_OVERHEAD_CHARS * len(related)) // (1 + len(related))
                metrics["llm_attempts"] += 1
                try:
                    result = enrich(
                        llm,
                        lead.text[:share],
                        pack,
                        lead.canonical_url,
                        rubric,
                        [(doc.canonical_url, doc.text[:share]) for doc in related],
                    )
                    if not result.verified:
                        metrics["unverified"] += 1
                        raise ValueError("LLM output was not verified against the source")
                except ValueError as exc:
                    errors += 1
                    metrics["llm_errors"] += 1
                    logger.warning("Story %s held for %s: %s", story_id, pack.domain_id, exc)
                    session.add(
                        EnrichmentRun(
                            id=str(uuid4()),
                            story_id=story_id,
                            domain_id=domain.id,
                            run_id=run_id,
                            model=str(getattr(llm, "model", type(llm).__name__)),
                            prompt_version=settings.llm.prompt_version,
                            cost=0.0,
                            valid=False,
                            result={"error": str(exc)},
                        )
                    )
                    continue
                metrics["llm_cost"] += result.cost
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
                sources = [session.get(SourceRow, doc.source_id) for doc in docs]
                streams.update(source.stream for source in sources if source)
                tier = min((source.tier for source in sources if source), default="C")
                dates = [date for doc in docs if (date := parse_date(doc.details.get("published")))]
                published = max(dates, default=None)
                flags = list(result.flags)
                reasons = []
                if published is None:
                    reasons.append("Bài gốc không có ngày đăng")
                    if review_flag not in flags:
                        flags.append(review_flag)
                by_source = {source.id: source for source in sources if source}
                oldest_first = sorted(
                    docs, key=lambda doc: str(doc.details.get("published") or "9999")
                )
                independent = independent_sources(
                    [
                        (doc.canonical_url, by_source[doc.source_id].publisher, doc.text)
                        for doc in oldest_first
                        if doc.source_id in by_source
                    ],
                    result.seeding_urls,
                    config,
                )
                collected = [
                    crawl.started_at
                    for doc in docs
                    if (crawl := session.get(CrawlRun, doc.run_id)) is not None
                ]
                session.add(
                    StoryDomain(
                        story_id=story_id,
                        domain_id=domain.id,
                        run_id=run_id,
                        dimension=result.dimension,
                        relevance=result.relevance,
                        score=rank(
                            result.relevance, published, independent, tier, flags, pack, config
                        ),
                        title=result.title,
                        summary=result.summary,
                        country=result.country,
                        language=str(lead.details.get("language", missing)),
                        tier=tier,
                        flags=flags,
                        links=list(dict.fromkeys(doc.canonical_url for doc in docs)),
                        topics=result.topics,
                        published_date=published.date().isoformat() if published else missing,
                        collected_date=min(collected).date().isoformat() if collected else missing,
                        independent_sources=independent,
                        **report_fields(result, reasons),
                    )
                )
            session.flush()
            select_diverse(session, domain.id, run_id, vectors, config)
            gate[domain.id] = []
            publication[domain.id] = publish_scope(
                session,
                domain,
                run_id,
                streams,
                errors,
                len(candidates),
                config,
                blocklist,
                gate[domain.id],
            )
            if not publication[domain.id]:
                logger.warning("Scope %s held; dashboard keeps the previous period", domain.id)
        run.status = "published" if publication and all(publication.values()) else "held"
        run.metrics = {**metrics, "publication": publication, "gate": gate}
        session.commit()
    return run_id
