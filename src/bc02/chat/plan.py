"""Split a compound question into requested parts and gather evidence for each part.

TODO 7.1 A (23/11/2026). Code splits the question first. The router may refine the parts in
its existing route request; the agent uses the code split, so no model request is added.
A question with fewer than two parts keeps the previous behavior.

TODO 7.1 B (24/11/2026). Sentences carry the IDs of the parts they answer. Code decides each
part's status: a required part counts as answered only by a verified sentence tagged with it
or by a table built from its records. Otherwise the answer names the part and the reason.
"""

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import zip_longest
from typing import Any, Literal

from bc02.adapters.clients import MISSING
from bc02.chat import tools
from bc02.chat.assistant import REVIEW, ChatSchema, Need, Route, Section
from bc02.chat.context import ChatContext
from bc02.chat.facts import STORY_COUNT, fact_kinds
from bc02.chat.guard import mask_pii
from bc02.chat.readout import SOURCE_ORDER, price_timeline
from bc02.pipeline.insights import plain
from bc02.pipeline.topic_profiles import catalogue
from bc02.pipeline.translation import needs_translation
from bc02.pipeline.trends import week_range

PartKind = Literal[
    "count",
    "breakdown",
    "fact",
    "compare",
    "change",
    "timeline",
    "source_order",
    "verify",
    "summary",
    "list",
]
PartFormat = Literal["text", "table", "chart", "diagram"]
PartStatus = Literal["covered", "partial", "no_data"]
MAX_LABEL_CHARS = 160
MAX_GAP_CHARS = 120
MAX_ENTITIES = 6
# Sentences before the first labelled part that answer the main question directly.
LEAD_SENTENCES = 2

# Clause boundaries: sentence ends, commas and joining words between requests. A comma between
# two digits ("3,8 triệu") is a decimal mark and does not split.
CLAUSE_BREAK = re.compile(
    r"[?;!]\s*|\.(?=\s|$)\s*|,(?!(?<=\d,)\d)\s*|\s+(?:và|rồi|sau đó|đồng thời|kèm theo|kèm)\s+",
    re.IGNORECASE,
)
# A joining word left at the start of a clause after a comma: ", rồi cho biết ...".
LEADING_JOINER = re.compile(r"^(?:và|rồi|sau đó|đồng thời|kèm theo|kèm)\s+", re.IGNORECASE)
FORMAT_DIRECTIVE = re.compile(r"^(?:tach|ghi|trinh bay|dat|lap bang|cho (?:toi|minh) bang)\b")
PACKAGE_TERMS = re.compile(r"\b(?:chua gom|chua bao gom|nam ngoai|ngoai goi|tinh them|khong gom)\b")
MISSING_DETAILS = re.compile(r"\b(?:con thieu gi|thieu thong tin gi|can bo sung gi)\b")
NUMBER = re.compile(r"\d(?:[\d.,:/-]*\d)?")
MARKDOWN = re.compile(r"([\\`*_\[\]<>#|~])")
# Matched on accent-free text in this order. A fact kind word (giá, chi phí…) is checked
# after these and before LIST_KINDS, so "so sánh giá" stays a comparison.
REQUEST_KINDS: tuple[tuple[PartKind, re.Pattern[str]], ...] = (
    (
        "breakdown",
        re.compile(
            r"\b(?:theo (?:tung )?(?:quoc gia|nuoc|chu de)|gom nhung (?:nuoc|quoc gia)"
            r"|nhung (?:nuoc|quoc gia) nao)\b"
        ),
    ),
    ("count", STORY_COUNT),
    ("source_order", SOURCE_ORDER),
    # "Có thể kết luận nhu cầu tăng không?" asks for a check, not for a change.
    ("verify", re.compile(r"\b(?:mau thuan|kiem chung|du can cu|ket luan)\b")),
    ("change", re.compile(r"\b(?:chenh lech|thay doi|tang|giam)\b")),
    ("timeline", re.compile(r"\b(?:dien bien|dong thoi gian|cac moc|qua cac ky)\b")),
    ("compare", re.compile(r"\b(?:so sanh|doi chieu|lap bang|bang gia)\b")),
)
LIST_KINDS: tuple[tuple[PartKind, re.Pattern[str]], ...] = (
    ("list", re.compile(r"\b(?:liet ke|danh sach|nhung tin nao)\b")),
    ("summary", re.compile(r"\b(?:tom tat|tong quan|tong hop|bao cao|neu gi)\b")),
)
# Table columns for the records of a part with format=table: (field, header).
FACT_COLUMNS = (
    ("entity", "Thực thể"),
    ("country", "Quốc gia"),
    ("kind_label", "Loại"),
    ("value", "Giá trị"),
    ("unit", "Đơn vị"),
    ("week", "Kỳ"),
    ("as_of", "Áp dụng"),
)
CHANGE_COLUMNS = (
    ("entity", "Thực thể"),
    ("country", "Quốc gia"),
    ("before", "Trước"),
    ("after", "Sau"),
    ("unit", "Đơn vị"),
    ("before_week", "Kỳ trước"),
    ("after_week", "Kỳ sau"),
)
WEEK_FIELDS = {"week", "before_week", "after_week"}
# A table's header and its rows as (cells, context IDs that back the row).
Table = tuple[tuple[str, ...], list[tuple[list[str], list[str]]]]


class PlanPart(ChatSchema):
    label: str
    kind: PartKind
    required: bool
    domain_ids: list[str]
    weeks: list[str]
    countries: list[str]
    entities: list[str]
    format: PartFormat


class PlannedRoute(Route):
    parts: list[PlanPart]


class PlannedNeedRoute(PlannedRoute):
    """A planned route that also carries the user's need (chatbot.adaptive.route_need)."""

    need: Need


@dataclass
class PartState:
    id: str
    part: PlanPart
    status: PartStatus
    gap: str = ""
    # The part's tool returned an empty reason that can be shown as a data gap.
    empty: bool = False


PLAN_RULES = (
    "parts: when the question asks for several separate results, list each one in the order "
    "asked, at most {limit}; otherwise return an empty list. label restates that request in "
    "Vietnamese without adding numbers. kind: count = a story count; breakdown = a count by "
    "country or topic; fact = a figure such as a price, amount or capacity; compare = values "
    "side by side; change = a difference across periods; timeline = milestones over time; "
    "source_order = which source came first; verify = whether evidence supports a statement or "
    "which figure is right; summary = what the news says; list = the matching stories. "
    "required: true unless the part only adds optional context. domain_ids, weeks and "
    "countries only when that part names them, from the lists above. entities: the companies, "
    "packages or programs that part names, as written. format: table, chart or diagram only "
    "when requested for that part, else text. Formatting and fields to show belong to the "
    "data request, never to their own part. Split multi-package requests by named entity and "
    "country. Give each part a short noun phrase, not a copy of the clause.\n"
)


def _kind(clause: str, corpus: tools.PublishedCorpus) -> PartKind | None:
    text = plain(clause)
    for kind, pattern in REQUEST_KINDS:
        if pattern.search(text):
            return kind
    if fact_kinds(clause, corpus.config):
        return "fact"
    return next((kind for kind, pattern in LIST_KINDS if pattern.search(text)), None)


def requested_format(text: str) -> PartFormat:
    folded = text.casefold()
    query = plain(text)
    if re.search(r"\bso do\b", query):
        return "diagram"
    if re.search(r"\b(?:bieu do|ve so lieu|minh hoa bang (?:cot|duong))\b", query) or re.search(
        r"\bvẽ\b", folded
    ):
        return "chart"
    if re.search(r"\bbảng\b", folded) and not MISSING_DETAILS.search(plain(text)):
        return "table"
    return "text"


def _clauses(question: str, corpus: tools.PublishedCorpus) -> list[str]:
    """Split at clause boundaries, keeping scope and topic names such as "Giá và gói" whole."""
    names = {*corpus.names.values(), *(topic.name for topic in catalogue(corpus.config).values())}
    kept = sorted((name for name in names if CLAUSE_BREAK.search(name)), key=len, reverse=True)
    text = question
    for index, name in enumerate(kept):
        text = re.sub(re.escape(name), f"\x00{index}\x00", text, flags=re.IGNORECASE)
    clauses = [
        re.sub(r"\x00(\d+)\x00", lambda match: kept[int(match[1])], piece.strip())
        for piece in CLAUSE_BREAK.split(text)
        if piece.strip()
    ]
    return [clause for clause in (LEADING_JOINER.sub("", item) for item in clauses) if clause]


def code_plan(question: str, corpus: tools.PublishedCorpus) -> list[PlanPart]:
    """Split the question at clause boundaries; clauses with no request join the previous one."""
    clauses = _clauses(question, corpus)
    entities = tools.mentioned_entities(corpus, question)
    if (
        len(entities) == 2
        and PACKAGE_TERMS.search(plain(question))
        and "price" in fact_kinds(question, corpus.config)
    ):
        package_parts: list[PlanPart] = []
        for clause in clauses:
            matches = tools.mentioned_entities(corpus, clause)
            if len(matches) != 1:
                continue
            ((entity, rows),) = matches.items()
            local = [row for row in rows if row["country"].casefold() in clause.casefold()]
            scopes = {(row["domain_id"], row["country"]) for row in local or rows}
            if len(scopes) == 1 and not any(entity in part.entities for part in package_parts):
                ((scope, country),) = scopes
                package_parts.append(
                    PlanPart(
                        label=f"Giá và khoản chưa gồm của {entity} · {country}",
                        kind="summary",
                        required=True,
                        domain_ids=[scope],
                        weeks=[],
                        countries=[country],
                        entities=[entity],
                        format=requested_format(question),
                    )
                )
        if len(package_parts) == len(entities):
            return checked_parts(package_parts, corpus, question)
    groups: list[tuple[PartKind | None, list[str]]] = []
    for clause in clauses:
        text = plain(clause)
        formatting = (
            groups
            and FORMAT_DIRECTIVE.search(text)
            and not tools.mentioned_entities(corpus, clause)
            and not (requested_format(clause) == "table" and fact_kinds(clause, corpus.config))
        )
        kind = None if formatting else _kind(clause, corpus)
        # One published count line also carries its breakdown by country.
        if groups and (
            kind is None
            or groups[-1][0] in {None, kind}
            or {kind, groups[-1][0]} == {"count", "breakdown"}
        ):
            previous, texts = groups[-1]
            groups[-1] = (previous or kind, [*texts, clause])
        else:
            groups.append((kind, [clause]))
    while len(groups) > corpus.config.pipeline.chatbot.plan.max_parts:
        _, texts = groups.pop()
        groups[-1][1].extend(texts)
    aliases = {
        **{row["country"]: row["country"] for row in corpus.rows},
        **corpus.config.pipeline.country_aliases,
    }
    parts = []
    for kind, texts in groups:
        if kind is None:
            continue
        label = ", ".join(texts)
        folded = label.casefold()
        named = list(tools.mentioned_entities(corpus, label))
        visual = requested_format(label)
        if len(named) == 1:
            display = next(
                alias
                for alias in tools.entity_aliases(named[0])
                if re.search(rf"(?<!\w){re.escape(plain(alias))}(?!\w)", plain(label))
            )
            if kind == "timeline" and "price" in fact_kinds(label, corpus.config):
                label = f"Dòng thời gian giá · {display}"
            elif MISSING_DETAILS.search(plain(label)):
                label = f"Thông tin giá cần bổ sung · {display}"
                kind = "fact"
        parts.append(
            PlanPart(
                label=label,
                kind=kind,
                required=True,
                domain_ids=[key for key, name in corpus.names.items() if name.casefold() in folded],
                weeks=[],
                countries=sorted(
                    {
                        country
                        for alias, country in aliases.items()
                        if len(alias) >= 3
                        and re.search(rf"(?<!\w){re.escape(alias.casefold())}(?!\w)", folded)
                    }
                ),
                entities=named,
                format=visual,
            )
        )
    return checked_parts(parts, corpus, question)


def package_domains(question: str, parts: Sequence[PlanPart]) -> tuple[str, ...]:
    if (
        len(parts) < 2
        or not PACKAGE_TERMS.search(plain(question))
        or any(part.kind != "summary" or len(part.entities) != 1 for part in parts)
    ):
        return ()
    return tuple(dict.fromkeys(scope for part in parts for scope in part.domain_ids))


def package_rows(rows: tools.Rows, parts: Sequence[PlanPart]) -> tools.Rows:
    """Use only published rows that match each package's entity and country."""
    keys = {
        (scope, country, entity)
        for part in parts
        for scope in part.domain_ids
        for country in part.countries
        for entity in part.entities
    }
    matched: set[tuple[str, str, str]] = set()
    selected = []
    for row in rows:
        found = {
            (row["domain_id"], row["country"], fact["entity"])
            for fact in row["facts"]
            if fact["kind"] == "price"
        } & keys
        if found:
            selected.append(row)
            matched.update(found)
    return selected if matched and matched == keys else rows


def shown_text(text: str, question: str, limit: int) -> str:
    """Mask and bound free text shown to the reader. Numbers stay only if the question has them,
    so a figure reaches the answer only through a verified sentence."""
    text = NUMBER.sub(lambda match: match[0] if match[0] in question else "", mask_pii(text))
    return " ".join(text.split())[:limit].strip(" ,;:")


def checked_parts(
    parts: Sequence[PlanPart], corpus: tools.PublishedCorpus, question: str
) -> list[PlanPart]:
    """Keep only filters that exist in the published rows; mask and bound the free text."""
    weeks = {row["week"] for row in corpus.rows}
    countries = {row["country"] for row in corpus.rows}
    result = []
    for part in parts[: corpus.config.pipeline.chatbot.plan.max_parts]:
        label = shown_text(part.label, question, MAX_LABEL_CHARS)
        if not label:
            continue
        result.append(
            part.model_copy(
                update={
                    "label": label,
                    "domain_ids": [key for key in part.domain_ids if key in corpus.names],
                    "weeks": sorted({week for week in part.weeks if week in weeks}),
                    "countries": [country for country in part.countries if country in countries],
                    "entities": [
                        mask_pii(entity.strip())[:150]
                        for entity in part.entities[:MAX_ENTITIES]
                        if entity.strip()
                    ],
                }
            )
        )
    return result


def part_ids(parts: Sequence[PlanPart]) -> list[str]:
    return [f"p{index}" for index in range(1, len(parts) + 1)]


def plan_text(parts: Sequence[PlanPart], only: Sequence[str] | None = None) -> str:
    if not parts:
        return ""
    return json.dumps(
        [
            {"id": key, **part.model_dump()}
            for key, part in zip(part_ids(parts), parts, strict=True)
            if only is None or key in only
        ],
        ensure_ascii=False,
    )


def _period(part: PlanPart, context: ChatContext) -> tools.Period:
    """The part's own filters, falling back to those resolved for the whole question."""
    scopes = part.domain_ids or list(context.domains)
    countries = part.countries or list(context.countries)
    weeks = part.weeks or sorted(context.weeks)
    return tools.Period(
        scope=scopes[0] if len(scopes) == 1 else None,
        country=countries[0] if len(countries) == 1 else None,
        week=weeks[0] if weeks else None,
        end_week=weeks[-1] if len(weeks) > 1 else None,
    )


def part_calls(
    corpus: tools.PublishedCorpus, part: PlanPart, context: ChatContext
) -> list[tuple[str, tools.Filters]]:
    """The read-only tool calls for one part, in order of preference."""
    period = _period(part, context)
    # Single-week tools read the last requested week, which is the new side of a change.
    filters = {
        "scope": period.scope,
        "country": period.country,
        "week": period.end_week or period.week,
    }
    kinds = sorted(fact_kinds(part.label, corpus.config))
    kind = kinds[0] if len(kinds) == 1 else None
    entity = part.entities[0] if len(part.entities) == 1 else None
    search = tools.Search(**filters, query=entity or part.label)
    if part.kind in {"count", "breakdown"}:
        return [("period_report", period)]
    if part.kind == "compare" and part.entities:
        compare = tools.Compare(
            scope=period.scope,
            week=filters["week"],
            kind=kind,
            entities=part.entities,
            countries=part.countries or None,
        )
        return [("compare_entities", compare)]
    if part.kind in {"fact", "compare"}:
        lookup = tools.Lookup(**filters, kind=kind)
        named = [("lookup_facts", lookup.model_copy(update={"entity": entity}))] if entity else []
        return [*named, ("lookup_facts", lookup)]
    if part.kind == "change":
        return [("fact_changes", tools.Lookup(**filters, kind=kind, entity=entity))]
    if part.kind == "timeline" and context.topic_id:
        timeline = tools.TopicTimeline(**period.model_dump(), topic_id=context.topic_id)
        return [("topic_timeline", timeline)]
    if part.kind == "source_order":
        return [("information_flow", period)]
    if part.kind == "verify":
        return [("verify_claim", search)]
    return [("search_stories", search)]


def part_keys(
    corpus: tools.PublishedCorpus, parts: Sequence[PlanPart], context: ChatContext
) -> set[str]:
    """Calls already read for the plan, so the agent does not repeat them."""
    keys = set()
    for part in parts:
        try:
            keys |= {tools.call_key(name, args) for name, args in part_calls(corpus, part, context)}
        except ValueError:
            continue
    return keys


def part_records(
    corpus: tools.PublishedCorpus, part: PlanPart, context: ChatContext
) -> tools.Found:
    """Read the published evidence for one part with the matching read-only tool."""
    found = tools.Found()
    try:
        for name, args in part_calls(corpus, part, context):
            found = tools.run(corpus, name, args)
            if found:
                break
    except ValueError:
        # A filter the published rows cannot satisfy leaves this part to the later steps.
        return tools.Found()
    if part.kind in {"count", "breakdown"}:
        # The count sentence already carries its breakdown by country.
        lines = tools.Found(record for record in found if isinstance(record.data, str))
        lines.empty_reason = found.empty_reason
        return lines
    return found


def interleave(groups: Sequence[Sequence[tools.Record]]) -> list[tools.Record]:
    """Alternate between groups, so a size-bounded encoder keeps early records of every part."""
    result: list[tools.Record] = []
    for batch in zip_longest(*groups):
        for record in batch:
            if record is not None and record not in result:
                result.append(record)
    return result


def with_parts(
    base: Sequence[tools.Record], groups: Sequence[Sequence[tools.Record]]
) -> list[tools.Record]:
    """Keep the unplanned evidence first; part records only fill the space left after it.

    Golden run 24/11/2026: placing part records first pushed computed notes and condition
    stories out of the size bound, and the answers lost those parts.
    """
    return [*base, *(record for record in interleave(groups) if record not in base)]


def part_table(
    part: PlanPart, records: Sequence[tools.Record]
) -> tuple[tuple[str, ...], list[tuple[list[str], tools.Record]]]:
    """Header and (cells, record) rows of a requested table, built from the part's records.

    Each row keeps its own unit and report period; an absent field shows MISSING_CELL.
    """
    rows = [record for record in records if isinstance(record.data, dict)]
    if part.format != "table" or part.kind not in {"fact", "compare", "change"} or not rows:
        return (), []
    columns = CHANGE_COLUMNS if part.kind == "change" else FACT_COLUMNS
    rows = [record for record in rows if {"before", "after"} <= record.data.keys()] or [
        record for record in rows if "value" in record.data
    ]

    def cell(field: str, value: Any) -> str:
        if value in (None, ""):
            return tools.MISSING_CELL
        if field in WEEK_FIELDS:
            return week_range(str(value))
        return MARKDOWN.sub(r"\\\1", " ".join(str(value).split()).replace("|", "/"))

    return tuple(header for _, header in columns), [
        ([cell(key, record.data.get(key)) for key, _ in columns], record) for record in rows
    ]


def _reason(text: str) -> str:
    text = text.strip().rstrip(".")
    return text[:1].lower() + text[1:]


def answering(sentence: dict[str, Any], evidence: dict[str, set[str]]) -> list[str]:
    """Parts a sentence answers: the IDs the writer gave, then each part whose records the
    sentence cites. The writer often leaves part_ids empty (golden run 24/11/2026)."""
    cited = set(sentence["citations"])
    return list(
        dict.fromkeys(
            [*sentence.get("part_ids", ()), *(key for key, ids in evidence.items() if ids & cited)]
        )
    )


def part_states(
    parts: Sequence[PlanPart],
    groups: Sequence[tools.Found],
    sentences: Sequence[dict[str, Any]],
    writer: dict[str, tuple[PartStatus, str]],
    verifier: dict[str, tuple[PartStatus, str]],
    tables: Sequence[str],
    question: str,
    evidence: dict[str, set[str]] | None = None,
    terms: Sequence[str] = (),
) -> list[PartState]:
    """Code rule: a part is answered by its table, or by a verified sentence that names the
    part or cites its records. Failing that, only the verifier, which reviewed the supported
    sentences, can report it answered. The model's statuses can lower a status otherwise.

    A model gap is shown only in Vietnamese (terms lists allowed foreign terms such as IVF),
    masked and without numbers absent from the question. A tool's empty reason is kept whole
    for repair. A keyword miss alone does not support a data gap note.
    """
    reported = {**writer, **verifier}
    states = []
    for key, part, group in zip(part_ids(parts), parts, groups, strict=True):
        status, gap = reported.get(key, ("partial", ""))
        gap = (
            "" if needs_translation(gap, "vi", terms) else shown_text(gap, question, MAX_GAP_CHARS)
        )
        checked = verifier.get(key, ("no_data", ""))[0]
        empty = False
        if key in tables:
            status = "covered"
        elif any(key in answering(item, evidence or {}) for item in sentences):
            status = "covered" if checked == "covered" else "partial"
        elif not sentences or checked == "no_data":
            status = "no_data"
            if reason := group.empty_reason:
                empty = reason["code"] != "no_match"
                gap = reason["text"]
        else:
            status = checked
        states.append(PartState(key, part, status, gap, empty))
    return states


def incomplete(states: Sequence[PartState]) -> list[PartState]:
    return [state for state in states if state.part.required and state.status != "covered"]


def log_parts(log: dict[str, Any], states: Sequence[PartState]) -> None:
    """Part IDs and statuses only; labels hold question text, which is not logged."""
    log["part_status"] = [
        {"id": state.id, "status": state.status, "required": state.part.required}
        for state in states
    ]
    log["covered_part_count"] = sum(state.status == "covered" for state in states)
    log["incomplete_part_count"] = len(incomplete(states))
    log["missing_note_count"] = sum(missing_note(state) for state in states)


def missing_note(state: PartState) -> bool:
    return state.part.required and state.status == "no_data" and state.empty


def review_lines(states: Sequence[PartState]) -> list[str]:
    """Repair notes for the writer, by part ID."""
    return [
        f"part {state.id} is {state.status}" + (f": {state.gap}" if state.gap else "")
        for state in incomplete(states)
    ]


def fixed_part_records(
    corpus: tools.PublishedCorpus,
    parts: Sequence[PlanPart],
    prepared: list[tools.Record],
    context: ChatContext,
) -> dict[str, list[tools.Record]]:
    fixed = {}
    for key, part in zip(part_ids(parts), parts, strict=True):
        if part.kind != "timeline" or len(part.entities) != 1 or part.format != "text":
            continue
        (entity,) = part.entities
        records = price_timeline(corpus, prepared, entity, context)
        if records:
            fixed[key] = records
    return fixed


def price_gap_repairs(
    states: Sequence[PartState], groups: dict[str, tools.Found]
) -> dict[str, list[tools.Record]]:
    """Fill only an unresolved price-field part backed by one exact published fact."""
    repaired = {}
    for state in incomplete(states):
        part = state.part
        group = groups[state.id]
        if not part.label.startswith("Thông tin giá cần bổ sung · ") or len(group) != 1:
            continue
        (record,) = group
        data = record.data
        if (
            not isinstance(data, dict)
            or len(record.sources) != 1
            or not {"entity", "value", "unit", "as_of"} <= data.keys()
        ):
            continue
        (row,) = record.sources
        if data["entity"] not in part.entities or data["value"] == MISSING or not row["links"]:
            continue
        if not any(
            fact["kind"] == "price"
            and all(fact[key] == data[key] for key in ("entity", "value", "unit", "as_of"))
            for fact in row["facts"]
        ):
            continue
        gaps = [
            label
            for key, label in (("unit", "đơn vị"), ("as_of", "thời điểm áp dụng"))
            if data[key] == MISSING
        ]
        if gaps:
            unit = f" {data['unit']}" if data["unit"] != MISSING else ""
            text = (
                f"Nguồn ghi {data['entity']} ở mức {data['value']}{unit}, "
                f"chưa nêu {' và '.join(gaps)}. Cần kiểm tra."
            )
            repaired[state.id] = [tools.Record(text, [row], links=tuple(row["links"]))]
    return repaired


def repair_targets(
    ids: list[str], states: Sequence[PartState], fixed: dict[str, list[dict[str, Any]]]
) -> list[str]:
    return [
        key
        for key in ids
        if key not in fixed
        and (not states or any(state.id == key and state.status != "covered" for state in states))
    ]


def merge_part_repair(
    targets: Sequence[str],
    checked: list[dict[str, Any]],
    previous: Sequence[dict[str, Any]],
    states: Sequence[PartState],
    earlier_states: Sequence[PartState],
    fixed: dict[str, list[dict[str, Any]]],
    evidence: dict[str, set[str]],
) -> tuple[list[dict[str, Any]], list[PartState]]:
    """Keep verified parts intact when only another part is written again."""
    retained = [
        sentence
        for sentence in previous
        if any(
            state.id not in targets
            and state.status == "covered"
            and state.id in answering(sentence, evidence)
            for state in earlier_states
        )
    ]
    if retained or fixed:
        checked = [
            sentence for sentence in checked if set(sentence.get("part_ids", ())) & set(targets)
        ]
    combined = list(retained)
    for sentence in [*(item for lines in fixed.values() for item in lines), *checked]:
        if sentence not in combined:
            combined.append(sentence)
    by_id = {state.id: state for state in earlier_states}
    return combined, [
        PartState(state.id, state.part, "covered")
        if state.id in fixed
        else by_id[state.id]
        if state.id not in targets and state.id in by_id
        else state
        for state in states
    ]


def answer_sections(
    sentences: Sequence[dict[str, Any]],
    extras: Sequence[dict[str, Any]],
    states: Sequence[PartState],
    tables: dict[str, Table],
    evidence: dict[str, set[str]] | None = None,
    *,
    allow_lead: bool = True,
) -> list[Section]:
    """A direct answer first, then one labelled paragraph per part, then code notes.

    The lead is the first sentences the writer left without part IDs. Other sentences go to
    the first part they answer (see answering), or after the parts.
    """
    keys = {state.id for state in states}
    lead = (
        [s for s in sentences if not keys.intersection(s.get("part_ids", ()))] if allow_lead else []
    )
    lead = lead[:LEAD_SENTENCES]
    placed = {id(sentence) for sentence in lead}
    sections = [Section(sentences=lead)]
    for state in states:
        own = [
            sentence
            for sentence in sentences
            if id(sentence) not in placed and state.id in answering(sentence, evidence or {})
        ]
        placed.update(id(sentence) for sentence in own)
        header, rows = tables.get(state.id, ((), []))
        note = ""
        if missing_note(state):
            note = f"{MISSING}, {_reason(state.gap)}. {REVIEW}."
        # A shared citation can leave a part marked partial with nothing to show under its label.
        elif state.part.required and state.status != "covered" and not (own or rows):
            note = f"Câu trả lời chưa nêu phần này. {REVIEW}."
        if own or rows or note:
            label = MARKDOWN.sub(r"\\\1", state.part.label)
            sections.append(Section(label, own, header, rows, note))
    rest = [sentence for sentence in sentences if id(sentence) not in placed]
    sections.append(Section(sentences=[*rest, *extras]))
    return sections


def cited_tables(
    parts: Sequence[PlanPart],
    groups: Sequence[tools.Found],
    cite: Callable[[tools.Record], list[str]],
) -> dict[str, Table]:
    """Requested tables with the context IDs that back each row, by part ID."""
    tables = {}
    for key, part, group in zip(part_ids(parts), parts, groups, strict=True):
        header, rows = part_table(part, group)
        if rows:
            tables[key] = (header, [(cells, cite(record)) for cells, record in rows])
    return tables
