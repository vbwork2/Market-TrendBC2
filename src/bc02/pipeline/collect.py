"""Continuous collection from enabled sources. Stores raw text only; no AI steps.

Sources run in parallel worker threads that only do network and parsing work; the calling
thread owns the database session and the progress callback. The `crawl_urls` frontier keeps
one row per link, so each poll fetches only links it has not finished before and picks up
links left over by the fetch budget or by retryable errors.
"""

import hashlib
import json
import logging
import os
import queue
import threading
import time
from collections.abc import Callable, Iterable
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit
from uuid import uuid4

import httpx
from sqlalchemy import Engine, func, select, update
from sqlalchemy.orm import Session

from bc02.adapters.tavily import TAVILY_ENDPOINT, SearchBudgetReached, TavilySearch
from bc02.config import Configuration, Source
from bc02.connectors.base import Candidate, QueryPlan, SourceConnector, SourceError
from bc02.connectors.browser import (
    PlaywrightRenderer,
    RenderedWebListConnector,
    Renderer,
    playwright_available,
)
from bc02.connectors.community import CommunityConnector
from bc02.connectors.implementations import RssConnector, SitemapConnector, WebListConnector
from bc02.connectors.research import (
    RESEARCH_ENDPOINTS,
    ClinicalTrialsConnector,
    PubMedConnector,
)
from bc02.db.locks import job_lock
from bc02.db.models import CrawlRun, CrawlUrl, RawDocument, SourceRow, utcnow
from bc02.pipeline.filtering import screen_document
from bc02.pipeline.processing import canonicalize, extract, page_metadata
from bc02.pipeline.progress import CollectionProgress, ProgressCallback
from bc02.pipeline.report import stream_totals
from bc02.pipeline.topics import discovery_keywords, scope_hints
from bc02.policy.gate import PolicyClient, PolicyDenied, check_url

logger = logging.getLogger(__name__)

# The API sources also require explicit source approval.
LIVE_CONNECTORS: dict[str, Callable[[PolicyClient], SourceConnector]] = {
    "rss": RssConnector,
    "web_list": WebListConnector,
    "sitemap": SitemapConnector,
    "community": CommunityConnector,
}
RESEARCH_CONNECTORS: dict[str, Callable[[PolicyClient], SourceConnector]] = {
    "pubmed": PubMedConnector,
    "clinicaltrials": ClinicalTrialsConnector,
}

# These states are picked up again by later polls even when the feed no longer lists the link.
RETRY_STATES = {"budget", "failed"}
DISCOVERY_MISS = ("off_topic", "discovery")
# Dates the publisher states as the publication time, rather than a modification time.
PUBLISHED_SOURCES = {"feed_published", "sitemap_news", "community_published", "api_published"}
DISCOVERY_VERSION = "frontier-v2"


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
            if source.connector != "web_search" or language != "ko"
            for term in pack.queries.get(language, [])
        )
    )


def query_plans(source: Source, config: Configuration) -> Iterable[tuple[QueryPlan, bool]]:
    """Yield each plan and whether it is a keyword feed, starting with the keyword feeds."""
    assert source.url is not None
    crawler = config.pipeline.crawler
    if source.connector in {"api", "web_search"}:
        days = (
            config.pipeline.web_search.lookback_days
            if source.connector == "web_search"
            else config.pipeline.prefilter["max_age_days"]
        )
        since = datetime.now(UTC) - timedelta(days=days)
        for term in query_terms(source, config):
            yield QueryPlan(source.id, source.url, term=term, since=since), True
        return
    # Only list pages use these: their links include menus and footers, not just articles.
    # A source that sets discovery_filter: none lists a content search already scoped by its
    # URL, where titles often lack the scope term (82cook, 10/11/2026).
    keywords = () if source.discovery_filter == "none" else discovery_keywords(config, source)

    def plan(url: str) -> QueryPlan:
        return QueryPlan(
            source.id,
            url,
            keywords,
            tuple(source.allowed_hosts),
            source.unwrap_param,
            tuple(source.include_paths),
            crawler.max_sitemaps_per_source,
            tuple(source.sitemap_children),
            source.community,
        )

    if source.query_url:
        for term in query_terms(source, config):
            yield plan(source.query_url.format(query=quote(term, safe=""))), True
    yield plan(source.url), False
    if source.page_url:
        for page in range(2, source.max_pages + 1):
            yield plan(source.page_url.format(page=page)), False


@dataclass
class Frontier:
    """Links already decided before this poll, shared read-only by all workers."""

    final: set[str] = field(default_factory=set)
    attempts: dict[str, int] = field(default_factory=dict)
    retry: dict[str, list[Candidate]] = field(default_factory=dict)
    claimed: set[str] = field(default_factory=set)
    discovery_misses: set[str] = field(default_factory=set)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def claim(self, url: str) -> bool:
        """True once per link per poll, so two sources never fetch the same article."""
        with self.lock:
            if url in self.claimed:
                return False
            self.claimed.add(url)
            return True

    def record_discovery_miss(self, url: str) -> bool:
        """Record a metadata miss once without reserving the URL for this source."""
        with self.lock:
            if url in self.attempts or url in self.discovery_misses:
                return False
            self.discovery_misses.add(url)
            return True


def load_frontier(
    session: Session, max_attempts: int, reopen_since: datetime | None = None
) -> Frontier:
    """`reopen_since` (backfill only) retries too_old links published on or after that time."""
    frontier = Frontier()
    rows = session.execute(
        select(
            CrawlUrl.canonical_url,
            CrawlUrl.source_id,
            CrawlUrl.status,
            CrawlUrl.reason,
            CrawlUrl.attempts,
            CrawlUrl.title,
            CrawlUrl.published,
            CrawlUrl.date_source,
        )
    )
    for url, source_id, status, reason, attempts, title, published, date_source in rows:
        frontier.attempts[url] = attempts
        if (status, reason) == DISCOVERY_MISS:
            continue
        if published is not None and published.tzinfo is None:
            published = published.replace(tzinfo=UTC)
        reopened = (
            status == "too_old"
            and reopen_since is not None
            and published is not None
            and published >= reopen_since
        )
        if (status in RETRY_STATES or reopened) and attempts < max_attempts:
            frontier.retry.setdefault(source_id, []).append(
                Candidate(source_id, url, title, published, "", date_source)
            )
        else:
            frontier.final.add(url)
    return frontier


@dataclass
class SourceResult:
    source: Source
    stats: dict[str, Any]
    links: list[dict[str, Any]] = field(default_factory=list)
    documents: list[dict[str, Any]] = field(default_factory=list)


def new_stats(source: Source) -> dict[str, Any]:
    return {
        "stream": source.stream,
        "error": "",
        "discovered": 0,
        "seen": 0,
        "retried": 0,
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
        "filter_statuses": {},
    }


def collection_metrics(
    source_metrics: dict[str, dict[str, Any]], sources: list[Source]
) -> dict[str, Any]:
    """Keep counters for committed sources available even when a later export fails."""
    return {
        **{
            key: sum(int(stats.get(key, 0)) for stats in source_metrics.values())
            for key in ("discovered", "seen", "fetched", "new", "duplicates", "failed")
        },
        "sources": source_metrics,
        "streams": stream_totals(source_metrics, {source.stream for source in sources}),
    }


def iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def topic_filtered(source: Source, config: Configuration) -> bool:
    """True when links must match a scope hint before they are fetched."""
    mode = source.discovery_filter or config.pipeline.crawler.discovery_filter
    return mode == "scope_hints"


def scan_source(
    source: Source,
    connector: SourceConnector,
    client: PolicyClient,
    config: Configuration,
    frontier: Frontier,
    emit: Callable[[str, dict[str, Any]], None],
) -> SourceResult:
    """Discover, fetch and extract one source without touching the database."""
    result = SourceResult(source, new_stats(source))
    stats = result.stats
    crawler = config.pipeline.crawler
    now = datetime.now(UTC)
    oldest = now - timedelta(days=config.pipeline.prefilter["max_age_days"])
    candidates: dict[str, Candidate] = {}
    # Items from a keyword feed are topical by the publisher's own tag or search.
    from_query: set[str] = set()
    for plan, keyword_feed in query_plans(source, config):
        emit("discovering", stats)
        try:
            found = list(connector.discover(plan))
        except SearchBudgetReached:
            stats["query_budget_exhausted"] = True
            break
        except (PolicyDenied, SourceError, httpx.HTTPError) as exc:
            stats["feeds_failed"] += 1
            stats["error"] = str(exc)
            logger.warning("Feed %s of %s skipped: %s", plan.entry_url, source.id, exc)
            if source.id in client.stopped_sources:
                break
            continue
        stats["feeds_read"] += 1
        for candidate in found:
            try:
                url = canonicalize(candidate.url)
                check_url(url)
            except (PolicyDenied, ValueError):
                continue
            candidates.setdefault(url, candidate)
            if keyword_feed:
                from_query.add(url)
    retries: set[str] = set()
    if source.id not in client.stopped_sources:
        for candidate in frontier.retry.get(source.id, []):
            retries.add(candidate.url)
            if candidate.url not in candidates:
                stats["retried"] += 1
                candidates[candidate.url] = candidate

    def link(url: str, candidate: Candidate, status: str, reason: str = "", **extra: Any) -> None:
        result.links.append(
            {
                "canonical_url": url,
                "title": candidate.title[:500],
                "published": candidate.published,
                "date_source": candidate.date_source,
                "status": status,
                "reason": reason[:500],
                "scan_started_at": now.isoformat(),
                "oldest_allowed_at": oldest.isoformat(),
                **extra,
            }
        )

    # Newest first, keyword-feed items before the rest, then apply the fetch budget.
    ordered = sorted(
        candidates.items(),
        key=lambda item: (
            item[0] not in from_query,
            -(item[1].published.timestamp() if item[1].published else 0),
        ),
    )
    for url, candidate in ordered:
        if url in frontier.final:
            stats["seen"] += 1
            continue
        too_old = candidate.published is not None and candidate.published < oldest
        if (
            not too_old
            and topic_filtered(source, config)
            and url not in from_query
            and url not in retries
            and not scope_hints(candidate.title + "\n" + candidate.summary, config, source)
        ):
            if frontier.record_discovery_miss(url):
                stats["discovered"] += 1
                stats["off_topic"] += 1
                link(url, candidate, *DISCOVERY_MISS)
            else:
                stats["seen"] += 1
            continue
        if not frontier.claim(url):
            stats["seen"] += 1
            continue
        stats["discovered"] += 1
        if too_old:
            stats["too_old"] += 1
            link(url, candidate, "too_old", candidate.date_source)
            continue
        stats["topic_candidates"] += 1
        if stats["fetch_attempts"] >= crawler.max_items_per_source:
            link(url, candidate, "budget")
            continue
        scoped = replace(
            candidate,
            source_id=source.id if source.connector == "api" else policy_scope(source, url),
        )
        if source.id in client.stopped_sources or scoped.source_id in client.stopped_sources:
            link(url, candidate, "budget", "source stopped")
            continue
        stats["fetch_attempts"] += 1
        emit("fetching", stats)
        fetch_one(url, scoped, source, connector, client, config, from_query, result, link)
    return result


def policy_scope(source: Source, url: str) -> str:
    """Policy key for a link: the source itself, or one publisher behind a search feed.

    A 403, an exhausted 429 or unreadable robots.txt from a third-party publisher stops that
    publisher only; on the source's own hosts it still stops the whole source.
    """
    host = urlsplit(url).hostname or ""
    own = {*source.allowed_hosts, urlsplit(source.url or "").hostname}
    return source.id if host in own else f"{source.id}@{host}"


def final_denial(exc: Exception) -> str | None:
    """Errors a retry cannot fix, so the link is not fetched again."""
    if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code in {404, 410}:
        return "gone"
    if isinstance(exc, PolicyDenied) and str(exc).startswith(
        ("Robots disallows", "Only text", "Non-public", "Invalid public", "Redirect limit")
    ):
        return "denied"
    return None


def fetch_one(
    url: str,
    candidate: Candidate,
    source: Source,
    connector: SourceConnector,
    client: PolicyClient,
    config: Configuration,
    from_query: set[str],
    result: SourceResult,
    link: Callable[..., None],
) -> None:
    stats = result.stats
    # One bad link must not stop the source; a 403 or exhausted 429 still does.
    try:
        document = connector.fetch(candidate)
        final_url = canonicalize(document.url)
        check_url(final_url)
    except (PolicyDenied, SourceError, httpx.HTTPError) as exc:
        stats["failed"] += 1
        stats["error"] = str(exc)
        logger.warning("Article skipped for %s: %s", source.id, exc)
        link(url, candidate, final_denial(exc) or "failed", str(exc), attempted=True)
        return
    stats["fetched"] += 1
    # Some adapters obtain the original title and date only after reading the article page.
    candidate = document.candidate
    language = source.languages[0]
    try:
        metadata = page_metadata(document.content) if "html" in document.content_type else {}
        if source.connector == "web_search" and len(source.languages) > 1:
            declared = metadata.get("language")
            language = declared if declared in source.languages else "und"
        text = extract(document.content, document.content_type, language, config)
        page_date = metadata.get("published")
    except Exception as exc:  # A parser bug on one page must not end the batch.
        stats["failed"] += 1
        logger.exception("Extraction failed for %s", url)
        link(url, candidate, "failed", f"extract: {type(exc).__name__}", attempted=True)
        return
    published, date_source = candidate.published, candidate.date_source
    if page_date is not None and (published is None or date_source not in PUBLISHED_SOURCES):
        published, date_source = page_date, "html_meta"
    candidate = replace(candidate, published=published, date_source=date_source or "missing")
    title_source = "discovery"
    if candidate.title in {"", config.pipeline.extraction["missing_value"]} and metadata.get(
        "title"
    ):
        candidate = replace(candidate, title=str(metadata["title"])[:500])
        title_source = "html_meta"
    now = datetime.now(UTC)
    if published is not None and published < now - timedelta(
        days=config.pipeline.prefilter["max_age_days"]
    ):
        stats["too_old"] += 1
        link(url, candidate, "too_old", date_source, attempted=True, published=published)
        return
    if len(text) < config.pipeline.prefilter["min_chars"]:
        stats["too_short"] += 1
        link(url, candidate, "too_short", attempted=True, published=published)
        return
    scopes = scope_hints(candidate.title + "\n" + text, config, source)
    if topic_filtered(source, config) and not scopes:
        stats["off_topic"] += 1
        link(url, candidate, "off_topic", "content", attempted=True, published=published)
        return
    details: dict[str, Any] = {
        "title": candidate.title,
        "title_source": title_source,
        "published": iso(published),
        "date_source": date_source or "missing",
        "language": language,
        "region": source.region,
        "from_query_feed": url in from_query,
        "candidate_scopes": scopes,
        "date_quality": "publication"
        if date_source in PUBLISHED_SOURCES | {"html_meta"}
        else "update_fallback"
        if published
        else "missing",
        "publication_conflict": bool(metadata.get("publication_conflict")),
    }
    # Feeds sometimes carry timestamps ahead of the clock; keep the value and flag it.
    if published is not None and published > now + timedelta(days=1):
        details["date_flag"] = "future"
    assessment = screen_document(
        candidate.title, text, details["published"], config, source.group, stream=source.stream
    )
    details["relevance_filter"] = assessment.model_dump()
    statuses = stats["filter_statuses"]
    statuses[assessment.status] = statuses.get(assessment.status, 0) + 1
    for scope in scopes:
        stats["scope_matches"][scope] = stats["scope_matches"].get(scope, 0) + 1
    content_hash = hashlib.sha256(text.encode()).hexdigest()
    raw_id = hashlib.sha256((final_url + content_hash).encode()).hexdigest()
    result.documents.append(
        {
            "id": raw_id,
            "url": final_url,
            "content_hash": content_hash,
            "text": text,
            "details": details,
            "record": {
                "id": raw_id,
                "source_id": source.id,
                "url": final_url,
                "title": candidate.title,
                "published": details["published"],
                "language": language,
                "region": source.region,
                "chars": len(text),
                "matched_scopes": scopes,
                "scope_status": "candidate_unverified",
                "filter_status": assessment.status,
                "eligible_scopes": assessment.eligible_scopes,
            },
        }
    )
    link(url, candidate, "stored", attempted=True, published=published, raw_id=raw_id)


def skip_reason(source: Source, renderer: Renderer | None, search: TavilySearch | None) -> str:
    if source.connector in {"api", "web_search"}:
        if source.terms_status != "approved":
            return "Source terms not approved"
        endpoint = (
            TAVILY_ENDPOINT
            if source.connector == "web_search"
            else RESEARCH_ENDPOINTS.get(source.api or "")
        )
        if source.url != endpoint:
            return "Invalid API endpoint"
        if source.connector == "web_search" and search is None:
            return "Tavily provider or API key is missing"
        return ""
    if source.connector not in LIVE_CONNECTORS or not source.url:
        return "Not supported"
    if source.render_js and renderer is None:
        return "Playwright not installed"
    return ""


def run_collection(
    engine: Engine,
    config: Configuration,
    http: httpx.Client,
    root: Path = Path("config"),
    output_dir: Path = Path("data/crawl"),
    sleep: Callable[[float], None] = time.sleep,
    on_progress: ProgressCallback | None = None,
    renderer: Renderer | None = None,
    backfill_days: int | None = None,
) -> str:
    """One poll over every enabled source; the lock keeps polls from overlapping.

    `backfill_days` widens the age window for this run only and retries links an earlier poll
    skipped as too old. Every other policy check (robots, rate limit, 403/429) still applies.
    The weekly processing keeps its own prefilter.max_age_days window.
    """
    reopen_since = None
    if backfill_days is not None:
        if backfill_days <= config.pipeline.prefilter["max_age_days"]:
            raise ValueError("backfill_days must exceed prefilter.max_age_days")
        config = config.model_copy(deep=True)
        config.pipeline.prefilter["max_age_days"] = backfill_days
        reopen_since = datetime.now(UTC) - timedelta(days=backfill_days)
        # Deeper list pages for this run only; the copy above leaves regular polls unchanged.
        config.sources.sources = [
            source.model_copy(update={"max_pages": source.backfill_max_pages})
            if source.backfill_max_pages
            else source
            for source in config.sources.sources
        ]
    crawler = config.pipeline.crawler
    client = PolicyClient(http, crawler, os.getenv("CONTACT_EMAIL", ""), sleep=sleep)
    sources = [source for source in config.sources.sources if source.enabled]
    with job_lock(engine, "collection", timedelta(minutes=crawler.lock_ttl_minutes)):
        # Playwright is optional; without it render_js sources are skipped, others still run.
        if (
            renderer is None
            and any(source.render_js for source in sources)
            and playwright_available()
        ):
            renderer = PlaywrightRenderer(config.pipeline.browser)
        try:
            return collect_sources(
                engine, config, client, sources, output_dir, on_progress, renderer, reopen_since
            )
        finally:
            if renderer is not None:
                renderer.close()


def save_source(session: Session, result: SourceResult, run_id: str) -> None:
    """Write one source's links and documents; reruns update rows instead of duplicating them."""
    source, stats = result.source, result.stats
    added: set[str] = set()
    for document in result.documents:
        raw = session.get(RawDocument, document["id"])
        if document["id"] in added:
            stats["duplicates"] += 1
        elif raw:
            raw.last_seen_at = utcnow()
            raw.details = document["details"]
            stats["duplicates"] += 1
        else:
            session.add(
                RawDocument(
                    id=document["id"],
                    source_id=source.id,
                    run_id=run_id,
                    canonical_url=document["url"],
                    content_hash=document["content_hash"],
                    text=document["text"],
                    details=document["details"],
                )
            )
            added.add(document["id"])
            stats["new"] += 1
    session.flush()
    # Share of discovered items kept; a persistently low rate marks a source to prune (E1).
    kept = stats["new"] + stats["duplicates"]
    stats["topical_rate"] = round(kept / stats["discovered"], 3) if stats["discovered"] else 0.0
    urls = [item["canonical_url"] for item in result.links]
    existing: dict[str, CrawlUrl] = {}
    for start in range(0, len(urls), 500):
        chunk = urls[start : start + 500]
        existing.update(
            (row.canonical_url, row)
            for row in session.scalars(select(CrawlUrl).where(CrawlUrl.canonical_url.in_(chunk)))
        )
    now = utcnow()
    for item in result.links:
        row = existing.get(item["canonical_url"])
        if row is None:
            row = CrawlUrl(
                canonical_url=item["canonical_url"],
                source_id=source.id,
                stream=source.stream,
                attempts=0,
                first_seen_at=now,
            )
            session.add(row)
            existing[row.canonical_url] = row
        elif (item["status"], item["reason"]) == DISCOVERY_MISS:
            # A concurrent source may already have made a stronger decision about this URL.
            continue
        elif (row.status, row.reason) == DISCOVERY_MISS:
            row.source_id = source.id
            row.stream = source.stream
        row.status = item["status"]
        row.reason = item.get("reason", "")
        row.title = item["title"]
        row.published = item.get("published")
        row.date_source = item.get("date_source", "")
        row.attempts = (row.attempts or 0) + int(item.get("attempted", False))
        row.raw_id = item.get("raw_id", row.raw_id)
        row.run_id = run_id
        row.last_seen_at = now


def register_source(session: Session, source: Source) -> None:
    assert source.url is not None
    row = session.get(SourceRow, source.id) or SourceRow(id=source.id)
    row.name = source.name
    row.connector = source.connector
    row.publisher = urlsplit(source.url).hostname or source.id
    row.stream = source.stream
    row.tier = source.tier
    row.enabled = True
    row.config = source.model_dump()
    session.merge(row)


def collect_sources(
    engine: Engine,
    config: Configuration,
    client: PolicyClient,
    sources: list[Source],
    output_dir: Path,
    on_progress: ProgressCallback | None,
    renderer: Renderer | None,
    reopen_since: datetime | None = None,
) -> str:
    run_id = str(uuid4())
    crawler = config.pipeline.crawler
    records: list[dict[str, Any]] = []
    source_metrics: dict[str, dict[str, Any]] = {}
    events: queue.Queue[CollectionProgress] = queue.Queue()
    completed = 0
    output_dir.mkdir(parents=True, exist_ok=True)
    config_hash = hashlib.sha256(config.model_dump_json().encode("utf-8")).hexdigest()
    search = None
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    if os.getenv("WEB_SEARCH_PROVIDER") == "tavily" and api_key:
        search = TavilySearch(
            client,
            api_key,
            config.pipeline.web_search,
            config.pipeline.alerts["api_quota_warning_rate"],
        )

    def connector_for(source: Source) -> SourceConnector:
        if source.connector == "web_search":
            assert search is not None
            return search
        if source.api:
            return RESEARCH_CONNECTORS[source.api](client)
        return LIVE_CONNECTORS[source.connector](client)

    def emitter(source_id: str) -> Callable[[str, dict[str, Any]], None]:
        def emit(phase: str, stats: dict[str, Any]) -> None:
            events.put(
                CollectionProgress(
                    phase,
                    source_id,
                    completed,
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

        return emit

    def drain() -> None:
        # Progress callbacks run on the calling thread only (Streamlit needs its own context).
        while True:
            try:
                event = events.get_nowait()
            except queue.Empty:
                return
            if on_progress:
                on_progress(event)

    with Session(engine) as session:
        # The collection lock is held, so any run still marked running was interrupted.
        session.execute(
            update(CrawlRun)
            .where(CrawlRun.status == "running", CrawlRun.fixture.is_(False))
            .values(status="interrupted")
        )
        run = CrawlRun(id=run_id, fixture=False, config=config.model_dump(mode="json"))
        session.add(run)
        session.commit()
        try:
            frontier = load_frontier(session, crawler.max_fetch_attempts, reopen_since)
            runnable: list[Source] = []
            for source in sources:
                reason = skip_reason(source, renderer, search)
                if reason:
                    source_metrics[source.id] = {"stream": source.stream, "error": reason}
                    logger.warning("Source %s skipped: %s", source.id, reason)
                    completed += 1
                    emitter(source.id)("source_complete", source_metrics[source.id])
                    continue
                register_source(session, source)
                runnable.append(source)
            session.commit()

            def finish(result: SourceResult) -> None:
                nonlocal completed
                save_source(session, result, run_id)
                session.commit()
                records.extend(document["record"] for document in result.documents)
                source_metrics[result.source.id] = result.stats
                # Keep per-poll decisions after later polls update the frontier row.
                with (output_dir / f"{run_id}.links.jsonl").open("a", encoding="utf-8") as ledger:
                    for item in result.links:
                        entry = {
                            **item,
                            "published": iso(item.get("published")),
                            "run_id": run_id,
                            "source_id": result.source.id,
                            "stream": result.source.stream,
                            "source_languages": result.source.languages,
                            "observed_at": utcnow().isoformat(),
                            "rule_version": DISCOVERY_VERSION,
                            "config_hash": config_hash,
                        }
                        ledger.write(json.dumps(entry, ensure_ascii=False) + "\n")
                logger.info("Source %s: %s", result.source.id, result.stats)
                completed += 1
                emitter(result.source.id)("source_complete", result.stats)
                drain()

            def failed(source: Source, exc: BaseException) -> None:
                nonlocal completed
                logger.error("Source %s failed: %s", source.id, exc, exc_info=exc)
                source_metrics[source.id] = {
                    **new_stats(source),
                    "error": f"{type(exc).__name__}: {exc}",
                    "crashed": True,
                }
                completed += 1
                emitter(source.id)("source_complete", source_metrics[source.id])

            threaded = [source for source in runnable if not source.render_js]
            with ThreadPoolExecutor(max_workers=crawler.max_workers) as pool:
                futures: dict[Future[SourceResult], Source] = {
                    pool.submit(
                        scan_source,
                        source,
                        connector_for(source),
                        client,
                        config,
                        frontier,
                        emitter(source.id),
                    ): source
                    for source in threaded
                }
                pending = set(futures)
                while pending:
                    done, pending = wait(pending, timeout=0.2, return_when=FIRST_COMPLETED)
                    drain()
                    for future in done:
                        exc = future.exception()
                        if exc is None:
                            finish(future.result())
                        else:
                            failed(futures[future], exc)
            # Playwright's sync API is bound to one thread, so rendered sources run here.
            for source in runnable:
                if not source.render_js:
                    continue
                assert renderer is not None
                connector = RenderedWebListConnector(client, renderer, config.pipeline.browser)
                try:
                    result = scan_source(
                        source, connector, client, config, frontier, emitter(source.id)
                    )
                except Exception as exc:
                    failed(source, exc)
                    continue
                finish(result)
            drain()
            # An export failure must not leave a successful run status behind.
            with (output_dir / f"{run_id}.jsonl").open("w", encoding="utf-8") as file:
                for record in records:
                    file.write(json.dumps(record, ensure_ascii=False) + "\n")
        except BaseException as exc:
            session.rollback()
            # Control-flow signals (Ctrl+C, exit, a dashboard script stop) are not crawl errors.
            run.status = "failed" if isinstance(exc, Exception) else "interrupted"
            run.metrics = {
                **collection_metrics(source_metrics, sources),
                "failure_type": type(exc).__name__,
            }
            session.commit()
            raise
        crashed = any(stats.get("crashed") for stats in source_metrics.values())
        run.status = "partial" if crashed else "collected" if records else "empty"
        run.metrics = collection_metrics(source_metrics, sources)
        session.commit()
    if on_progress:
        on_progress(CollectionProgress("complete", "", len(sources), len(sources)))
    return run_id


def frontier_status(engine: Engine) -> Iterable[tuple[str, str, int]]:
    """(source_id, status, links) counts for the crawl-status command."""
    with Session(engine) as session:
        yield from session.execute(
            select(CrawlUrl.source_id, CrawlUrl.status, func.count())
            .group_by(CrawlUrl.source_id, CrawlUrl.status)
            .order_by(CrawlUrl.source_id, CrawlUrl.status)
        ).tuples()
