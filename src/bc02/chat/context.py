"""Session-only context and deterministic interpretation of explicit time references."""

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from bc02.pipeline.topic_profiles import StoryVersion
from bc02.pipeline.trends import week_start


@dataclass(frozen=True)
class ChatContext:
    topic_id: str = ""
    domains: tuple[str, ...] = ()
    countries: tuple[str, ...] = ()
    start: date | None = None
    end: date | None = None
    snapshots: tuple[tuple[str, str], ...] = ()
    entity: StoryVersion | None = None
    weeks: tuple[str, ...] = ()
    as_of: datetime | None = None


def calendar_period(question: str, today: date) -> tuple[str, tuple[str, ...]]:
    text = question.casefold()
    if re.search(r"\b(?:tuần|kỳ|kì) trước\b", text) and re.search(r"\b(?:tuần|kỳ|kì) này\b", text):
        return "calendar", (week_start(today - timedelta(days=7)), week_start(today))
    if re.search(r"\b(?:tuần|kỳ|kì) trước\b", text):
        return "calendar", (week_start(today - timedelta(days=7)),)
    if re.search(r"\b(?:tuần|kỳ|kì) này\b", text):
        return "calendar", (week_start(today),)
    if match := re.search(r"\b(\d{1,2}) tuần (?:qua|gần đây|gần nhất)\b", text):
        return "calendar", tuple(
            week_start(today - timedelta(weeks=index)) for index in range(int(match[1]))
        )
    if re.search(r"\b(?:mới nhất|gần nhất|latest)\b", text):
        return "latest", ()
    return "", ()


def historical_cutoff(question: str, timezone: str) -> datetime | None:
    match = re.search(
        r"(?:đã biết|tại thời điểm|tính đến).*?\b(\d{4}-\d\d-\d\d|\d{1,2}/\d{1,2}/\d{4})\b",
        question.casefold(),
    )
    if not match:
        return None
    try:
        value = (
            datetime.strptime(match[1], "%d/%m/%Y").date()
            if "/" in match[1]
            else date.fromisoformat(match[1])
        )
    except ValueError:
        return None
    return datetime.combine(value, time.max, ZoneInfo(timezone))
