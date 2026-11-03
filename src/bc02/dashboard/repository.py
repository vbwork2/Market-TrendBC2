"""Expose only published summaries; never select raw article text."""

from typing import Any
from uuid import uuid4

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.db.models import CrawlRun, Domain, Feedback, StoryDomain
from bc02.pipeline.trends import week_start


def published_rows(
    engine: Engine, demo: bool, include_history: bool = False
) -> list[dict[str, Any]]:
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
