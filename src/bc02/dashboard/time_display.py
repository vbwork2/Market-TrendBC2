"""Display dates and timestamps in the configured dashboard timezone."""

from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

from pandas import DataFrame, to_datetime  # type: ignore[import-untyped]
from pandas.io.formats.style import Styler  # type: ignore[import-untyped]

DATETIME_COLUMN_FORMAT = "DD/MM/YYYY HH:mm:ss"
_DATE_FORMAT = "%d/%m/%Y"
_DATETIME_FORMAT = "%d/%m/%Y %H:%M:%S"


def local_time(value: datetime, timezone: str) -> datetime:
    # SQLite returns naive UTC timestamps; PostgreSQL preserves timezone information.
    return (value if value.tzinfo else value.replace(tzinfo=UTC)).astimezone(ZoneInfo(timezone))


def _parse_time(value: str) -> date | datetime | None:
    try:
        return date.fromisoformat(value)
    except ValueError:
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None


def display_time(value: date | datetime | str, timezone: str) -> str:
    parsed = _parse_time(value) if isinstance(value, str) else value
    if isinstance(parsed, datetime):
        return local_time(parsed, timezone).strftime(_DATETIME_FORMAT)
    return parsed.strftime(_DATE_FORMAT) if parsed is not None else str(value)


def period_label(value: datetime | str, timezone: str) -> str:
    return f"Kỳ {display_time(value, timezone)}"


def period_labels(periods: Mapping[str, datetime | str], timezone: str) -> dict[str, str]:
    """Label periods in chronological order, numbering repeated display timestamps."""
    labels = {run_id: period_label(value, timezone) for run_id, value in periods.items()}
    counts = Counter(labels.values())
    editions: Counter[str] = Counter()
    for run_id, label in labels.items():
        if counts[label] > 1:
            editions[label] += 1
            labels[run_id] = f"{label} · Bản {editions[label]}"
    return labels


def _publication_time(value: date | datetime | None, timezone: str) -> datetime | None:
    if isinstance(value, datetime):
        return local_time(value, timezone)
    if value is not None:
        return datetime.combine(value, time.min, ZoneInfo(timezone))
    return None


def publication_sort_key(value: str, timezone: str) -> tuple[bool, datetime | None]:
    timestamp = _publication_time(_parse_time(value), timezone)
    return timestamp is not None, timestamp


def publication_table(rows: Sequence[Mapping[str, object]], timezone: str) -> Styler:
    """Sort by real timestamps in the grid while displaying each source's date precision."""
    frame = DataFrame(rows)
    column = "Ngày đăng"
    original = frame[column]
    parsed = [_parse_time(value) for value in original]
    frame[column] = to_datetime(
        [_publication_time(value, timezone) for value in parsed], utc=True
    ).tz_convert(timezone)
    style = frame.style.format("{:" + _DATETIME_FORMAT + "}", subset=[column], na_rep="")
    date_only = [index for index, value in enumerate(parsed) if type(value) is date]
    if date_only:
        style.format("{:" + _DATE_FORMAT + "}", subset=(date_only, [column]))
    missing = original.iloc[[index for index, value in enumerate(parsed) if value is None]]
    for label, cells in missing.groupby(missing):
        style.format(subset=(cells.index, [column]), na_rep=label)
    return style
