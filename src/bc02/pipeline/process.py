"""Live batch: merge collected raw text into stories, enrich and verify, rank and publish."""

import logging
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.adapters.clients import (
    EmbeddingClient,
    LLMClient,
    enrich,
    live_clients,
    translation_client,
)
from bc02.adapters.openai import ProviderConfigError
from bc02.config import Configuration
from bc02.db.locks import ensure_lock, job_lock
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
from bc02.observability import observation
from bc02.pipeline.filtering import screen_raw
from bc02.pipeline.processing import independent_sources, rank, report_fields
from bc02.pipeline.processing_state import (
    cached_enrichment,
    cached_output,
    finished_input,
    input_signature,
    triaged_out,
)
from bc02.pipeline.runner import assign_story, publish_scope, select_diverse
from bc02.pipeline.translation import translate_published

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


def held_reason(audit: list[dict[str, Any]], exc: Exception) -> str:
    """Last provider failure code of a held story, or the local check that rejected it."""
    if "budget exhausted" in str(exc):
        return "budget_exhausted"
    calls = [item for item in audit if item.get("stage") != "triage"]
    # An earlier attempt's code does not explain a draft that later passed the provider
    # checks and was then rejected by local validation.
    if calls and calls[-1].get("failure_code"):
        return str(calls[-1]["failure_code"])
    return "local_validation"


def window_streams(
    session: Session, domain_id: str, as_of: datetime, config: Configuration
) -> set[str]:
    """Streams of verified stories of a scope published within the gate window before as_of.

    Stories come from any live processing run up to as_of, including held ones: a held run
    still stored only verified stories. One thin week of community posts then no longer
    holds the whole scope (user decision 2026-11-10).
    """
    oldest = as_of - timedelta(days=config.pipeline.publish_gate.source_stream_window_days)
    links: set[str] = set()
    for row, started in session.execute(
        select(StoryDomain, CrawlRun.started_at)
        .join(CrawlRun, CrawlRun.id == StoryDomain.run_id)
        .where(StoryDomain.domain_id == domain_id, CrawlRun.fixture.is_(False))
    ).all():
        started = started if started.tzinfo else started.replace(tzinfo=UTC)
        published = (
            parse_date(row.published_date[:10]) if row.published_date[:1].isdigit() else None
        )
        if started <= as_of and published is not None and oldest <= published <= as_of:
            links.update(row.links)
    if not links:
        return set()
    return {
        stream
        for (stream,) in session.execute(
            select(SourceRow.stream)
            .join(RawDocument, RawDocument.source_id == SourceRow.id)
            .where(RawDocument.canonical_url.in_(links))
            .distinct()
        )
    }


def run_processing(
    engine: Engine,
    config: Configuration,
    root: Path = Path("config"),
    llm: LLMClient | None = None,
    embedding: EmbeddingClient | None = None,
    as_of: datetime | None = None,
) -> str:
    """Process pending documents; `as_of` rebuilds a past period frozen at that time."""
    run_id = str(uuid4())
    if llm is None or embedding is None:
        real_llm, real_embedding = live_clients()
        llm, embedding = llm or real_llm, embedding or real_embedding
    audit_start = len(getattr(llm, "audit", []))
    with (
        observation(
            "pipeline.process",
            feature="processing",
            metadata={"run_id": run_id, "backfill": as_of is not None},
        ) as batch,
        job_lock(
            engine, "processing", timedelta(minutes=config.pipeline.llm.lock_ttl_minutes)
        ) as holder,
    ):
        try:
            status = process_locked(engine, config, run_id, root, llm, embedding, holder, as_of)
        except BaseException:
            with Session(engine) as session:
                run = session.get(CrawlRun, run_id)
                if run is not None:
                    run.status = "processing_failed"
                    audit = list(getattr(llm, "audit", []))[audit_start:]
                    run.metrics = {
                        **run.metrics,
                        "audit": audit,
                        "llm_cost": sum(float(item.get("cost", 0)) for item in audit),
                    }
                    session.commit()
            raise
        batch.update(output={"publication_status": status})
        translate_after_processing(engine, config, llm, run_id)
        if as_of is None:
            from bc02.adapters.openai import OpenAIClient
            from bc02.assistant.summaries import after_publish

            if isinstance(llm, OpenAIClient):
                try:
                    after_publish(engine, config, run_id)
                except Exception:
                    logger.warning("Report summary metrics could not be saved for %s", run_id)
        if config.pipeline.dashboard.topic_workspace:
            from bc02.chat.index import index_after_publish

            ready = []
            try:
                ready = index_after_publish(engine, config, embedding, run_id)
            except Exception:
                logger.warning("Chat index status could not be saved for publication %s", run_id)
            if config.pipeline.dashboard.personal_assistant and as_of is None:
                from bc02.assistant.watch import recheck_after_publish
                from bc02.chat.assistant import live_chat_model

                for indexed_run in ready:
                    try:
                        recheck_after_publish(
                            engine,
                            config,
                            live_chat_model,
                            embedding,
                            indexed_run,
                        )
                    except Exception:
                        logger.warning(
                            "Watched questions could not be checked for publication %s",
                            indexed_run,
                        )
        if as_of is None:
            from bc02.pipeline.entities import save_suggestions

            try:
                with Session(engine) as session:
                    publication = session.get(CrawlRun, run_id)
                    published = bool(
                        publication and any(publication.metrics.get("publication", {}).values())
                    )
                if published:
                    today = utcnow().astimezone(ZoneInfo(config.pipeline.timezone)).date()
                    save_suggestions(engine, config, embedding, run_id, today)
            except Exception:
                logger.warning(
                    "Entity suggestions could not be prepared for publication %s", run_id
                )
        return run_id


def translate_after_processing(
    engine: Engine, config: Configuration, llm: LLMClient, run_id: str
) -> None:
    """Translate newly published foreign text; the outcome is recorded on the run."""
    try:
        # TRANSLATION_PROVIDER=gemini swaps only this step; the processing LLM is unchanged.
        translator = translation_client(llm)
        if translator is None:
            return
        summary = translate_published(engine, config, translator)
    except Exception:
        # Translation only changes the display layer, so it never fails a processed run.
        logger.exception("Translation after processing failed")
        summary = {"error": "translation_failed"}
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        if run is not None:
            run.metrics = {**run.metrics, "translation": summary}
            session.commit()


def process_locked(
    engine: Engine,
    config: Configuration,
    run_id: str,
    root: Path,
    llm: LLMClient | None,
    embedding: EmbeddingClient | None,
    holder: str,
    as_of: datetime | None = None,
) -> str:
    backfill = as_of is not None
    reference = as_of or utcnow()
    if llm is None or embedding is None:
        real_llm, real_embedding = live_clients()
        llm = llm or real_llm
        embedding = embedding or real_embedding
    settings = config.pipeline
    job_audit_start = len(getattr(llm, "audit", []))
    missing = settings.extraction["missing_value"]
    review_flag = settings.extraction["review_flag"]
    with Session(engine) as session:
        snapshot = config.model_dump(mode="json")
        snapshot["runtime"] = {
            "llm_client": type(llm).__name__,
            "embedding_model": getattr(embedding, "model", type(embedding).__name__),
        }
        run = CrawlRun(id=run_id, fixture=False, status="processing", config=snapshot)
        if backfill:
            # The dashboard and reports date a period by started_at, so a rebuilt past
            # period carries its own reference time; the real run time goes in metrics.
            run.started_at = reference
        session.add(run)
        session.commit()
        metrics: dict[str, Any] = {
            "pending": 0,
            "too_old": 0,
            "articles": 0,
            "llm_attempts": 0,
            "llm_errors": 0,
            "unverified": 0,
            "deferred": 0,
            "filtered_out": 0,
            "filter_review": 0,
            "llm_cost": 0.0,
            "cached_enrichments": 0,
            "reused_articles": 0,
            # Stories the short triage call graded 0; they never reach full enrichment.
            "triage_rejected": 0,
            "repaired": 0,
            # Held stories by failure code; the gate still counts all of them as LLM errors.
            "held_by_reason": {},
            # Raw documents entering processing per collection stream (BRD Sheet 2).
            "streams": {},
            "backfill": backfill,
            "executed_at": utcnow().isoformat(),
            # Backfill skips documents published after the period or without a date.
            "after_period": 0,
        }
        # Live raw documents that have not become articles yet, from any collection run.
        pending = list(
            session.scalars(
                select(RawDocument)
                .join(CrawlRun, CrawlRun.id == RawDocument.run_id)
                .where(CrawlRun.fixture.is_(False))
            )
        )
        members: dict[str, list[RawDocument]] = {}
        eligible_scopes: dict[str, list[str]] = {}
        source_streams: dict[str, str] = {}
        vectors: dict[str, list[float]] = {}
        for raw in pending:
            if backfill:
                published_at = parse_date(raw.details.get("published"))
                if published_at is None or published_at > reference:
                    metrics["after_period"] += 1
                    continue
            article = session.get(Article, raw.id)
            metrics["pending"] += int(article is None)
            source = session.get(SourceRow, raw.source_id)
            funnel = metrics["streams"].setdefault(
                source.stream if source else missing, {"pending": 0, "too_old": 0, "articles": 0}
            )
            funnel["pending"] += int(article is None)
            assessment = screen_raw(raw, config, reference)
            if not backfill:
                # A past-period screen must not overwrite the current filter result.
                raw.details = {**raw.details, "relevance_filter": assessment.model_dump()}
            if "too_old" in assessment.reasons:
                metrics["too_old"] += 1
                funnel["too_old"] += 1
            if not assessment.eligible_scopes:
                metrics["filtered_out"] += 1
                metrics["filter_review"] += int(assessment.status == "review")
                continue
            eligible_scopes[raw.id] = assessment.eligible_scopes
            if source is not None:
                source_streams[raw.id] = source.stream
            published = parse_date(raw.details.get("published"))
            vector = (
                article.embedding
                if article
                else embedding.embed(raw.text[: int(settings.embedding["max_chars"])])
            )
            if len(vector) != settings.embedding["dimensions"]:
                raise ValueError("Embedding dimension mismatch")
            story_id = (
                article.story_id if article else assign_story(session, raw.id, vector, config)
            )
            if article is None:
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
            metrics["articles"] += int(article is None)
            metrics["reused_articles"] += int(article is not None)
            funnel["articles"] += int(article is None)
        session.commit()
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
            # Recompute eligibility from raw text; stale collection hints are not trusted.
            candidates = [
                story_id
                for story_id, docs in members.items()
                if any(pack.domain_id in eligible_scopes[doc.id] for doc in docs)
            ]
            signatures = {
                story: input_signature(
                    [doc for doc in members[story] if pack.domain_id in eligible_scopes[doc.id]],
                    pack,
                    config,
                    llm,
                )
                for story in candidates
            }
            cached = {
                story: cached_enrichment(session, story, pack.domain_id, signatures[story])
                for story in candidates
            }

            candidates = [
                story
                for story in candidates
                if not finished_input(
                    session, cached[story], domain.published_run_id, signatures[story]
                )
                and not triaged_out(session, story, pack.domain_id, signatures[story])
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
            reusable = [story for story in candidates if cached[story] is not None]
            fresh = [story for story in candidates if cached[story] is None]
            metrics["deferred"] += max(0, len(fresh) - settings.llm.max_stories_per_scope)
            covered_streams: set[str] = set()
            first_by_stream = []
            remaining = []
            for story_id in fresh:
                candidate_streams = {
                    source_streams[doc.id]
                    for doc in members[story_id]
                    if doc.id in source_streams and pack.domain_id in eligible_scopes[doc.id]
                }
                if candidate_streams - covered_streams:
                    first_by_stream.append(story_id)
                    covered_streams.update(candidate_streams)
                else:
                    remaining.append(story_id)
            candidates = (
                reusable + (first_by_stream + remaining)[: settings.llm.max_stories_per_scope]
            )
            rubric = config.rubrics[pack.domain_id].text
            budget = settings.llm.max_input_chars - len(rubric) - PROMPT_OVERHEAD_CHARS
            streams: set[str] = set()
            errors = 0
            screened = 0
            triage = getattr(llm, "triage", None)
            for story_id in candidates:
                docs = [
                    doc for doc in members[story_id] if pack.domain_id in eligible_scopes[doc.id]
                ]
                lead = max(docs, key=lambda doc: len(doc.text))
                related = [doc for doc in docs if doc is not lead][
                    : settings.llm.max_documents_per_story - 1
                ]
                # Split the input budget so the LLM can compare reports for contradictions.
                share = (budget - RELATED_OVERHEAD_CHARS * len(related)) // (1 + len(related))
                cost_before = float(getattr(llm, "cost", 0))
                audit_start = len(getattr(llm, "audit", []))
                try:
                    ensure_lock(session, "processing", holder)
                    cached_row = cached[story_id]
                    if cached_row is not None:
                        result = cached_output(cached_row)
                        metrics["cached_enrichments"] += 1
                    else:
                        if callable(triage):
                            try:
                                verdict = triage(lead.text, pack, rubric)
                            except ProviderConfigError:
                                raise
                            except ValueError:
                                # A failed screen never drops a story; full enrichment decides.
                                verdict = None
                            cost = max(0.0, float(getattr(llm, "cost", cost_before)) - cost_before)
                            metrics["llm_cost"] += cost
                            if verdict is not None and verdict.relevance == 0:
                                screened += 1
                                metrics["triage_rejected"] += 1
                                session.add(
                                    EnrichmentRun(
                                        id=str(uuid4()),
                                        story_id=story_id,
                                        domain_id=domain.id,
                                        run_id=run_id,
                                        model=str(getattr(llm, "model", type(llm).__name__)),
                                        prompt_version=settings.llm.prompt_version,
                                        cost=cost,
                                        valid=False,
                                        result={
                                            "stage": "triage",
                                            "triage": verdict.model_dump(),
                                            "input_signature": signatures[story_id],
                                            "audit": list(getattr(llm, "audit", []))[audit_start:],
                                        },
                                    )
                                )
                                session.commit()
                                continue
                            cost_before = float(getattr(llm, "cost", 0))
                        metrics["llm_attempts"] += 1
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
                except ProviderConfigError:
                    # Wrong key, model or permission: stop the run (processing_failed) rather
                    # than hold every story and record a misleading LLM error rate.
                    raise
                except ValueError as exc:
                    errors += 1
                    metrics["llm_errors"] += 1
                    reason = held_reason(list(getattr(llm, "audit", []))[audit_start:], exc)
                    held = metrics["held_by_reason"]
                    held[reason] = held.get(reason, 0) + 1
                    logger.warning(
                        "Story %s held for %s (%s)", story_id, pack.domain_id, type(exc).__name__
                    )
                    session.add(
                        EnrichmentRun(
                            id=str(uuid4()),
                            story_id=story_id,
                            domain_id=domain.id,
                            run_id=run_id,
                            model=str(getattr(llm, "model", type(llm).__name__)),
                            prompt_version=settings.llm.prompt_version,
                            cost=max(0.0, float(getattr(llm, "cost", cost_before)) - cost_before),
                            valid=False,
                            result={
                                "error_type": type(exc).__name__,
                                "failure_code": reason,
                                # Messages are fixed application strings, never source text.
                                "error_message": str(exc),
                                "input_signature": signatures[story_id],
                                "audit": list(getattr(llm, "audit", []))[audit_start:],
                            },
                        )
                    )
                    metrics["llm_cost"] += max(
                        0.0, float(getattr(llm, "cost", cost_before)) - cost_before
                    )
                    session.commit()
                    continue
                metrics["llm_cost"] += result.cost
                metrics["repaired"] += int(result.repaired and cached_row is None)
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
                            "output": result.model_dump(),
                            "input_signature": signatures[story_id],
                            "article_ids": (
                                cached_row.result.get("article_ids", [])
                                if cached_row is not None
                                else [doc.id for doc in [lead, *related]]
                            ),
                            "audit": list(getattr(llm, "audit", []))[audit_start:],
                        },
                    )
                )
                session.commit()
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
                            result.relevance,
                            published,
                            independent,
                            tier,
                            flags,
                            pack,
                            config,
                            reference,
                        ),
                        title=result.title,
                        summary=result.summary,
                        country=settings.country_aliases.get(result.country, result.country),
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
            select_diverse(session, domain.id, run_id, vectors, config, reference)
            streams |= window_streams(session, domain.id, reference, config)
            gate[domain.id] = []
            ensure_lock(session, "processing", holder)
            publication[domain.id] = publish_scope(
                session,
                domain,
                run_id,
                streams,
                errors,
                # Triage-screened stories never reached enrichment, so they are not attempts.
                len(candidates) - screened,
                config,
                gate[domain.id],
            )
            if not publication[domain.id]:
                logger.warning("Scope %s held; dashboard keeps the previous period", domain.id)
            session.commit()
        status = "published" if publication and all(publication.values()) else "held"
        run.status = status
        verification_errors = Counter(
            check["error_kind"]
            for item in list(getattr(llm, "audit", []))[job_audit_start:]
            for check in item.get("claim_checks", [])
            if not check["supported"] or check["error_kind"] != "none"
        )
        run.metrics = {
            **metrics,
            "publication": publication,
            "published_at": utcnow().isoformat(),
            "gate": gate,
            "verification_errors": dict(verification_errors),
            "global_verification_rejections": sum(
                item.get("verification_supported") is False
                for item in list(getattr(llm, "audit", []))[job_audit_start:]
            ),
        }
        if config.pipeline.dashboard.topic_workspace and any(publication.values()):
            run.metrics = {**run.metrics, "chat_index": {"status": "pending", "attempts": 0}}
        session.commit()
    return status
