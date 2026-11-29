"""E5 dataset from dashboard feedback on published stories (implicit human labels).

Each published period x scope becomes one ranked list: the stories the dashboard showed, with
R/F/S/P frozen at the time that period was ranked. Feedback maps to the E5 reading-priority
scale: "Chọn dùng" 3, "Hữu ích" 2, "Không hữu ích" 0. Several reviewers on one story give the
median, rounded down. Stories nobody rated are left out, never graded 0 (Büttcher et al. 2007).

Feedback is position-biased: stories shown first get more clicks (Wang et al. 2012, P14). The
items are marked label_origin "feedback" and stay descriptive until that bias is handled, so a
result is never eligible for a runtime weight change on its own (D3). Reviewer names are not
exported.
"""

import argparse
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import median_low
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.config import Configuration, load_config
from bc02.db.models import CrawlRun, Feedback, StoryDomain
from bc02.pipeline.processing import ranking_features
from bc02.pipeline.ranking_evaluation import RankingItem

GRADES = {"selected": 3, "useful": 2, "not_useful": 0}


def parse_published(value: str, zone: ZoneInfo) -> datetime | None:
    try:
        return datetime.combine(date.fromisoformat(value[:10]), datetime.min.time(), zone)
    except ValueError:
        return None


def feedback_items(
    engine: Engine, config: Configuration, include_fixture: bool = False
) -> tuple[list[RankingItem], dict[str, Any]]:
    zone = ZoneInfo(config.pipeline.timezone)
    packs = {pack.domain_id: pack for pack in config.domains if pack.status == "active"}
    votes: dict[tuple[str, str, str], list[int]] = defaultdict(list)
    summary: Counter[str] = Counter()
    with Session(engine) as session:
        for row in session.scalars(select(Feedback)):
            if row.value in GRADES:
                votes[row.story_id, row.domain_id, row.run_id].append(GRADES[row.value])
                summary[row.value] += 1
        items: list[RankingItem] = []
        weeks_seen: dict[str, date] = {}
        for (story_id, scope, run_id), grades in sorted(votes.items()):
            run = session.get(CrawlRun, run_id)
            snapshot = session.get(StoryDomain, (story_id, scope, run_id))
            if run is None or snapshot is None or scope not in packs:
                summary["skipped_missing_snapshot"] += 1
                continue
            if run.fixture and not include_fixture:
                summary["skipped_fixture"] += 1
                continue
            started = run.started_at
            if started.tzinfo is None:
                started = started.replace(tzinfo=ZoneInfo("UTC"))
            local = started.astimezone(zone)
            week = local.date() - timedelta(days=local.weekday())
            # The runner keeps one week per event; a story re-shown later keeps its first week.
            if weeks_seen.setdefault(story_id, week) != week:
                summary["skipped_repeat_week"] += 1
                continue
            r, f, s, p = ranking_features(
                snapshot.relevance,
                parse_published(snapshot.published_date, zone),
                snapshot.independent_sources,
                snapshot.tier,
                list(snapshot.flags),
                packs[scope],
                config,
                local,
            )
            items.append(
                RankingItem(
                    week=week,
                    scope=scope,
                    event_id=story_id,
                    relevance=r,
                    freshness=f,
                    sources=s,
                    penalty=p,
                    grade=median_low(grades),
                    label_origin="feedback",
                )
            )
    lists = Counter(f"{item.week.isoformat()} {item.scope}" for item in items)
    return items, {
        "feedback": dict(summary),
        "items": len(items),
        "items_per_list": dict(sorted(lists.items())),
        "grade_distribution": dict(sorted(Counter(item.grade for item in items).items())),
        "note": "Implicit, position-biased feedback; descriptive until bias is handled (D3).",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/evaluation/feedback/items.jsonl"))
    args = parser.parse_args()
    from bc02.db.session import database_url
    from bc02.environment import load_environment
    from bc02.pipeline.eda import readonly_engine

    load_environment()
    engine = readonly_engine(database_url())
    try:
        items, summary = feedback_items(engine, load_config())
    finally:
        engine.dispose()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "".join(item.model_dump_json() + "\n" for item in items), encoding="utf-8"
    )
    print(json.dumps({"output": str(args.output.resolve()), **summary}, ensure_ascii=False))


if __name__ == "__main__":
    main()
