"""Session-only context and deterministic interpretation of explicit time references."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from bc02.pipeline.topic_profiles import StoryVersion
from bc02.pipeline.trends import week_start

DATE_TEXT = r"\d{4}-\d\d-\d\d|\d{1,2}/\d{1,2}/\d{4}"
REPORT_DATE = rf"(?:{DATE_TEXT}|\d{{1,2}}/\d{{1,2}})"
REPORT_WEEK = r"(?:tuần|kỳ|kì)(?: bắt đầu)?"
REPORT_DATES = re.compile(
    rf"\b{REPORT_WEEK} ({REPORT_DATE}"
    rf"(?:\s*(?:,|và|đến|tới)\s*(?:{REPORT_WEEK} )?{REPORT_DATE})*)\b"
)
RELATIVE_FOLLOW_UP = re.compile(r"(?:(?:thế|vậy) )?còn (?:tuần|kỳ|kì) trước(?: thì sao)?[?!. ]*")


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


FOLLOW_UP_PREFIX = re.compile(
    r"^(?:(?:thế|vậy) )?(?:còn|so với|thế thì|vậy thì)\b"
    r"|^(?:có )?(?:số liệu|thông tin|chi tiết) (?:cụ thể|chi tiết|rõ) hơn\b"
    r"|^có (?:thay đổi|diễn biến|tin) gì mới(?: hơn)?(?: chưa| không)?[?!. ]*$"
    r"|^(?:cụ thể hơn|chi tiết hơn|rõ hơn)\b"
)


def previous_question(question: str, history: str) -> str:
    """Read the latest user turn for a question that refers back to it."""
    if FOLLOW_UP_PREFIX.match(question.casefold().strip()):
        return next(
            (line[6:] for line in reversed(history.splitlines()) if line.startswith("user: ")), ""
        )
    return ""


def calendar_period(
    question: str, today: date, reference_week: str = ""
) -> tuple[str, tuple[str, ...]]:
    text = question.casefold()
    previous = re.search(r"\b(?:tuần|kỳ|kì) trước\b", text)
    current = re.search(r"\b(?:tuần|kỳ|kì) này\b", text)
    if previous and current:
        return "calendar", (week_start(today - timedelta(days=7)), week_start(today))
    if previous:
        anchor = date.fromisoformat(reference_week) if reference_week else today
        return "calendar", (week_start(anchor - timedelta(days=7)),)
    if current:
        if match := re.search(rf"\b(?:tuần|kỳ|kì) bắt đầu ({DATE_TEXT})\b", text):
            try:
                start = _parse_date(match[1])
            except ValueError:
                return "", ()
            return ("calendar", (start.isoformat(),)) if start.weekday() == 0 else ("", ())
        return "calendar", (week_start(today),)
    if match := re.search(r"\b(\d{1,2}) tuần (?:qua|gần đây|gần nhất)\b", text):
        return "calendar", tuple(
            week_start(today - timedelta(weeks=index)) for index in range(int(match[1]))
        )
    if re.search(r"\b(?:mới nhất|gần nhất|latest)\b", text):
        return "latest", ()
    return "", ()


def _parse_date(value: str) -> date:
    if "/" in value:
        return datetime.strptime(value, "%d/%m/%Y").date()
    return date.fromisoformat(value)


def explicit_report_weeks(
    question: str, today: date, available_weeks: Iterable[str]
) -> tuple[str, ...]:
    """Read Monday dates attached to report periods, with no expansion outside known weeks."""
    weeks: set[str] = set()
    for match in REPORT_DATES.finditer(question.casefold()):
        date_texts = re.findall(REPORT_DATE, match[1])
        full_dates = [value for value in date_texts if value.count("/") != 1]
        try:
            year = _parse_date(full_dates[-1]).year if full_dates else today.year
            dates = [
                _parse_date(f"{value}/{year}" if value.count("/") == 1 else value)
                for value in date_texts
            ]
        except ValueError:
            continue
        if any(value.weekday() != 0 for value in dates):
            continue
        selected = [value.isoformat() for value in dates]
        weeks.update(selected)
        if re.search(r"\b(?:đến|tới)\b", match[1]) and len(selected) == 2:
            start, end = selected
            weeks.update(week for week in available_weeks if start < week < end)
    return tuple(sorted(weeks))


def historical_cutoff(question: str, timezone: str) -> datetime | None:
    match = re.search(
        rf"(?:đã biết|tại thời điểm|tính đến).*?\b({DATE_TEXT})\b",
        question.casefold(),
    )
    if not match:
        return None
    try:
        value = _parse_date(match[1])
    except ValueError:
        return None
    return datetime.combine(value, time.max, ZoneInfo(timezone))


def comparison_date(question: str) -> date | None:
    match = re.search(
        rf"\b(?:tại mốc|tại thời điểm|tính đến|vào ngày)\s+({DATE_TEXT})\b",
        question.casefold(),
    )
    if not match:
        return None
    try:
        return _parse_date(match[1])
    except ValueError:
        return None
