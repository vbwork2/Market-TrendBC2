"""Count published stories per week and topic; label change only with enough history."""

from collections import Counter
from datetime import date
from typing import Any

from bc02.config import Configuration

NOT_ENOUGH = "Chưa đủ dữ liệu"
RISING = "Tăng"
FALLING = "Giảm"
STABLE = "Ổn định"


def week_start(value: date) -> str:
    return date.fromordinal(value.toordinal() - value.weekday()).isoformat()


def unique_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    # A rerun in the same week must not count one story twice.
    seen: set[tuple[str, str, str]] = set()
    result = []
    for row in rows:
        key = (str(row["domain_id"]), str(row["story_id"]), str(row["week"]))
        if key not in seen:
            seen.add(key)
            result.append(row)
    return result


def weekly_topic_counts(
    rows: list[dict[str, Any]], domain_id: str, config: Configuration
) -> dict[str, dict[str, int]]:
    """{topic label: {week: count}} with zeros for observed weeks, ready for a line chart."""
    labels = next(pack.topics for pack in config.domains if pack.domain_id == domain_id)
    scoped = [row for row in unique_rows(rows) if row["domain_id"] == domain_id]
    weeks = sorted({str(row["week"]) for row in scoped})
    counts = Counter((str(row["week"]), topic) for row in scoped for topic in row["topics"])
    return {
        label: {week: counts[(week, topic)] for week in weeks}
        for topic, label in labels.items()
        if any(counts[(week, topic)] for week in weeks)
    }


def topic_signals(rows: list[dict[str, Any]], config: Configuration) -> list[dict[str, Any]]:
    """Latest published week against the mean of the preceding baseline weeks, per topic."""
    settings = config.pipeline.trends
    result = []
    for pack in config.domains:
        scoped = [row for row in unique_rows(rows) if row["domain_id"] == pack.domain_id]
        weeks = sorted({str(row["week"]) for row in scoped})
        if not weeks:
            continue
        latest_week = weeks[-1]
        baseline_weeks = weeks[-1 - settings.baseline_weeks : -1]
        for topic, label in pack.topics.items():
            tagged = [row for row in scoped if topic in row["topics"]]
            if not tagged:
                continue
            per_week = Counter(str(row["week"]) for row in tagged)
            latest = per_week[latest_week]
            baseline = (
                sum(per_week[week] for week in baseline_weeks) / len(baseline_weeks)
                if baseline_weeks
                else 0.0
            )
            if len(weeks) < settings.min_observed_weeks:
                status = NOT_ENOUGH
            elif latest >= settings.min_stories_for_signal and (
                latest >= settings.rising_ratio * baseline
            ):
                status = RISING
            elif baseline > 0 and latest * settings.rising_ratio <= baseline:
                status = FALLING
            else:
                status = STABLE
            links = [
                str(url)
                for row in tagged
                if str(row["week"]) == latest_week
                for url in row["links"][:1]
            ][: settings.example_links]
            result.append(
                {
                    "domain_id": pack.domain_id,
                    "topic": topic,
                    "label": label,
                    "latest_week": latest_week,
                    "latest": latest,
                    "baseline": round(baseline, 2),
                    "observed_weeks": len(weeks),
                    "status": status,
                    "countries": dict(Counter(str(row["country"]) for row in tagged)),
                    "links": links,
                }
            )
    order = {RISING: 0, FALLING: 1, STABLE: 2, NOT_ENOUGH: 3}
    return sorted(result, key=lambda item: (order[item["status"]], -item["latest"]))
