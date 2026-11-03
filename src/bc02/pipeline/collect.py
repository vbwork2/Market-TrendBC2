"""Live collection from enabled RSS and list sources. Stores raw text only; no AI steps."""

import hashlib
import json
import logging
import os
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit
from uuid import uuid4

import httpx
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from bc02.config import Configuration, Source
from bc02.connectors.base import Candidate, QueryPlan, SourceConnector
from bc02.connectors.implementations import RssConnector, WebListConnector
from bc02.db.models import CrawlRun, RawDocument, SourceRow, utcnow
from bc02.pipeline.processing import canonicalize, extract
from bc02.pipeline.progress import CollectionProgress, ProgressCallback
from bc02.pipeline.report import stream_totals
from bc02.pipeline.topics import discovery_keywords, scope_hints
from bc02.policy.gate import Blocklist, PolicyClient, PolicyDenied

logger = logging.getLogger(__name__)

# Naver and web search stay disabled until their providers are approved.
LIVE_CONNECTORS: dict[str, Callable[[PolicyClient], SourceConnector]] = {
    "rss": RssConnector,
    "web_list": WebListConnector,
}


def matched_scopes(text: str, config: Configuration) -> list[str]:
    return scope_hints(text, config)


def query_terms(source: Source, config: Configuration) -> list[str]:
    if source.query_terms:
        return source.query_terms
    return list(
        dict.fromkeys(
            term
            for pack in config.domains
            if pack.status == "active" and source.group in pack.source_groups
            for language in source.languages
            for term in pack.queries.get(language, [])
        )
    )


def query_plans(source: Source, config: Configuration) -> list[QueryPlan]:
    """Keyword feeds first: the publisher pre-filters them, so they use the fetch budget best."""
    assert source.url is not None
    keywords = discovery_keywords(config, source)
    hosts = tuple(source.allowed_hosts)
    template = source.query_url
    terms = query_terms(source, config) if template else []
    plans = [
        QueryPlan(source.id, str(template).format(query=quote(term, safe="")), keywords, hosts)
        for term in terms
    ]
    return [*plans, QueryPlan(source.id, source.url, keywords, hosts)]


def collect_source(
    session: Session,
    source: Source,
    client: PolicyClient,
    config: Configuration,
    run_id: str,
    records: list[dict[str, Any]],
    on_progress: Callable[[str, dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    stats: dict[str, Any] = {
        "stream": source.stream,
        "error": "",
        "discovered": 0,
        "fetched": 0,
        "new": 0,
        "duplicates": 0,
        "too_old": 0,
        "too_short": 0,
        "failed": 0,
        "off_topic": 0,
        "topic_candidates": 0,
        "fetch_attempts": 0,
        "feeds_read": 0,
        "feeds_failed": 0,
        "scope_matches": {},
    }
    connector = LIVE_CONNECTORS[source.connector](client)
    crawler = config.pipeline.crawler
    oldest = datetime.now(UTC) - timedelta(days=config.pipeline.prefilter["max_age_days"])
    candidates: dict[str, Candidate] = {}
    # Items from a keyword feed are topical by the publisher's own tag or search.
    from_query: set[str] = set()
    for plan in query_plans(source, config):
        if on_progress:
            on_progress("discovering", stats)
        try:
            found = list(connector.discover(plan))
        except (PolicyDenied, httpx.HTTPError) as exc:
            stats["feeds_failed"] += 1
            stats["error"] = str(exc)
            logger.warning("Feed %s of %s skipped: %s", plan.entry_url, source.id, exc)
            if source.id in client.stopped_sources:
                break
            continue
        stats["feeds_read"] += 1
        for candidate in found:
            candidates.setdefault(candidate.url, candidate)
            if plan.entry_url != source.url:
                from_query.add(candidate.url)
    # Scan every feed before applying the fetch budget to topical candidates.
    for candidate in candidates.values():
        stats["discovered"] += 1
        if candidate.published is not None and candidate.published < oldest:
            stats["too_old"] += 1
            continue
        hints = scope_hints(candidate.title + "\n" + candidate.summary, config, source)
        if not hints and candidate.url not in from_query:
            stats["off_topic"] += 1
            continue
        stats["topic_candidates"] += 1
        if stats["fetch_attempts"] >= crawler.max_items_per_source:
            continue
        stats["fetch_attempts"] += 1
        if on_progress:
            on_progress("fetching", stats)
        # One bad link must not stop the source; a 403 or exhausted 429 still does.
        try:
            document = connector.fetch(candidate)
            url = canonicalize(document.url)
            client.blocklist.check(url)
        except (PolicyDenied, httpx.HTTPError) as exc:
            stats["failed"] += 1
            stats["error"] = str(exc)
            logger.warning("Article skipped for %s: %s", source.id, exc)
            if source.id in client.stopped_sources:
                break
            continue
        stats["fetched"] += 1
        language = source.languages[0]
        text = extract(document.content, document.content_type, language, config)
        if len(text) < config.pipeline.prefilter["min_chars"]:
            stats["too_short"] += 1
            continue
        scopes = scope_hints(candidate.title + "\n" + text, config, source)
        if not scopes:
            stats["off_topic"] += 1
            continue
        details = {
            "title": candidate.title,
            "published": candidate.published.isoformat() if candidate.published else None,
            "language": language,
            "region": source.region,
            "from_query_feed": candidate.url in from_query,
            "candidate_scopes": scopes,
        }
        content_hash = hashlib.sha256(text.encode()).hexdigest()
        raw_id = hashlib.sha256((url + content_hash).encode()).hexdigest()
        raw = session.get(RawDocument, raw_id)
        if raw:
            raw.last_seen_at = utcnow()
            raw.details = details
            stats["duplicates"] += 1
        else:
            session.add(
                RawDocument(
                    id=raw_id,
                    source_id=source.id,
                    run_id=run_id,
                    canonical_url=url,
                    content_hash=content_hash,
                    text=text,
                    details=details,
                )
            )
            stats["new"] += 1
        records.append(
            {
                "id": raw_id,
                "source_id": source.id,
                "url": url,
                "title": candidate.title,
                "published": candidate.published.isoformat() if candidate.published else None,
                "language": language,
                "region": source.region,
                "chars": len(text),
                "matched_scopes": scopes,
                "scope_status": "candidate_unverified",
            }
        )
        for scope in scopes:
            stats["scope_matches"][scope] = stats["scope_matches"].get(scope, 0) + 1
    # Share of discovered items kept; a persistently low rate marks a source to prune (E1).
    kept = stats["new"] + stats["duplicates"]
    stats["topical_rate"] = round(kept / stats["discovered"], 3) if stats["discovered"] else 0.0
    return stats


def run_collection(
    engine: Engine,
    config: Configuration,
    http: httpx.Client,
    root: Path = Path("config"),
    output_dir: Path = Path("data/crawl"),
    sleep: Callable[[float], None] = time.sleep,
    on_progress: ProgressCallback | None = None,
) -> str:
    # Constructing the blocklist first makes a missing file fatal before any request.
    blocklist = Blocklist(root / "blocklist.txt")
    client = PolicyClient(
        http, blocklist, config.pipeline.crawler, os.getenv("CONTACT_EMAIL", ""), sleep=sleep
    )
    sources = [source for source in config.sources.sources if source.enabled]
    run_id = str(uuid4())
    records: list[dict[str, Any]] = []
    source_metrics: dict[str, dict[str, Any]] = {}
    with Session(engine) as session:
        run = CrawlRun(id=run_id, fixture=False, config=config.model_dump(mode="json"))
        session.add(run)
        session.commit()
        for index, source in enumerate(sources):

            def report(
                phase: str,
                stats: dict[str, Any],
                source_id: str = source.id,
                source_index: int = index,
            ) -> None:
                if on_progress:
                    on_progress(
                        CollectionProgress(
                            phase,
                            source_id,
                            source_index + int(phase == "source_complete"),
                            len(sources),
                            int(stats.get("discovered", 0)),
                            int(stats.get("fetched", 0)),
                            int(stats.get("new", 0)) + int(stats.get("duplicates", 0)),
                            max(
                                int(stats.get("failed", 0)) + int(stats.get("feeds_failed", 0)),
                                int(bool(stats.get("error"))),
                            ),
                        )
                    )

            report("discovering", {})
            if source.connector not in LIVE_CONNECTORS or not source.url or source.render_js:
                source_metrics[source.id] = {"stream": source.stream, "error": "Not supported"}
                logger.warning("Source %s skipped: connector not available", source.id)
                report("source_complete", source_metrics[source.id])
                continue
            row = session.get(SourceRow, source.id) or SourceRow(id=source.id)
            row.name = source.name
            row.connector = source.connector
            row.publisher = urlsplit(source.url).hostname or source.id
            row.stream = source.stream
            row.tier = source.tier
            row.enabled = True
            row.config = source.model_dump()
            session.merge(row)
            session.flush()
            source_metrics[source.id] = collect_source(
                session, source, client, config, run_id, records, report
            )
            logger.info("Source %s: %s", source.id, source_metrics[source.id])
            # Commit per source so an interrupted run keeps what it already collected.
            session.commit()
            report("source_complete", source_metrics[source.id])
        totals = {
            key: sum(int(stats.get(key, 0)) for stats in source_metrics.values())
            for key in ("discovered", "fetched", "new", "duplicates", "failed")
        }
        run.status = "collected" if records else "empty"
        run.metrics = {
            **totals,
            "sources": source_metrics,
            "streams": stream_totals(source_metrics, {source.stream for source in sources}),
        }
        session.commit()
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / f"{run_id}.jsonl").open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
    if on_progress:
        on_progress(CollectionProgress("complete", "", len(sources), len(sources)))
    return run_id
