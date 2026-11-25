"""Build display data from published tool records. No rendering or model calls."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import TYPE_CHECKING, Literal

from bc02.adapters.clients import MISSING
from bc02.assistant.market_summary import TREND_NOTE
from bc02.chat import tools
from bc02.chat.context import REPORT_DATES, ChatContext
from bc02.chat.guard import mask_pii
from bc02.chat.tools import MISSING_CELL, Record
from bc02.config import ChatVisualSettings
from bc02.pipeline.insights import numeric, plain
from bc02.pipeline.topic_profiles import Row, catalogue, day, story_version
from bc02.pipeline.trends import week_range

if TYPE_CHECKING:
    from bc02.chat.plan import PlanPart

VisualKind = Literal[
    "line_weekly", "bar_category", "before_after", "value_bar", "timeline", "source_flow", "table"
]
VisualView = Literal["table", "bar", "line", "chart", "diagram", "timeline"]
GroupBy = Literal["by_country", "by_topic"]
FLOW_NOTE = "Thứ tự quan sát theo ngày đăng, không phải quan hệ trích dẫn."
UNIT_NOTE = "Đơn vị hoặc tiền tệ khác nhau. Các giá trị được giữ nguyên, không quy đổi tỷ giá."


@dataclass(frozen=True)
class VisualSpec:
    kind: VisualKind
    title: str
    rows: tuple[Row, ...] = ()
    unit: str = ""
    x: str = ""
    series: str = ""
    source_numbers: tuple[int, ...] = ()
    notes: tuple[str, ...] = ()
    empty_reason: str | None = None
    original_kind: VisualKind | None = None


def visual_views(spec: VisualSpec) -> tuple[VisualView, ...]:
    kind = spec.original_kind or spec.kind
    if kind == "line_weekly":
        return ("line", "bar", "table")
    if kind in {"bar_category", "before_after", "value_bar"}:
        return ("bar", "table")
    if kind == "timeline":
        return ("timeline", "table")
    if kind == "source_flow":
        return ("diagram", "table")
    return ("table",)


def visual_view(spec: VisualSpec) -> VisualView:
    if spec.kind == "table":
        return "table"
    if spec.kind == "line_weekly":
        return "line"
    if spec.kind == "source_flow":
        return "diagram"
    if spec.kind == "timeline":
        return "timeline"
    return "bar"


def reformat_visual(spec: VisualSpec, target: VisualView) -> VisualSpec:
    """Choose another compatible display using the same values and citations."""
    original = spec.original_kind or spec.kind
    views = visual_views(spec)
    if target == "chart":
        target = views[0] if views[0] != "diagram" else "table"
    if target not in views:
        return replace(spec, kind="table", original_kind=original)
    kind: VisualKind = original
    if target == "table":
        kind = "table"
    elif original == "line_weekly" and target == "bar":
        kind = "bar_category"
    return replace(spec, kind=kind, original_kind=original if kind != original else None)


def _label(value: str, settings: ChatVisualSettings) -> str:
    clean = " ".join(mask_pii(value).split())
    limit = settings.max_label_chars
    return clean if len(clean) <= limit else clean[: limit - 1].rstrip() + "…"


def _period(week: str) -> str:
    return week_range(week) if week and day(week) else ""


def _periods(weeks: Sequence[str]) -> str:
    return ", ".join(filter(None, map(_period, weeks)))


def _point(label: str, value: int | str | None, unit: str, number: int, **fields: object) -> Row:
    return {"label": label, "value": value, "unit": unit, "source_number": number or None, **fields}


def _fallback(spec: VisualSpec, reason: str, note: str = "") -> VisualSpec:
    return replace(
        spec, kind="table", empty_reason=reason, notes=(*spec.notes, note) if note else spec.notes
    )


def _weekly(data: Row, number: int, settings: ChatVisualSettings) -> VisualSpec:
    title = "Số tin đã xuất bản theo tuần"
    if data.get("topic"):
        title += f" · {_label(data['topic'], settings)}"
    rows = tuple(
        _point(week_range(week), count, "tin", number if count else 0, week=week)
        for week, count in sorted(data["counts"].items())
    )
    observed = [row for row in rows if row["value"] is not None]
    notes: tuple[str, ...] = (TREND_NOTE,)
    if len(observed) < len(rows):
        notes += ("Khoảng trống ứng với tuần chưa có snapshot đã xuất bản.",)
    kind: VisualKind = (
        "line_weekly" if len(observed) >= settings.min_line_points else "bar_category"
    )
    spec = VisualSpec(kind, title, rows, "tin", "Kỳ báo cáo", "Số tin", notes=notes)
    if not observed:
        return _fallback(spec, "no_snapshot_for_week")
    if len(observed) == 1:
        point = observed[0]
        return _fallback(spec, "too_few_points", f"Kỳ {point['label']} có {point['value']} tin.")
    return spec


def _category(data: Row, number: int, group_by: str, settings: ChatVisualSettings) -> VisualSpec:
    by_topic = group_by == "by_topic"
    axis = "Chủ đề" if by_topic else "Quốc gia"
    ordered = sorted(data[group_by].items(), key=lambda pair: (-pair[1], pair[0]))
    period = _periods(data["weeks"])
    title = f"Số tin đã xuất bản theo {axis.lower()}"
    notes: tuple[str, ...] = (TREND_NOTE,)
    if by_topic:
        notes += ("Một tin có thể thuộc nhiều chủ đề.",)
    total = data["total"]
    country_counts = data["by_country"].values()
    valid = sum(country_counts) == total and all(
        0 <= count <= total for count in [*country_counts, *(value for _, value in ordered)]
    )
    if not valid:
        return VisualSpec("table", title, notes=notes, empty_reason="inconsistent_counts")
    if len(ordered) > settings.max_bar_groups:
        keep = settings.max_bar_groups - 1
        ordered = [*ordered[:keep], ("Khác", sum(count for _, count in ordered[keep:]))]
    rows = tuple(
        _point(_label(name, settings), value, "tin", number, period=period)
        for name, value in ordered
    )
    spec = VisualSpec("bar_category", title, rows, "tin", axis, "Số tin", notes=notes)
    return spec if len(rows) >= 2 else _fallback(spec, "too_few_points")


def _values(
    data: Sequence[tuple[Row, int]], kind: VisualKind, settings: ChatVisualSettings
) -> VisualSpec:
    changes = kind == "before_after"
    title = "Số liệu trước và sau" if changes else "Đối chiếu số liệu đã công bố"
    rows = []
    for record, number in data:
        entity, country = record.get("entity", ""), record.get("country", "")
        unit = (record.get("unit") or "").strip()
        for side in ("before", "after") if changes else ("value",):
            prefix = f"{side}_" if changes else ""
            period = _period(record.get(f"{prefix}week", ""))
            as_of = record.get(f"{prefix}as_of", "")
            value = record.get(side, MISSING_CELL)
            label = " · ".join(filter(None, (entity, country)))
            rows.append(
                _point(
                    _label(label, settings),
                    value,
                    unit,
                    number,
                    period=period,
                    as_of=as_of,
                    entity=_label(entity, settings),
                    country=country,
                    stage={"before": "Trước", "after": "Sau"}.get(side, ""),
                    amount=numeric(str(value)),
                )
            )
    units = {row["unit"] for row in rows if row["unit"] and row["unit"] != MISSING}
    unit = next(iter(units)) if len(units) == 1 else ""
    missing_weeks = sorted({week for record, _ in data for week in record.get("missing_weeks", [])})
    notes = (
        (f"Chưa có số liệu cùng loại cho kỳ {_periods(missing_weeks)}.",) if missing_weeks else ()
    )
    spec = VisualSpec(
        kind,
        title,
        tuple(rows),
        unit,
        "Kỳ báo cáo" if changes else "Thực thể",
        "Giá trị",
        notes=notes,
    )
    if len(units) > 1:
        return _fallback(spec, "mixed_units", UNIT_NOTE)
    if len(rows) < 2:
        return _fallback(spec, "too_few_points")
    if not unit or any(row["amount"] is None or row["unit"] != unit for row in rows):
        return _fallback(spec, "missing_value_or_unit")
    kinds = {record.get("kind_label") for record, _ in data}
    if len(kinds) != 1 or None in kinds or (changes and len(data) != 1):
        return _fallback(spec, "mixed_metrics")
    return spec


def _timeline(data: Sequence[tuple[Row, int]], settings: ChatVisualSettings) -> VisualSpec:
    rows: list[Row] = [
        {
            "date": date.isoformat() if date else None,
            "label": _label(record["title"], settings),
            "period": _period(record.get("week", "")),
            "source_number": number,
        }
        for record, number in data
        for date in [day(record.get("published_date"))]
    ]
    dated = sorted((row for row in rows if row["date"]), key=lambda row: row["date"])
    undated = [row for row in rows if not row["date"]]
    notes = tuple(f"Thiếu ngày đăng: {row['label']}." for row in undated)
    spec = VisualSpec(
        "timeline", "Dòng thời gian bài đã xuất bản", tuple(dated), "ngày", "Ngày đăng", notes=notes
    )
    return (
        spec
        if len(dated) >= 2
        else _fallback(replace(spec, rows=tuple(dated + undated)), "too_few_points")
    )


def _flow(
    data: Row, number: int, settings: ChatVisualSettings, roles: Mapping[str, str]
) -> VisualSpec:
    rows: list[Row] = []
    known = set()
    for step in data.get("sources", ()):
        if not isinstance(step, dict) or not step.get("url") or step["url"] in known:
            continue
        known.add(step["url"])
        date = day(step.get("publication_date"))
        host = re.sub(r"[^a-zA-Z0-9.\-]", "", step.get("host") or "")
        role = roles.get(step.get("role", ""), "Nguồn")
        label = _label(" · ".join(filter(None, (role, host))), settings)
        rows.append(
            {
                "date": date.isoformat() if date else None,
                "label": label,
                "role": role,
                "host": host,
                "source_number": number,
                "period": _period(data.get("week", "")),
            }
        )
    dated = sorted((row for row in rows if row["date"]), key=lambda row: row["date"])
    notes = (FLOW_NOTE, *[f"Thiếu ngày đăng: {row['label']}." for row in rows if not row["date"]])
    if len(dated) > settings.max_flow_nodes:
        notes += (f"Hiện {settings.max_flow_nodes} trên {len(dated)} nguồn có ngày đăng.",)
    spec = VisualSpec(
        "source_flow",
        "Thứ tự quan sát nguồn",
        tuple(dated[: settings.max_flow_nodes]),
        "ngày",
        "Ngày đăng",
        notes=notes,
    )
    return (
        spec
        if len(dated) >= 2
        else _fallback(spec, "too_few_sources", "Cần ít nhất hai nguồn có ngày đăng để xếp thứ tự.")
    )


def _table(
    records: Sequence[Record], numbers: Sequence[int], settings: ChatVisualSettings
) -> VisualSpec:
    rows = []
    for record, number in zip(records, numbers, strict=True):
        data = record.data
        if isinstance(data, str):
            data = {"text": data}
        rows.append(
            {
                **{
                    key: _period(str(value))
                    if key == "week"
                    else _label(value, settings)
                    if isinstance(value, str)
                    else value
                    for key, value in data.items()
                    if isinstance(value, (str, int))
                    and key not in {"run_id", "story_id", "absolute_change"}
                },
                "source_number": number or None,
            }
        )
    return VisualSpec("table", "Dữ liệu đã tra cứu", tuple(rows))


def build_visual(
    kind: VisualKind,
    records: Sequence[Record],
    numbers: Sequence[int],
    settings: ChatVisualSettings,
    *,
    scopes: Sequence[str] = (),
    group_by: GroupBy = "by_country",
    empty_reason: Row | None = None,
    source_roles: Mapping[str, str] | None = None,
) -> VisualSpec:
    """Use the prepared record fields verbatim, except for display labels and grouped counts."""
    if not records:
        reason = empty_reason or {"code": "no_match", "text": "Chưa có số liệu phù hợp để vẽ."}
        return VisualSpec(
            "table", "Dữ liệu đã tra cứu", notes=(reason["text"],), empty_reason=reason["code"]
        )
    source_numbers = tuple(dict.fromkeys(number for number in numbers if number > 0))
    source_scopes = {row["domain_id"] for record in records for row in record.sources}
    source_scopes.update(
        record.data["scope"]
        for record in records
        if isinstance(record.data, dict) and record.data.get("scope")
    )
    if (scopes and not source_scopes <= set(scopes)) or (len(source_scopes) > 1 and not scopes):
        return empty_visual("scope_mismatch")
    data = [
        (record.data, number)
        for record, number in zip(records, numbers, strict=True)
        if isinstance(record.data, dict)
    ]
    table = _table(records, numbers, settings)
    if kind == "line_weekly" and len(data) == 1 and "counts" in data[0][0]:
        spec = _weekly(*data[0], settings)
    elif kind == "bar_category" and len(data) == 1 and group_by in data[0][0]:
        spec = _category(*data[0], group_by, settings)
    elif (
        kind in {"value_bar", "before_after"}
        and data
        and all(("value" if kind == "value_bar" else "before") in record for record, _ in data)
    ):
        spec = _values(data, kind, settings)
    elif kind == "timeline" and data and all("title" in record for record, _ in data):
        spec = _timeline(data, settings)
    elif kind == "source_flow" and len(data) == 1 and "sources" in data[0][0]:
        spec = _flow(*data[0], settings, source_roles or {})
    else:
        spec = table if kind == "table" else _fallback(table, "incompatible_records")
    if kind in {"line_weekly", "before_after", "source_flow"} and len(source_scopes) > 1:
        spec = _fallback(spec, "scope_mismatch")
    return replace(spec, source_numbers=source_numbers)


def empty_visual(reason: str) -> VisualSpec:
    return VisualSpec("table", "Dữ liệu đã tra cứu", empty_reason=reason)


@dataclass(frozen=True)
class VisualJob:
    kind: VisualKind
    records: tuple[Record, ...]
    scopes: tuple[str, ...]
    part_id: str | None = None
    group_by: GroupBy = "by_country"
    reason: Row | None = None


def wants_visual(question: str, settings: ChatVisualSettings) -> bool:
    from bc02.chat.plan import requested_format

    return settings.enabled and (
        settings.auto or requested_format(question) in {"chart", "diagram"}
    )


def _week_span(weeks: Sequence[str]) -> tuple[str, ...]:
    start, end = date.fromisoformat(min(weeks)), date.fromisoformat(max(weeks))
    return tuple(
        (start + timedelta(weeks=index)).isoformat() for index in range((end - start).days // 7 + 1)
    )


def _period_tools(
    corpus: tools.PublishedCorpus,
    context: ChatContext,
    part: "PlanPart",
    question: str,
) -> tuple[VisualKind, Sequence[Record], GroupBy, tools.Filters]:
    from bc02.chat.facts import fact_kinds
    from bc02.chat.plan import part_calls, requested_format

    scopes = part.domain_ids or list(context.domains)
    countries = part.countries or list(context.countries)
    weeks = sorted(set(part.weeks or context.weeks))
    period = tools.Period(
        scope=scopes[0] if len(scopes) == 1 else None,
        country=countries[0] if len(countries) == 1 else None,
        week=weeks[0] if weeks else None,
        end_week=weeks[-1] if len(weeks) > 1 else None,
    )
    label = plain(part.label)
    topic = catalogue(corpus.config).get(context.topic_id)
    if part.kind in {"count", "breakdown"}:
        group_by: GroupBy = (
            "by_topic" if "theo chu de" in label or "theo tung chu de" in label else "by_country"
        )
        if part.kind == "count" and (
            len(weeks) > 1 or "theo tuan" in label or "bieu do duong" in label
        ):
            if period.scope is None:
                present = {row["domain_id"] for row in corpus.rows}
                if len(present) == 1:
                    period = period.model_copy(update={"scope": next(iter(present))})
            observed = weeks or sorted(
                {week for scope, week in corpus.published() if scope == period.scope}
            )
            requested = set(observed)
            known = corpus.published()
            continuous = not weeks or any(
                re.search(r"\b(?:đến|tới)\b", dates)
                for dates in REPORT_DATES.findall(question.casefold())
            )
            span = tuple(
                week
                for week in (_week_span(observed) if observed else ())
                if continuous or week in requested or (period.scope, week) not in known
            )
            records = (
                tools.trend_counts(
                    corpus,
                    period,
                    visual_topic=topic.code if topic else "",
                    visual_weeks=span,
                )
                if observed
                else []
            )
            return "line_weekly", records, group_by, period
        records = [
            record
            for record in tools.period_report(corpus, period)
            if isinstance(record.data, dict) and group_by in record.data
        ]
        return "bar_category", records, group_by, period

    if part.kind == "source_order" or (
        requested_format(question) == "diagram" and "nguon" in label
    ):
        stories = [record for record in tools.information_flow(corpus, period) if record.story]
        # A published title quoted in the question (the suggested follow-up does this) names
        # one story; before, a country in that title matched many stories and the flow was empty.
        asked = plain(question)
        titled: dict[str, str] = {}
        for row in corpus.rows:
            title = plain(row["title"])
            if len(title) >= 12 and title in asked:
                if row["domain_id"] == period.scope or row["story_id"] not in titled:
                    titled[row["story_id"]] = row["domain_id"]
        if len(titled) == 1:
            story_id, scope = next(iter(titled.items()))
            story = tools.Story(scope=scope, story_id=story_id)
            return (
                "source_flow",
                tools.get_story(corpus, story, source_limit=None)[:1],
                ("by_country"),
                period,
            )
        named = tools.mentioned_entities(corpus, question)
        if named:
            versions = {story_version(row) for matches in named.values() for row in matches}
            candidates = [row for row in corpus.filter(period) if story_version(row) in versions]
            story_ids = {row["story_id"] for row in candidates}
        else:
            story_ids = {record.data["story_id"] for record in stories}
            if "nguon" in label and len(story_ids) > 1:
                search = tools.Search(
                    scope=period.scope, country=period.country, query=part.label[:400]
                )
                found = tools.search_stories(corpus, search)
                # A specific flow needs a single matching story before it can imply an order.
                story_ids = {found[0].data["story_id"]} if found and found.total == 1 else set()
        records = []
        if len(story_ids) == 1:
            story_args = tools.Story(
                scope=period.scope, country=period.country, story_id=next(iter(story_ids))
            )
            records = tools.get_story(corpus, story_args, source_limit=None)[:1]
        return "source_flow", records, "by_country", period

    kinds = fact_kinds(part.label, corpus.config)
    if part.kind == "change" or (
        len(weeks) > 1 and kinds and part.kind in {"fact", "compare", "timeline"}
    ):
        lookup = tools.Lookup(
            scope=period.scope,
            country=period.country,
            kind=next(iter(kinds)) if len(kinds) == 1 else None,
            entity=part.entities[0] if len(part.entities) == 1 else None,
        )
        if not weeks:
            return "before_after", tools.fact_changes(corpus, lookup), "by_country", period
        changes: list[Record] = []
        missing_weeks = []
        observed_facts: list[Record] = []
        for week in weeks:
            at_week = lookup.model_copy(update={"week": week})
            facts = tools.lookup_facts(corpus, at_week)
            if not facts:
                missing_weeks.append(week)
                continue
            observed_facts.extend(facts)
            changes.extend(tools.fact_changes(corpus, at_week))
        for record in changes:
            record.data["missing_weeks"] = missing_weeks
        if changes:
            return "before_after", changes, "by_country", period
        return "table", observed_facts, "by_country", period

    for name, args in part_calls(corpus, part, context):
        kinds_by_tool: dict[str, VisualKind] = {
            "lookup_facts": "value_bar",
            "compare_entities": "value_bar",
            "topic_timeline": "timeline",
        }
        records = tools.run(corpus, name, args)
        if records or getattr(args, "entity", None):
            return kinds_by_tool.get(name, "table"), records, "by_country", args
    return "table", [], "by_country", period


def visual_jobs(
    corpus: tools.PublishedCorpus,
    context: ChatContext,
    question: str,
    parts: Sequence["PlanPart"],
) -> list[VisualJob]:
    from bc02.chat.plan import PlanPart, code_plan, requested_format

    settings = corpus.config.pipeline.chatbot.visuals
    output = requested_format(question)
    jobs = []
    planned = list(parts or code_plan(question, corpus))
    if not planned and output in {"chart", "diagram"}:
        planned = [
            PlanPart(
                label=question,
                kind="source_order"
                if output == "diagram" and "nguon" in plain(question)
                else "summary",
                required=True,
                domain_ids=[],
                weeks=[],
                countries=[],
                entities=[],
                format=output,
            )
        ]
    for index, part in enumerate(planned, 1):
        explicit = part.format in {"chart", "diagram"} or (
            len(planned) == 1 and output in {"chart", "diagram"}
        )
        if not explicit and (not settings.auto or output == "table"):
            continue
        scopes = tuple(part.domain_ids or context.domains)
        query = f" {plain(part.label)} "
        named_scopes = [
            pack.domain_id
            for pack in corpus.config.domains
            if pack.status == "active"
            and any(
                f" {plain(term)} " in query
                for terms in pack.filter_terms.values()
                for term in terms
                if plain(term)
            )
        ]
        if not part.domain_ids and len(named_scopes) == 1:
            if scopes and named_scopes[0] not in scopes:
                jobs.append(
                    VisualJob(
                        "table",
                        (),
                        scopes,
                        reason={
                            "code": "scope_mismatch",
                            "text": "Phạm vi được hỏi nằm ngoài dữ liệu đang tra.",
                        },
                    )
                )
                continue
            scopes = tuple(named_scopes)
            part = part.model_copy(update={"domain_ids": list(scopes)})
        countries = set(part.countries or context.countries)
        scoped = replace(
            corpus,
            rows=[
                row
                for row in corpus.rows
                if (
                    (not scopes or row["domain_id"] in scopes)
                    and (not countries or row["country"] in countries)
                    and (not part.weeks or row["week"] in part.weeks)
                )
            ],
        )
        kind, records, group_by, args = _period_tools(scoped, context, part, question)
        if not explicit and kind == "table":
            continue
        reason = tools.empty_reason(scoped, args) if not records else None
        if kind == "source_flow" and not records and scoped.rows:
            # Published rows exist; the flow only lacks one identified story.
            reason = {
                "code": "story_not_identified",
                "text": "Chưa xác định được một tin cụ thể để vẽ sơ đồ nguồn. "
                "Hãy nêu tiêu đề tin cần xem.",
            }
        groups = [(record,) for record in records] if kind == "bar_category" else [tuple(records)]
        for group in groups or [()]:
            jobs.append(
                VisualJob(
                    kind, group, scopes, f"p{index}" if len(parts) > 1 else None, group_by, reason
                )
            )
    return jobs
