"""Expose only published summaries; never select raw article text."""

from collections.abc import Iterable
from datetime import UTC, date, datetime
from typing import Any, cast
from urllib.parse import urlsplit
from uuid import uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import Engine, and_, func, select
from sqlalchemy.orm import Session

from bc02 import config as configuration
from bc02.db.models import (
    Article,
    CrawlRun,
    Domain,
    EnrichmentRun,
    Feedback,
    RawDocument,
    SourceRow,
    StoryDomain,
    Translation,
)
from bc02.pipeline.discourse import load_codebook
from bc02.pipeline.report import weekly_updates
from bc02.pipeline.translation import apply_translations
from bc02.pipeline.trends import week_start

PublicationRevision = tuple[int, str | None, datetime | None]
# These projections keep row unpacking typed across SQLAlchemy 2.0 and 2.1.
PublishedWeekRow = tuple[datetime, dict[str, bool] | None, str | None]
PublishedStoryRow = tuple[
    StoryDomain,
    datetime,
    dict[str, bool] | None,
    str | None,
    str | None,
    str | None,
    *tuple[Any, ...],
]
StoryTrailRow = tuple[str, datetime | None, str, str, str, str, str, dict[str, Any] | None]


def publication_revision(engine: Engine, demo: bool = False) -> PublicationRevision:
    """Read a small cache key that changes when processing or translation adds results."""
    translations = select(func.max(Translation.created_at)).scalar_subquery()
    with Session(engine) as session:
        row = session.execute(
            select(
                func.count(CrawlRun.id),
                func.max(CrawlRun.metrics["published_at"].as_string()),
                translations,
            ).where(CrawlRun.fixture == demo, CrawlRun.status.in_(("published", "held")))
        ).one()
        count, published_at, translated_at = cast(PublicationRevision, row)
    return count, published_at, translated_at


def published_weeks(
    engine: Engine, demo: bool, timezone: str, as_of: datetime | None = None
) -> set[tuple[str, str]]:
    """Read scope publication metadata, including snapshots with no story rows."""
    zone = ZoneInfo(timezone)
    known: set[tuple[str, str]] = set()
    with Session(engine) as session:
        runs = session.execute(
            select(
                CrawlRun.started_at,
                CrawlRun.metrics["publication"],
                CrawlRun.metrics["published_at"].as_string(),
            ).where(CrawlRun.fixture == demo, CrawlRun.status.in_(("published", "held")))
        )
        for started, publication, published_at in cast(Iterable[PublishedWeekRow], runs):
            if as_of is not None and (
                not published_at or datetime.fromisoformat(published_at) > as_of
            ):
                continue
            local = (started if started.tzinfo else started.replace(tzinfo=UTC)).astimezone(zone)
            known.update(
                (scope, week_start(local.date()))
                for scope, visible in (publication or {}).items()
                if visible
            )
    return known


def published_rows(
    engine: Engine,
    demo: bool,
    include_history: bool = False,
    translated: bool = True,
    *,
    evidence: bool = False,
    as_of: datetime | None = None,
    run_id: str | None = None,
) -> list[dict[str, Any]]:
    """Published snapshots; `translated` applies cached Vietnamese text and country names."""
    config = configuration.load_config()
    timezone = ZoneInfo(config.pipeline.timezone)
    with Session(engine) as session:
        query = (
            select(
                StoryDomain,
                CrawlRun.started_at,
                CrawlRun.metrics["publication"],
                CrawlRun.metrics["executed_at"].as_string(),
                CrawlRun.metrics["published_at"].as_string(),
                Domain.published_run_id,
            )
            .join(Domain, Domain.id == StoryDomain.domain_id)
            .join(CrawlRun, CrawlRun.id == StoryDomain.run_id)
            .where(CrawlRun.fixture == demo, CrawlRun.status.in_(("published", "held")))
            .order_by(StoryDomain.score.desc())
        )
        if not include_history:
            query = query.where(StoryDomain.run_id == Domain.published_run_id)
        if run_id is not None:
            query = query.where(StoryDomain.run_id == run_id)
        if evidence:
            query = query.add_columns(EnrichmentRun.result, EnrichmentRun.prompt_version).outerjoin(
                EnrichmentRun,
                and_(
                    EnrichmentRun.story_id == StoryDomain.story_id,
                    EnrichmentRun.domain_id == StoryDomain.domain_id,
                    EnrichmentRun.run_id == StoryDomain.run_id,
                    EnrichmentRun.valid.is_(True),
                ),
            )
        fields = (
            "story_id",
            "domain_id",
            "run_id",
            "dimension",
            "score",
            "relevance",
            "title",
            "summary",
            "country",
            "language",
            "tier",
            "flags",
            "links",
            "topics",
            "published_date",
            "collected_date",
            "independent_sources",
            "flag_reasons",
            "product_specs",
            "highlights",
            "contradictions",
            "selected",
        )
        result = []
        rows = cast(Iterable[PublishedStoryRow], session.execute(query))
        for (
            row,
            started,
            publication,
            executed_at,
            published_at,
            current,
            *details,
        ) in rows:
            if not (publication or {}).get(row.domain_id, False):
                continue
            if as_of is not None and (
                not published_at or datetime.fromisoformat(published_at) > as_of
            ):
                continue
            started = (started if started.tzinfo else started.replace(tzinfo=UTC)).astimezone(UTC)
            result.append(
                {
                    **{field: getattr(row, field) for field in fields},
                    "current": row.run_id == current,
                    "period_at": started.isoformat(),
                    "period_executed_at": executed_at or started.isoformat(),
                    "snapshot_published_at": published_at,
                    "fixture": demo,
                    "week": week_start(started.astimezone(timezone).date()),
                }
            )
            if details and details[0]:
                payload, prompt = details
                output = payload.get("output", payload)
                result[-1].update(
                    article_ids=payload.get("article_ids", []),
                    source_revision=payload.get("input_signature"),
                    evidence_version=prompt,
                    claims=[
                        {field: claim[field] for field in ("field", "text", "source_url")}
                        for claim in output.get("claims", [])
                        if output.get("verified") and claim.get("source_url") in row.links
                    ],
                    facts=[
                        {
                            field: fact[field]
                            for field in ("kind", "entity", "value", "unit", "as_of")
                        }
                        for fact in output.get("facts", [])
                        if output.get("verified")
                    ],
                )
        if translated:
            apply_translations(result, session, config)
        return result


def story_trails(engine: Engine, rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Per published story version: its source articles, oldest first, as metadata only.

    Only URLs listed in the published snapshot are returned, so articles that joined the story
    later or were never published do not leak into the reader view. Keys are run:story.
    """
    codebook = load_codebook()
    story_ids = {str(row["story_id"]) for row in rows}
    if not story_ids:
        return {}
    with Session(engine) as session:
        found = session.execute(
            select(
                Article.story_id,
                Article.published_at,
                Article.language,
                RawDocument.canonical_url,
                SourceRow.id,
                SourceRow.name,
                SourceRow.stream,
                SourceRow.config,
            )
            .join(RawDocument, RawDocument.id == Article.id)
            .join(SourceRow, SourceRow.id == RawDocument.source_id)
            .where(Article.story_id.in_(story_ids))
        ).all()
    by_url: dict[str, dict[str, Any]] = {}
    for story_id, published, language, url, source_id, name, stream, settings in cast(
        Iterable[StoryTrailRow], found
    ):
        group = str((settings or {}).get("group", ""))
        if published is not None and published.tzinfo is None:
            published = published.replace(tzinfo=UTC)
        by_url[f"{story_id}|{url}"] = {
            "url": url,
            "host": (urlsplit(url).hostname or "").removeprefix("www."),
            "source": name,
            "stream": stream,
            "role": codebook.role_of(source_id, group),
            "language": language,
            "published_at": published.isoformat() if published else None,
        }
    trails = {}
    for row in rows:
        steps = [
            step
            for url in row["links"]
            if (step := by_url.get(f"{row['story_id']}|{url}")) is not None
        ]
        steps.sort(key=lambda step: (step["published_at"] is None, step["published_at"] or ""))
        trails[f"{row['run_id']}:{row['story_id']}"] = steps
    return trails


def with_trails(engine: Engine, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Attach each story version's source order in place and return the same rows."""
    trails = story_trails(engine, rows)
    for row in rows:
        row["trail"] = trails.get(f"{row['run_id']}:{row['story_id']}", [])
    return rows


def period_status(engine: Engine, demo: bool, today: date | None = None) -> list[dict[str, Any]]:
    """Per scope: outcome of the latest batch, no-news notice and weekly update KPI (BRD 2.2)."""
    timezone = ZoneInfo(configuration.load_config().pipeline.timezone)

    def run_date(run: CrawlRun) -> date:
        started = run.started_at
        return (
            (started if started.tzinfo else started.replace(tzinfo=UTC)).astimezone(timezone).date()
        )

    with Session(engine) as session:
        runs = list(
            session.scalars(
                select(CrawlRun)
                .where(CrawlRun.fixture == demo, CrawlRun.status.in_(("published", "held")))
                .order_by(CrawlRun.started_at)
            )
        )
        domains = [(domain.id, domain.name) for domain in session.scalars(select(Domain))]
    result = []
    for domain_id, name in domains:
        outcomes = []
        for run in runs:
            publication = run.metrics.get("publication", {})
            if domain_id not in publication:
                continue
            checks = {
                check["id"]: check["passed"]
                for check in run.metrics.get("gate", {}).get(domain_id, [])
            }
            # No relevant story and no LLM failure: a quiet week, not a broken batch.
            quiet = (
                not publication[domain_id]
                and checks.get("stories") is False
                and not run.metrics.get("llm_errors", 0)
            )
            outcomes.append((run, bool(publication[domain_id]), quiet))
        if not outcomes:
            continue
        latest, published, quiet = outcomes[-1]
        shown = next((run for run, ok, _ in reversed(outcomes) if ok), None)
        covered, total = weekly_updates(
            ((run_date(run), ok or no_news) for run, ok, no_news in outcomes),
            today or datetime.now(timezone).date(),
        )
        result.append(
            {
                "domain_id": domain_id,
                "name": name,
                "latest_at": latest.started_at,
                "latest_week": week_start(run_date(latest)),
                "published": published,
                "no_news": quiet,
                "shown_at": shown.started_at if shown else None,
                "shown_week": week_start(run_date(shown)) if shown else None,
                "covered_weeks": covered,
                "total_weeks": total,
            }
        )
    return result


def save_feedback(engine: Engine, row: dict[str, Any], value: str, sender: str) -> None:
    if value not in {"useful", "not_useful", "selected"}:
        raise ValueError("Invalid feedback value")
    with Session(engine) as session:
        key = (str(row["story_id"]), str(row["domain_id"]), str(row["run_id"]))
        snapshot = session.get(StoryDomain, key)
        run = session.get(CrawlRun, key[2])
        if snapshot is None or run is None or not run.metrics.get("publication", {}).get(key[1]):
            raise ValueError("Feedback requires a published story")
        session.add(
            Feedback(
                id=str(uuid4()),
                story_id=key[0],
                domain_id=key[1],
                run_id=key[2],
                value=value,
                sender=sender,
            )
        )
        session.commit()
