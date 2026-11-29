"""Structured follow-ups and published evidence kept only in the open conversation."""

import re
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any, Literal

from bc02.adapters.clients import MISSING
from bc02.chat.context import RELATIVE_FOLLOW_UP, ChatContext
from bc02.chat.guard import mask_pii
from bc02.pipeline.insights import numeric, plain
from bc02.pipeline.topic_profiles import story_version
from bc02.pipeline.trends import week_range

if TYPE_CHECKING:
    from bc02.chat.plan import PlanPart
    from bc02.chat.visuals import VisualSpec as PublishedVisual
    from bc02.chat.visuals import VisualView

FollowUp = Literal["none", "change_period", "change_filter", "add_part", "change_format"]
Format = Literal["text", "table", "chart", "diagram"]
CONTINUATION = re.compile(
    r"^(?:(?:thế|vậy) )?(?:còn|riêng|thêm|đổi|chuyển|tra lại|so với)\b"
    r"|^(?:có )?(?:số liệu|thông tin|chi tiết) (?:cụ thể|chi tiết|rõ) hơn\b"
)
PERIOD = re.compile(r"\b(?:tuần|kỳ|kì|mới nhất|gần nhất)\b")
FORMAT_ONLY = re.compile(
    r"(?:(?:hãy|vui lòng) )?(?:vẽ|chuyển|đổi|trình bày|hiển thị|lập)"
    r"(?: lại)?(?: kết quả| số liệu| dữ liệu| câu trả lời| phần trên)?"
    r"(?: (?:thành|sang|dạng|bằng))?(?: (?:biểu đồ(?: (?:cột|đường))?|sơ đồ|bảng))"
    r"(?: (?:đi|nhé))?[?!. ]*"
)


@dataclass(frozen=True)
class Ambiguity:
    field: str
    options: tuple[str, ...]
    changes_result: bool


@dataclass(frozen=True)
class TurnPlan:
    follow_up: FollowUp = "none"
    format: Format = "text"
    parts: tuple["PlanPart", ...] = ()
    ambiguities: tuple[Ambiguity, ...] = ()
    visual_view: "VisualView" = "chart"


@dataclass(frozen=True)
class VerifiedRecord:
    version: tuple[str, str, str]
    source_number: int
    entity: str
    country: str
    week: str
    value: str
    unit: str
    kind: str
    as_of: str


@dataclass(frozen=True)
class VisualSpec:
    """A table or a simple value chart backed by records from the previous answer."""

    kind: Literal["table", "value_bar"]
    rows: tuple[VerifiedRecord, ...]
    unit: str = ""


@dataclass(frozen=True)
class TurnState:
    context: ChatContext
    plan: TurnPlan
    question: str
    records: tuple[VerifiedRecord, ...] = ()
    sources: tuple[dict[str, Any], ...] = ()
    visual: VisualSpec | None = None
    visuals: tuple["PublishedVisual", ...] = ()


def follow_up(question: str, previous: TurnState | None) -> TurnPlan:
    if previous is None:
        return TurnPlan()
    text = question.casefold()
    if FORMAT_ONLY.fullmatch(text):
        target: Format = "table" if "bảng" in text else "diagram" if "sơ đồ" in text else "chart"
        view: VisualView = (
            "table" if target == "table" else "diagram" if target == "diagram" else "chart"
        )
        if "biểu đồ cột" in text:
            view = "bar"
        elif "biểu đồ đường" in text:
            view = "line"
        return TurnPlan("change_format", target, previous.plan.parts, visual_view=view)
    if not CONTINUATION.match(text):
        return TurnPlan()
    if RELATIVE_FOLLOW_UP.fullmatch(text) and len(previous.context.weeks) > 1:
        options = tuple(
            f"Còn kỳ {date.fromisoformat(week) - timedelta(days=7):%d/%m/%Y} thì sao?"
            for week in previous.context.weeks[:4]
        )
        return TurnPlan("change_period", ambiguities=(Ambiguity("week", options, True),))
    if PERIOD.search(text):
        return TurnPlan("change_period")
    return TurnPlan("add_part" if text.startswith("thêm ") else "change_filter")


def cited_records(
    rows: Sequence[dict[str, Any]],
    sources: Sequence[dict[str, Any]],
    question: str,
    kinds: set[str] | None = None,
) -> tuple[VerifiedRecord, ...]:
    """Keep typed values from cited versions, with the displayed citation number."""
    by_version = {story_version(row): row for row in rows}
    records = []
    for source in sources:
        for key in [source.get("story"), *source.get("related_stories", [])]:
            if not key or (row := by_version.get(tuple(key))) is None:
                continue
            for fact in row.get("facts", []):
                if kinds is not None and fact["kind"] not in kinds:
                    continue
                records.append(
                    VerifiedRecord(
                        story_version(row),
                        source["n"],
                        mask_pii(fact["entity"]),
                        row["country"],
                        row["week"],
                        fact["value"],
                        fact["unit"],
                        fact["kind"],
                        fact["as_of"] or "",
                    )
                )
    # A named entity limits the reusable values to that entity when it can be identified.
    query = plain(question)
    named = {item.entity for item in records if plain(item.entity) in query}
    selected: dict[tuple[tuple[str, str, str], str, str, str, str, str], VerifiedRecord] = {}
    for item in records:
        if (not named or item.entity in named) and item.value not in {"", MISSING}:
            selected.setdefault(
                (item.version, item.entity, item.kind, item.value, item.unit, item.as_of), item
            )
    return tuple(selected.values())


def cited_counts(
    rows: Sequence[dict[str, Any]], sources: Sequence[dict[str, Any]]
) -> tuple[VerifiedRecord, ...]:
    """Reuse a complete, cited single-week count, deriving each country from its rows."""
    by_version = {story_version(row): row for row in rows}
    result = []
    for source in sources:
        count = re.search(r"\b(\d+) tin đã xuất bản", source.get("text", ""))
        if not count or source.get("kind") != "fact":
            continue
        versions = {tuple(key) for key in source.get("related_stories", [])}
        if not versions <= by_version.keys() or len(versions) != int(count[1]):
            continue
        counted = [by_version[key] for key in sorted(versions)]
        if len({(row["domain_id"], row["week"]) for row in counted}) != 1:
            continue
        grouped = defaultdict(list)
        for row in counted:
            grouped[row["country"]].append(row)
        for country, group in sorted(grouped.items()):
            result.append(
                VerifiedRecord(
                    story_version(group[0]),
                    source["n"],
                    "Số tin",
                    country,
                    group[0]["week"],
                    str(len(group)),
                    "tin",
                    "story_count",
                    "",
                )
            )
    return tuple(dict.fromkeys(result))


def visual_for(records: tuple[VerifiedRecord, ...], target: Format) -> VisualSpec:
    units = {row.unit for row in records}
    if (
        target == "chart"
        and 2 <= len(records) <= 7
        and len(units) == 1
        and not units.intersection({MISSING, ""})
        and len({row.kind for row in records}) == 1
        and len(
            {(row.entity, row.country, row.week, row.as_of, row.source_number) for row in records}
        )
        == len(records)
        and len({row.version[0] for row in records}) == 1
    ):
        if all(numeric(row.value) is not None for row in records):
            return VisualSpec("value_bar", records, next(iter(units)))
    return VisualSpec("table", records)


def fact_table(records: Sequence[VerifiedRecord]) -> str:
    def cell(value: str) -> str:
        text = " ".join(value.split()).replace("|", "/")
        return re.sub(r"([\\`*\[\]<>_])", r"\\\1", text) or MISSING

    lines = [
        "| Thực thể | Quốc gia | Kỳ | Giá trị | Đơn vị | Áp dụng | Nguồn |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in records:
        fields = [row.entity, row.country, week_range(row.week), row.value, row.unit, row.as_of]
        lines.append("| " + " | ".join(map(cell, fields)) + f" | [{row.source_number}] |")
    return "\n".join(lines)
