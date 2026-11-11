"""Expose only published summaries; never select raw article text."""

from datetime import date
from typing import Any
from uuid import uuid4

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02 import config as configuration
from bc02.db.models import CrawlRun, Domain, Feedback, StoryDomain
from bc02.pipeline.report import weekly_updates
from bc02.pipeline.translation import apply_translations
from bc02.pipeline.trends import week_start


def published_rows(
    engine: Engine, demo: bool, include_history: bool = False, translated: bool = True
) -> list[dict[str, Any]]:
    """Published snapshots; `translated` applies cached Vietnamese text and country names."""
    with Session(engine) as session:
        rows = session.execute(
            select(StoryDomain, CrawlRun, Domain.published_run_id)
            .join(Domain, Domain.id == StoryDomain.domain_id)
            .join(CrawlRun, CrawlRun.id == StoryDomain.run_id)
            .where(CrawlRun.fixture == demo)
            .order_by(StoryDomain.score.desc())
        )
        fields = (
            "story_id",
            "domain_id",
            "run_id",
            "dimension",
            "score",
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
        for row, run, current in rows:
            if not run.metrics.get("publication", {}).get(row.domain_id, False):
                continue
            if not include_history and row.run_id != current:
                continue
            result.append(
                {
                    **{field: getattr(row, field) for field in fields},
                    "current": row.run_id == current,
                    "week": week_start(run.started_at.date()),
                }
            )
        if translated:
            # Read through the module so tests that replace load_config are respected.
            aliases = configuration.load_config().pipeline.country_aliases
            apply_translations(result, session, aliases)
        return result


def period_status(engine: Engine, demo: bool, today: date | None = None) -> list[dict[str, Any]]:
    """Per scope: outcome of the latest batch, no-news notice and weekly update KPI (BRD 2.2)."""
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
            ((run.started_at.date(), ok or no_news) for run, ok, no_news in outcomes),
            today or date.today(),
        )
        result.append(
            {
                "domain_id": domain_id,
                "name": name,
                "latest_week": week_start(latest.started_at.date()),
                "published": published,
                "no_news": quiet,
                "shown_week": week_start(shown.started_at.date()) if shown else None,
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
