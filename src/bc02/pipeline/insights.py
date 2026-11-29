"""Reader views derived from published snapshots: verified market facts and information flow.

Everything here is computed by code from rows that already passed the publish gate. Nothing
calls a model, and nothing reads article text. Flow views describe the observed publication
order of a story's sources; they never claim that one source caused or copied another.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING, Any
from zoneinfo import ZoneInfo

from bc02.config import Configuration
from bc02.pipeline.discourse import load_codebook
from bc02.pipeline.topic_profiles import Row, catalogue, day, story_version, timeline_date
from bc02.pipeline.trends import unique_rows, week_range, week_start

if TYPE_CHECKING:
    from bc02.pipeline.entities import EntityCatalog

# Labels for the Fact.kind values allowed by the enrichment schema in adapters/clients.py.
FACT_KINDS = {
    "price": "Giá và chi phí",
    "capacity": "Quy mô và công suất",
    "demand": "Nhu cầu và người dùng",
    "funding": "Vốn và đầu tư",
    "policy": "Chính sách và hỗ trợ",
    "service": "Dịch vụ và gói",
    "technology": "Công nghệ",
}
MISSING = "[Chưa có thông tin]"
# The extraction prompt does not define as_of: it is the date the source gives for a fact. Only
# for these kinds is that an effective or start date (audit 26/11/2026: a household count of a
# trial read "áp dụng từ 10/11/2026" in a chatbot answer).
EFFECTIVE_DATE_KINDS = frozenset({"price", "policy", "service"})


def fact_date_label(kind: str) -> str:
    """How to name a fact's as_of date: 'áp dụng' for terms that take effect, else neutral."""
    return "áp dụng" if kind in EFFECTIVE_DATE_KINDS else "mốc theo nguồn"


# Shown with the notable items in the dashboard, Excel and email.
SIGNAL_NOTE = (
    "Chọn bằng quy tắc: số liệu thay đổi so với kỳ trước, tin mới được nhiều nguồn cùng đưa, "
    "giá hoặc chính sách mới, chủ đề có nhiều tin mới. Không phải đánh giá tác động hay "
    "khuyến nghị."
)
# Kind of sources behind a story, assigned by code from source roles and flags (19/11/2026).
# A level describes the sources, not whether the content is true.
EVIDENCE_LEVELS = {
    "E0": "Cần thận trọng",
    "E1": "Một nguồn",
    "E2": "Nhiều nguồn",
    "E3": "Chính thức",
    "E4": "Nghiên cứu",
}


def trail_of(row: Row) -> list[Row]:
    return list(row.get("trail", []))


@dataclass(frozen=True)
class EvidenceLevel:
    code: str
    label: str
    reason: str


def evidence_level(row: Row) -> EvidenceLevel:
    """Classify the published sources using roles assigned by the codebook."""
    trail = trail_of(row)
    source_roles = {step["role"] for step in trail}
    sources = int(row.get("independent_sources", 0))
    if "unreliable_source" in row.get("flags", []):
        code, reason = "E0", "Nghi quảng cáo trá hình hoặc kiêng cữ dân gian"
    elif source_roles == {"community"} and len(trail) == len(row.get("links", [])):
        code, reason = "E0", "Chỉ có bài cộng đồng công khai"
    elif "official" in source_roles:
        code, reason = "E3", "Có nguồn từ cơ quan công quyền"
    elif "peer_reviewed" in source_roles:
        code, reason = "E4", "Có nguồn nghiên cứu đã qua phản biện"
    elif "research" in source_roles:
        code, reason = "E4", "Có nguồn nghiên cứu hoặc báo cáo thị trường"
    elif sources > 1:
        code, reason = "E2", f"{sources} nguồn độc lập"
    else:
        code = "E1"
        reason = (
            "Có một nguồn độc lập"
            if source_roles - {"unclear"} and sources == 1
            else "Thiếu thông tin nguồn"
        )
    return EvidenceLevel(code, EVIDENCE_LEVELS[code], reason)


def evidence_text(row: Row) -> str:
    level = evidence_level(row)
    return f"{level.code} {level.label} ({level.reason})"


def published_after(row: Row, since: datetime) -> bool:
    """Snapshot published after `since`; snapshots without a publication time compare by week."""
    published = row.get("snapshot_published_at")
    if not published:
        return str(row["week"]) > week_start(since.date())
    moment = datetime.fromisoformat(published)
    return (moment if moment.tzinfo else moment.replace(tzinfo=UTC)) > since


def latest_versions(rows: Iterable[Row]) -> list[Row]:
    """One row per (scope, story): the most recent published version."""
    latest: dict[tuple[str, str], Row] = {}
    for row in rows:
        key = (str(row["domain_id"]), str(row["story_id"]))
        known = latest.get(key)
        if known is None or (row["period_at"], row["run_id"]) > (
            known["period_at"],
            known["run_id"],
        ):
            latest[key] = row
    return list(latest.values())


def fact_rows(
    rows: Iterable[Row], scope_names: Mapping[str, str], entities: EntityCatalog | None = None
) -> list[Row]:
    """Flatten verified facts of the latest version of each story into table rows."""
    result = []
    for row in latest_versions(rows):
        for fact in row.get("facts", []):
            entity = entities.canonical(fact["entity"], row["country"]) if entities else None
            result.append(
                {
                    "kind": fact["kind"],
                    "kind_label": FACT_KINDS.get(fact["kind"], fact["kind"]),
                    "entity": fact["entity"],
                    "value": fact["value"],
                    "unit": fact["unit"],
                    "as_of": fact["as_of"],
                    "country": row["country"],
                    "domain_id": row["domain_id"],
                    "scope": scope_names.get(row["domain_id"], row["domain_id"]),
                    "title": row["title"],
                    "url": row["links"][0] if row["links"] else "",
                    "week": row["week"],
                    "published_date": row["published_date"],
                    "incomplete": MISSING in (fact["unit"], fact["as_of"], fact["value"]),
                    "flagged": bool(row["flags"]),
                    "evidence": evidence_text(row),
                    "version": story_version(row),
                    **({"entity_id": entity.id, "entity_name": entity.name} if entity else {}),
                }
            )
    return sorted(result, key=lambda item: (item["kind_label"], item["country"], item["entity"]))


def coverage(facts: Iterable[Row]) -> tuple[list[str], list[Row]]:
    """Fact counts per kind and country. A zero cell means no verified fact, not absence."""
    counts: Counter[tuple[str, str]] = Counter()
    countries: set[str] = set()
    for fact in facts:
        counts[fact["kind_label"], fact["country"]] += 1
        countries.add(fact["country"])
    ordered = sorted(countries, key=lambda country: (country == MISSING, country))
    table = [
        {"Loại số liệu": label, **{country: counts[label, country] for country in ordered}}
        for label in FACT_KINDS.values()
        if any(counts[label, country] for country in ordered)
    ]
    return ordered, table


def observed_day(step: Row) -> date | None:
    return day(step["published_at"]) if step.get("published_at") else None


def pathway(row: Row, roles: Mapping[str, str]) -> tuple[str, ...]:
    """Source roles in observed publication order, with consecutive repeats collapsed."""
    result: list[str] = []
    for step in trail_of(row):
        if observed_day(step) is None:
            continue
        label = roles.get(step["role"], step["role"])
        if not result or result[-1] != label:
            result.append(label)
    return tuple(result)


def pathways(items: Iterable[Row], roles: Mapping[str, str]) -> list[Row]:
    """How often each observed role sequence occurs across stories with two or more roles."""
    counts = Counter(path for row in items if len(path := pathway(row, roles)) > 1)
    return [
        {"Thứ tự xuất hiện": " → ".join(path), "Số tin": count}
        for path, count in counts.most_common()
    ]


def first_sources(items: Iterable[Row], roles: Mapping[str, str]) -> Counter[str]:
    """Role of the earliest dated source of each story."""
    counter: Counter[str] = Counter()
    for row in items:
        dated = [step for step in trail_of(row) if observed_day(step)]
        if dated:
            counter[roles.get(dated[0]["role"], dated[0]["role"])] += 1
    return counter


def story_week(row: Row) -> str | None:
    _, at = timeline_date(row)
    return week_start(at) if at else None


def role_weeks(
    items: Iterable[Row], roles: Mapping[str, str]
) -> tuple[dict[str, Counter[str]], int]:
    """Stories per week of their timeline date, counted once in each role among their sources.

    Returns the series and the number of stories left out because no date is known.
    """
    series: dict[str, Counter[str]] = {}
    undated = 0
    for row in items:
        week = story_week(row)
        if week is None:
            undated += 1
            continue
        present = {roles.get(step["role"], step["role"]) for step in trail_of(row)}
        for label in present or {roles.get("unclear", "unclear")}:
            series.setdefault(label, Counter())[week] += 1
    return series, undated


def aspect_weeks(items: Iterable[Row]) -> dict[str, Counter[str]]:
    """Stories per week that carry at least one verified fact of each kind."""
    series: dict[str, Counter[str]] = {}
    for row in items:
        week = story_week(row)
        if week is None:
            continue
        for kind in {fact["kind"] for fact in row.get("facts", [])}:
            series.setdefault(FACT_KINDS.get(kind, kind), Counter())[week] += 1
    return series


def role_dimensions(
    items: Iterable[Row], roles: Mapping[str, str], dimensions: Mapping[str, str]
) -> list[Row]:
    """Who talks about which BRD dimension: stories per source role and dimension."""
    counts: Counter[tuple[str, str]] = Counter()
    for row in items:
        dimension = dimensions.get(row["dimension"], row["dimension"])
        for label in {roles.get(step["role"], step["role"]) for step in trail_of(row)}:
            counts[label, dimension] += 1
    labels = sorted({label for label, _ in counts})
    columns = sorted({dimension for _, dimension in counts})
    return [
        {"Nhóm nguồn": label, **{column: counts[label, column] for column in columns}}
        for label in labels
    ]


def spread(row: Row) -> dict[str, Any]:
    """Observed spread of one story across hosts, languages and days."""
    steps = trail_of(row)
    dated = [step for step in steps if observed_day(step)]
    first, last = (observed_day(dated[0]), observed_day(dated[-1])) if dated else (None, None)
    return {
        "hosts": len({step["host"] for step in steps}),
        "languages": sorted({step["language"] for step in steps}),
        "first": first,
        "last": last,
        "days": (last - first).days if first and last else None,
    }


def plain(text: str) -> str:
    """Case- and accent-insensitive text used to match the same entity or unit across weeks."""
    value = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
    return " ".join("".join(char for char in value if not unicodedata.combining(char)).split())


def numeric(value: str) -> int | None:
    """Whole numbers written with digit groups only, such as 3.500.000 or 1,400; else None.

    Decimals and words such as "3,5 triệu" are ambiguous across languages and return None,
    so no direction is shown for them.
    """
    text = value.strip().replace(" ", "")
    if re.fullmatch(r"\d+", text) or re.fullmatch(r"\d{1,3}(?:\.\d{3})+", text):
        return int(text.replace(".", ""))
    if re.fullmatch(r"\d{1,3}(?:,\d{3})+", text):
        return int(text.replace(",", ""))
    return None


def fact_key(row: Row, fact: Row, entities: EntityCatalog | None = None) -> tuple[str, ...]:
    entity = entities.canonical(fact["entity"], row["country"]) if entities else None
    return (
        row["domain_id"],
        row["country"],
        fact["kind"],
        f"id:{entity.id}" if entity else plain(fact["entity"]),
        plain(fact["unit"]),
    )


def new_fact_count(
    rows: list[Row],
    current: list[Row],
    entities: EntityCatalog | None = None,
) -> int:
    """Count verified fact keys first seen in each scope's currently published week."""
    weeks = {row["domain_id"]: row["week"] for row in current}
    prior = {
        fact_key(row, fact, entities)
        for row in unique_rows(rows)
        if row["domain_id"] in weeks and row["week"] < weeks[row["domain_id"]]
        for fact in row.get("facts", [])
        if fact["value"] != MISSING
    }
    present = {
        fact_key(row, fact, entities)
        for row in current
        for fact in row.get("facts", [])
        if fact["value"] != MISSING
    }
    return len(present - prior)


def fact_changes(
    rows: Iterable[Row],
    scope_names: Mapping[str, str],
    since: datetime | None = None,
    *,
    entities: EntityCatalog | None = None,
) -> list[Row]:
    """Facts whose value differs from the previous published week of the same scope.

    A fact matches another when scope, country, kind, entity and unit are the same after
    normalization. Report the latest week per scope by default, or all weeks published
    after `since`. Give a direction only for two single whole numbers in the same unit.
    """
    snapshots = unique_rows(list(rows))
    latest_week: dict[str, str] = {}
    for row in snapshots:
        latest_week[row["domain_id"]] = max(latest_week.get(row["domain_id"], ""), row["week"])
    observed: dict[tuple[str, ...], dict[str, list[tuple[Row, Row]]]] = {}
    for row in snapshots:
        for fact in row.get("facts", []):
            if fact["value"] == MISSING:
                continue
            key = fact_key(row, fact, entities)
            observed.setdefault(key, {}).setdefault(row["week"], []).append((fact, row))
    comparisons = []
    for key, weeks in observed.items():
        ordered = sorted(weeks)
        for previous, last in zip(ordered, ordered[1:], strict=False):
            if since is None:
                include = last == latest_week[key[0]]
            else:
                include = published_after(weeks[last][0][1], since)
            if include:
                comparisons.append((weeks, previous, last))
    result = []
    for weeks, previous, last in comparisons:
        after = sorted({fact["value"] for fact, _ in weeks[last]})
        before = sorted({fact["value"] for fact, _ in weeks[previous]})
        if after == before:
            continue
        direction = ""
        if len(after) == len(before) == 1:
            old, new = numeric(before[0]), numeric(after[0])
            if old is not None and new is not None and old != new:
                direction = "tăng" if new > old else "giảm"
        fact, row = weeks[last][0]
        prior_fact, prior = weeks[previous][0]
        entity = entities.canonical(fact["entity"], row["country"]) if entities else None
        result.append(
            {
                "kind": fact["kind"],
                "kind_label": FACT_KINDS.get(fact["kind"], fact["kind"]),
                "entity": entity.name if entity else fact["entity"],
                **({"entity_id": entity.id} if entity else {}),
                "unit": fact["unit"],
                "country": row["country"],
                "domain_id": row["domain_id"],
                "scope": scope_names.get(row["domain_id"], row["domain_id"]),
                "before": "; ".join(before),
                "after": "; ".join(after),
                "before_as_of": prior_fact["as_of"],
                "after_as_of": fact["as_of"],
                "before_week": previous,
                "after_week": last,
                "direction": direction,
                "row": row,
                "previous": prior,
            }
        )
    return sorted(result, key=lambda item: (item["scope"], item["kind_label"], item["entity"]))


def certainty(row: Row) -> str:
    if row["flags"]:
        return "Cần kiểm tra"
    return "Nhiều nguồn độc lập" if row.get("independent_sources", 0) > 1 else "Một nguồn"


def signal(kind: str, headline: str, row: Row, roles: Mapping[str, str], gap: str = "") -> Row:
    return {
        "kind": kind,
        "headline": headline,
        "title": row["title"],
        "summary": row["summary"],
        "links": list(row["links"]),
        "domain_id": row["domain_id"],
        "country": row["country"],
        "week": row["week"],
        "certainty": certainty(row),
        "evidence": evidence_text(row),
        "roles": sorted({roles.get(step["role"], step["role"]) for step in trail_of(row)}),
        "gap": gap,
        "version": story_version(row),
    }


def latest_new(rows: list[Row], since: datetime | None = None) -> list[Row]:
    """Stories first seen in the latest published week of their scope, best score first.

    With `since`, include first appearances from every week published after that moment.
    """
    snapshots = unique_rows(rows)
    if since is not None:
        known = {
            (row["domain_id"], row["story_id"]) for row in rows if not published_after(row, since)
        }
        new = []
        for row in sorted(snapshots, key=lambda item: item["week"]):
            key = (row["domain_id"], row["story_id"])
            if key not in known and published_after(row, since):
                new.append(row)
                known.add(key)
        return sorted(new, key=lambda row: -float(row.get("score", 0)))
    latest: dict[str, str] = {}
    for row in snapshots:
        latest[row["domain_id"]] = max(latest.get(row["domain_id"], ""), row["week"])
    current = [row for row in snapshots if row["week"] == latest[row["domain_id"]]]
    earlier = {
        (row["domain_id"], row["story_id"])
        for row in snapshots
        if row["week"] < latest[row["domain_id"]]
    }
    return sorted(
        [row for row in current if (row["domain_id"], row["story_id"]) not in earlier],
        key=lambda row: -float(row.get("score", 0)),
    )


def weekly_signals(
    rows: list[Row],
    scope_names: Mapping[str, str],
    topic_names: Mapping[str, str],
    roles: Mapping[str, str],
    limit: int,
    since: datetime | None = None,
    *,
    entities: EntityCatalog | None = None,
) -> list[Row]:
    """Rule-based notable items of the latest published week of each scope.

    Order: changed facts, new stories carried by several source groups or independent
    sources, new price or policy facts, then the topic with the most new stories. Each story
    appears at most once. Nothing is inferred beyond the published fields. With `since`, only
    snapshots published after that moment are used, which is how the absence digest (A2)
    reuses the same rules; outputs that omit it keep their previous result.
    """
    new = latest_new(rows, since)
    found: list[Row] = []
    for change in fact_changes(rows, scope_names, since, entities=entities):
        trend = f" ({change['direction']})" if change["direction"] else ""
        dated = MISSING not in (change["before_as_of"], change["after_as_of"])
        found.append(
            signal(
                "Số liệu thay đổi",
                f"{change['entity']} · {change['country']}: {change['before']} → "
                f"{change['after']} {change['unit']}{trend}, so với tuần "
                f"{week_range(change['before_week'])}",
                change["row"],
                roles,
                "" if dated else "Thiếu thời điểm áp dụng của một trong hai giá trị",
            )
        )
    for row in new:
        groups = {step["role"] for step in trail_of(row)}
        sources = max(len(groups), int(row.get("independent_sources", 0)))
        if sources > 1:
            found.append(
                signal(
                    "Nhiều nguồn cùng đưa",
                    f"{row['title']} · {sources} nguồn hoặc nhóm nguồn",
                    row,
                    roles,
                )
            )
    for row in new:
        fact = next(
            (item for item in row.get("facts", []) if item["kind"] in {"price", "policy"}), None
        )
        if fact is not None:
            incomplete = MISSING in (fact["unit"], fact["as_of"])
            found.append(
                signal(
                    f"{FACT_KINDS[fact['kind']]} mới",
                    f"{fact['entity']} · {row['country']}: {fact['value']} {fact['unit']}"
                    f" · áp dụng {fact['as_of']}",
                    row,
                    roles,
                    "Thiếu đơn vị hoặc thời điểm áp dụng" if incomplete else "",
                )
            )
    counts = Counter(
        (row["week"] if since is not None else "", f"{row['domain_id']}/{code}")
        for row in new
        for code in row["topics"]
        if f"{row['domain_id']}/{code}" in topic_names
    )
    for (week, topic), count in counts.most_common(1):
        if count > 1:
            scope, code = topic.split("/", 1)
            used = {item["version"] for item in found}
            sample = next(
                (
                    row
                    for row in new
                    if row["domain_id"] == scope
                    and code in row["topics"]
                    and story_version(row) not in used
                    and (not week or row["week"] == week)
                ),
                None,
            )
            if sample is not None:
                headline = f"{topic_names[topic]}: {count} tin mới"
                found.append(signal("Chủ đề có nhiều tin mới", headline, sample, roles))
    unique: dict[tuple[str, str, str], Row] = {}
    for item in found:
        unique.setdefault(item["version"], item)
    return list(unique.values())[:limit]


def report_signals(
    rows: list[Row],
    config: Configuration,
    since: datetime | None = None,
    limit: int | None = None,
    *,
    entities: EntityCatalog | None = None,
) -> list[Row]:
    """Notable items with configured names, roles and limit; shared by every output."""
    return weekly_signals(
        rows,
        {pack.domain_id: pack.name for pack in config.domains},
        {topic.id: topic.name for topic in catalogue(config).values()},
        load_codebook().source_roles,
        config.pipeline.delivery.signals_in_report if limit is None else limit,
        since,
        entities=entities,
    )


def hot_stories(rows: list[Row], days: int, limit: int, timezone: str = "UTC") -> list[Row]:
    """Stories of the displayed periods dated within `days` before the latest period.

    Ordered by distinct source roles, then independent sources, then newest date. This is a
    display order only; it never changes the ranking score. The window ends at the latest
    period rather than today, so a stale store still shows its most recent stories.
    """
    current = latest_versions(row for row in rows if row["current"])
    if not current:
        return []
    zone = ZoneInfo(timezone)
    end = max(datetime.fromisoformat(row["period_at"]).astimezone(zone).date() for row in current)
    start = end - timedelta(days=days - 1)
    dated = [
        (row, published)
        for row in current
        if (published := day(row["published_date"])) and start <= published <= end
    ]
    dated.sort(
        key=lambda item: (
            -len({step["role"] for step in trail_of(item[0])}),
            -int(item[0].get("independent_sources", 0)),
            -item[1].toordinal(),
        )
    )
    result: list[Row] = []
    seen: set[str] = set()
    for row, _ in dated:
        if row["story_id"] not in seen:
            seen.add(row["story_id"])
            result.append(row)
    return result[:limit]
