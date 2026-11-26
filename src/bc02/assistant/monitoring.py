"""Deterministic monitoring intelligence: novelty detection, event grouping, and summaries.

Shared by conversational tracking updates (chat/commands.py) and absence digests
(assistant/digest.py). Runs purely over published snapshots with zero LLM calls:
- Distinguishes truly new developments, new figures from new sources, non-numeric policy
  updates from new sources, and new source conflicts from repeated coverage.
- Groups closely related published reports covering the same market development.
- Formats concise, value-oriented Vietnamese explanations with citations and caveats.
"""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from bc02.chat.render import format_fact_phrase, join_natural_vi, local_dates
from bc02.pipeline.entities import EntityCatalog
from bc02.pipeline.insights import MISSING, plain
from bc02.pipeline.trends import snapshot_key, week_range

Row = dict[str, Any]
ChangeKind = Literal["new_story", "new_figure", "policy_update", "new_conflict"]

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
WORD = re.compile(r"[a-z0-9]{2,}")
STOPWORDS = frozenset(
    {
        "cua",
        "cho",
        "tai",
        "voi",
        "cac",
        "nhung",
        "mot",
        "trong",
        "theo",
        "tu",
        "den",
        "ve",
        "va",
        "hay",
        "hoac",
        "khi",
        "sau",
        "moi",
        "thong",
        "bao",
        "cong",
        "tin",
        "dich",
        "vu",
    }
)


@dataclass(frozen=True)
class ChangeEvent:
    """One verified novel or changed published story compared with earlier snapshots."""

    row: Row
    kind: ChangeKind
    note: str
    key_facts: tuple[str, ...] = ()
    entities: tuple[str, ...] = ()


@dataclass(frozen=True)
class Development:
    """One or more closely related change events consolidated into a single development."""

    primary: ChangeEvent
    related: tuple[ChangeEvent, ...] = ()

    @property
    def all_events(self) -> tuple[ChangeEvent, ...]:
        return (self.primary, *self.related)

    @property
    def count(self) -> int:
        return 1 + len(self.related)


def _digits(texts: Sequence[str]) -> set[str]:
    return {re.sub(r"[.,]", "", number) for text in texts for number in NUMBER.findall(text)}


def _figure(fact: Row) -> str:
    value, unit = str(fact["value"]), str(fact["unit"])
    if unit and unit != MISSING and unit.casefold() not in value.casefold():
        value += f" {unit}"
    return f"{fact['entity']}: {value}"


def _story_entities(row: Row, catalog: EntityCatalog | None = None) -> tuple[str, ...]:
    names: list[str] = []
    country = str(row.get("country", ""))
    for fact in row.get("facts", ()):
        raw = str(fact.get("entity", "")).strip()
        if not raw or raw == MISSING:
            continue
        if catalog is not None and catalog.is_excluded(raw):
            continue
        if catalog is not None and (entity := catalog.canonical(raw, country)):
            names.append(entity.name)
        else:
            names.append(raw)
    return tuple(dict.fromkeys(names))


def _story_key_facts(row: Row, limit: int = 2) -> tuple[str, ...]:
    phrases: list[str] = []
    for fact in row.get("facts", ()):
        if str(fact.get("value", "")) in {"", MISSING}:
            continue
        phrases.append(format_fact_phrase(fact))
        if len(phrases) >= limit:
            break
    return tuple(phrases)


def _non_numeric_policy_signatures(row: Row) -> set[tuple[str, str]]:
    """Non-numeric policy values and explicit effective dates for detecting non-numeric updates."""
    sigs: set[tuple[str, str]] = set()
    for fact in row.get("facts", ()):
        kind = str(fact.get("kind", ""))
        value = str(fact.get("value", "")).strip()
        as_of = str(fact.get("as_of", "")).strip()
        if kind == "policy" and value and value != MISSING and not NUMBER.search(value):
            sigs.add(("policy_text", plain(value)))
        if as_of and as_of != MISSING:
            sigs.add(("as_of", local_dates(as_of)))
    return sigs


def detect_changes(
    rows: Sequence[Row], catalog: EntityCatalog | None = None
) -> tuple[list[ChangeEvent], int]:
    """Identify genuinely new or changed current stories vs repeated coverage.

    A later run can rewrite summaries or re-label entities without new information. An older
    story therefore counts as changed only when it gained a new source link and brings:
    1. A figure whose digits were absent from earlier published versions, OR
    2. A new contradiction between sources, OR
    3. A new non-numeric policy value or new effective date (as_of).
    """
    links: dict[tuple[str, str], set[str]] = {}
    numbers: dict[tuple[str, str], set[str]] = {}
    policy_sigs: dict[tuple[str, str], set[tuple[str, str]]] = {}
    conflict_counts: dict[tuple[str, str], int] = {}

    for row in sorted(rows, key=snapshot_key):
        if row["current"]:
            continue
        key = str(row["domain_id"]), str(row["story_id"])
        links.setdefault(key, set()).update(row["links"])
        numbers.setdefault(key, set()).update(
            _digits(
                [
                    str(row["title"]),
                    str(row["summary"]),
                    *(str(fact["value"]) for fact in row.get("facts", ())),
                ]
            )
        )
        policy_sigs.setdefault(key, set()).update(_non_numeric_policy_signatures(row))
        conflict_counts[key] = max(conflict_counts.get(key, 0), len(row.get("contradictions", ())))

    events: list[ChangeEvent] = []
    repeats = 0
    for row in (r for r in rows if r["current"]):
        key = str(row["domain_id"]), str(row["story_id"])
        key_facts = _story_key_facts(row)
        entities = _story_entities(row, catalog)
        if key not in links:
            events.append(ChangeEvent(row, "new_story", "Tin mới", key_facts, entities))
            continue
        new_links = set(row["links"]) - links[key]
        if not new_links:
            repeats += 1
            continue
        added_nums = [
            fact for fact in row.get("facts", ()) if _digits([str(fact["value"])]) - numbers[key]
        ]
        if added_nums:
            shown = "; ".join(_figure(fact) for fact in added_nums[:2])
            events.append(
                ChangeEvent(
                    row,
                    "new_figure",
                    f"Thêm nguồn kèm số liệu chưa nêu trước đó: {shown}",
                    tuple(format_fact_phrase(f) for f in added_nums[:2]),
                    entities,
                )
            )
            continue
        if len(row.get("contradictions", ())) > conflict_counts.get(key, 0):
            fields = [
                str(c.get("field", "")) for c in row.get("contradictions", ()) if c.get("field")
            ]
            detail = f" về {join_natural_vi(fields[:2])}" if fields else ""
            events.append(
                ChangeEvent(
                    row,
                    "new_conflict",
                    f"Nguồn mới làm phát sinh chênh lệch số liệu{detail} (Cần kiểm tra)",
                    key_facts,
                    entities,
                )
            )
            continue
        added_policy = _non_numeric_policy_signatures(row) - policy_sigs.get(key, set())
        if added_policy:
            details = [val for _, val in sorted(added_policy)[:2]]
            events.append(
                ChangeEvent(
                    row,
                    "policy_update",
                    f"Nguồn mới bổ sung mốc/quy định chưa nêu trước đó: {', '.join(details)}",
                    key_facts,
                    entities,
                )
            )
            continue
        repeats += 1
    return events, repeats


def _title_tokens(row: Row) -> set[str]:
    return {
        word for word in WORD.findall(plain(str(row.get("title", "")))) if word not in STOPWORDS
    }


def _same_development(left: ChangeEvent, right: ChangeEvent, catalog: EntityCatalog | None) -> bool:
    if (
        left.row["domain_id"] != right.row["domain_id"]
        or left.row["country"] != right.row["country"]
    ):
        return False
    if set(left.row.get("links", ())) & set(right.row.get("links", ())):
        return True
    left_entities = {
        plain(name) for name in _story_entities(left.row, catalog) if len(plain(name)) >= 4
    }
    right_entities = {
        plain(name) for name in _story_entities(right.row, catalog) if len(plain(name)) >= 4
    }
    if not (left_entities & right_entities):
        return False
    left_words = _title_tokens(left.row)
    right_words = _title_tokens(right.row)
    if not left_words or not right_words:
        return False
    jaccard = len(left_words & right_words) / len(left_words | right_words)
    return jaccard >= 0.4


def group_developments(
    events: Sequence[ChangeEvent], catalog: EntityCatalog | None = None
) -> list[Development]:
    """Cluster closely related change events into meaningful developments."""
    priority = {"new_conflict": 0, "new_figure": 1, "policy_update": 2, "new_story": 3}
    ordered = sorted(
        events,
        key=lambda ev: (priority[ev.kind], -float(ev.row.get("score", 0))),
    )
    clusters: list[list[ChangeEvent]] = []
    for event in ordered:
        placed = False
        for cluster in clusters:
            if _same_development(cluster[0], event, catalog):
                cluster.append(event)
                placed = True
                break
        if not placed:
            clusters.append([event])
    return [Development(cluster[0], tuple(cluster[1:])) for cluster in clusters]


def _first_sentence(text: str, max_chars: int = 200) -> str:
    cleaned = " ".join(str(text).split()).strip()
    if not cleaned:
        return ""
    match = re.match(r"^(.+?[.!?])(?:\s|$)", cleaned)
    sentence = match[1] if match else cleaned
    if len(sentence) > max_chars:
        sentence = sentence[: max_chars - 1].rstrip(" ,;:") + "…"
    return local_dates(sentence)


def format_development(
    dev: Development,
    cite: Callable[[Row], str],
    *,
    matched_reason: str = "",
) -> str:
    """Format one grouped development into a value-first Vietnamese briefing bullet."""
    row = dev.primary.row
    marks = "".join(dict.fromkeys(cite(ev.row) for ev in dev.all_events))
    group_tag = f" · gộp {dev.count} bản tin cùng diễn biến" if dev.count > 1 else ""
    flag = " · Cần kiểm tra" if any(ev.row.get("flags") for ev in dev.all_events) else ""
    header = (
        f"- **{row['title']}** ({row['country']}, tuần {week_range(row['week'])}"
        f"{group_tag}){flag} {marks}"
    )
    details: list[str] = []
    if dev.primary.kind != "new_story":
        details.append(local_dates(dev.primary.note) + ".")
    else:
        summary_lead = _first_sentence(str(row.get("summary", "")))
        if summary_lead and plain(summary_lead) != plain(str(row["title"])):
            details.append(summary_lead)
    facts = list(dict.fromkeys(fact for ev in dev.all_events for fact in ev.key_facts))[:2]
    if facts and dev.primary.kind != "new_figure":
        details.append("Số liệu đáng chú ý: " + "; ".join(facts) + ".")
    if matched_reason:
        details.append(f"Liên quan mục theo dõi: {matched_reason}.")
    if not details:
        details.append(f"{dev.primary.note}.")
    return header + "\n  " + " ".join(details)
