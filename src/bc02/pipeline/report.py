"""Period summaries the BRD asks for: Sheet 2 per stream and the weekly update KPI (2.2)."""

from collections.abc import Iterable
from datetime import date
from typing import Any

from bc02.pipeline.trends import week_start

# Collection reasons for dropping an item. Fixture runs report one `rejected` count instead,
# which lands in `other` so it never mixes with the stream total of the same name.
REJECT_REASONS = ("too_old", "off_topic", "too_short", "failed")


def stream_totals(
    sources: dict[str, dict[str, Any]], streams: Iterable[str] = ()
) -> dict[str, dict[str, Any]]:
    """Collected, rejected and kept items per collection stream, with the rejection rate."""
    keys = (
        "sources",
        "errors",
        "collected",
        "rejected",
        "kept",
        "over_budget",
        "other",
        *REJECT_REASONS,
    )
    totals: dict[str, dict[str, Any]] = {stream: dict.fromkeys(keys, 0) for stream in streams}
    for stats in sources.values():
        item = totals.setdefault(str(stats.get("stream", "")), dict.fromkeys(keys, 0))
        collected = int(stats.get("discovered", 0))
        kept = int(stats.get("new", 0)) + int(stats.get("duplicates", 0))
        item["sources"] += 1
        item["errors"] += bool(stats.get("error"))
        item["collected"] += collected
        item["kept"] += kept
        item["rejected"] += collected - kept
        # Topical items left unfetched once the per-source budget ran out.
        item["over_budget"] += int(stats.get("topic_candidates", 0)) - int(
            stats.get("fetch_attempts", 0)
        )
        item["other"] += int(stats.get("rejected", 0))
        for reason in REJECT_REASONS:
            item[reason] += int(stats.get(reason, 0))
    for item in totals.values():
        item["rejected_rate"] = (
            round(100 * item["rejected"] / item["collected"], 1) if item["collected"] else 0.0
        )
    return totals


def weekly_updates(outcomes: Iterable[tuple[date, bool]], today: date) -> tuple[int, int]:
    """(weeks with a published period or a no-news notice, weeks since the first batch)."""
    values = list(outcomes)
    if not values:
        return 0, 0
    first = date.fromisoformat(week_start(min(day for day, _ in values)))
    current = date.fromisoformat(week_start(today))
    covered = {week_start(day) for day, updated in values if updated}
    return len(covered), (current - first).days // 7 + 1
