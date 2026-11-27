"""Counts for trend, period comparison and report questions, computed from published rows.

The language model never counts: it only rephrases these facts and must cite them. Trend
labels come from the E6 rule in trends.py, so fewer observed weeks means counts only.
"""

import re
from collections import Counter
from collections.abc import Callable, Sequence
from typing import Any

from bc02.config import Configuration, DomainPack
from bc02.pipeline.insights import (
    fact_changes,
    fact_date_label,
    fact_rows,
    latest_versions,
    numeric,
    plain,
)
from bc02.pipeline.topic_profiles import story_version
from bc02.pipeline.trends import topic_signals, unique_rows, week_range, weekly_topic_counts

STORIES_PER_SCOPE = 5

Rows = list[dict[str, Any]]


def scoped_packs(config: Configuration, domain_ids: Sequence[str]) -> list[DomainPack]:
    return [p for p in config.domains if not domain_ids or p.domain_id in domain_ids]


def breakdown(rows: Rows, field: str, labels: dict[str, str]) -> str:
    counts = Counter(labels.get(str(row[field]), str(row[field])) for row in rows)
    return ", ".join(f"{label}: {count}" for label, count in counts.most_common()) or "0"


def topic_breakdown(rows: Rows, pack: DomainPack) -> str:
    counts = Counter(pack.topics.get(topic, topic) for row in rows for topic in row["topics"])
    return ", ".join(f"{label}: {count}" for label, count in counts.most_common()) or "0"


def top(rows: Rows) -> Rows:
    return sorted(rows, key=lambda row: (not row["selected"], -row["score"]))[:STORIES_PER_SCOPE]


def trend_facts(
    rows: Rows, config: Configuration, domain_ids: Sequence[str]
) -> tuple[list[str], Rows]:
    settings = config.pipeline.trends
    facts: list[str] = []
    stories: Rows = []
    signals = {(s["domain_id"], s["label"]): s for s in topic_signals(rows, config)}
    for pack in scoped_packs(config, domain_ids):
        scoped = [row for row in unique_rows(rows) if row["domain_id"] == pack.domain_id]
        weeks = sorted({str(row["week"]) for row in scoped})
        if not weeks:
            continue
        facts.append(
            f"{pack.name}: có {len(weeks)} kỳ đã xuất bản. Nhãn Tăng/Giảm so tỷ trọng chủ đề "
            f"trong tin của scope và chỉ được gắn khi có ít nhất {settings.min_observed_weeks} kỳ."
        )
        shown = weeks[-settings.min_observed_weeks :]
        for label, per_week in weekly_topic_counts(rows, pack.domain_id, config).items():
            series = ", ".join(
                f"tuần {week_range(week)}: {per_week.get(week, 0)} tin" for week in shown
            )
            signal = signals.get((pack.domain_id, label))
            status = (
                f" Trạng thái: {signal['status']} (tỷ trọng {signal['share']:g}% so với "
                f"{signal['baseline_share']:g}% kỳ nền)."
                if signal
                else ""
            )
            facts.append(f"{pack.name} · chủ đề {label}: {series}.{status}")
        stories += top([row for row in scoped if str(row["week"]) == weeks[-1]])
    return facts, stories


def compare_facts(
    rows: Rows, config: Configuration, domain_ids: Sequence[str], weeks: Sequence[str]
) -> tuple[list[str], Rows]:
    labels = config.pipeline.dimension_labels
    facts: list[str] = []
    stories: Rows = []
    for pack in scoped_packs(config, domain_ids):
        scoped = [row for row in unique_rows(rows) if row["domain_id"] == pack.domain_id]
        observed = sorted({str(row["week"]) for row in scoped})
        chosen = [week for week in observed if week in weeks] if weeks else observed
        if len(chosen) < 2:
            facts.append(f"{pack.name}: chưa đủ 2 kỳ đã xuất bản để so sánh.")
            continue
        previous, latest = chosen[-2], chosen[-1]
        by_week = {
            week: [row for row in scoped if str(row["week"]) == week] for week in chosen[-2:]
        }
        for week, items in by_week.items():
            facts.append(
                f"{pack.name} · tuần {week_range(week)}: {len(items)} tin; theo chiều: "
                f"{breakdown(items, 'dimension', labels)}; theo chủ đề: "
                f"{topic_breakdown(items, pack)}; theo quốc gia: {breakdown(items, 'country', {})}."
            )
        before = {row["story_id"] for row in by_week[previous]}
        new = [row for row in by_week[latest] if row["story_id"] not in before]
        facts.append(
            f"{pack.name}: tuần {week_range(latest)} có {len(new)} tin mới và "
            f"{len(by_week[latest]) - len(new)} tin đã có từ tuần {week_range(previous)}."
        )
        stories += top(new)
    return facts, stories


def period_rows(scoped: Rows, weeks: Sequence[str]) -> Rows:
    """Rows of the requested weeks, or of the current snapshot when no week is given."""
    if weeks:
        return [row for row in scoped if str(row["week"]) in weeks]
    return [row for row in scoped if row["current"]] or scoped


def report_counts(
    rows: Rows, config: Configuration, domain_ids: Sequence[str], weeks: Sequence[str]
) -> list[dict[str, Any]]:
    """The counts of report_facts as numeric fields, so each group can be checked and charted."""
    result = []
    for pack in scoped_packs(config, domain_ids):
        scoped = [row for row in unique_rows(rows) if row["domain_id"] == pack.domain_id]
        period = period_rows(scoped, weeks)
        if not period:
            continue
        countries = Counter(str(row["country"]) for row in period)
        topics = Counter(pack.topics.get(topic, topic) for row in period for topic in row["topics"])
        result.append(
            {
                "scope": pack.domain_id,
                "weeks": sorted({str(row["week"]) for row in period}),
                "total": len(period),
                "by_country": dict(countries.most_common()),
                "by_topic": dict(topics.most_common()),
                "note": "by_country cộng lại bằng total. Một tin có thể thuộc nhiều chủ đề.",
            }
        )
    return result


def report_facts(
    rows: Rows, config: Configuration, domain_ids: Sequence[str], weeks: Sequence[str]
) -> tuple[list[str], Rows]:
    labels = config.pipeline.dimension_labels
    facts: list[str] = []
    stories: Rows = []
    for pack in scoped_packs(config, domain_ids):
        scoped = [row for row in unique_rows(rows) if row["domain_id"] == pack.domain_id]
        period = period_rows(scoped, weeks)
        if not period:
            facts.append(f"{pack.name}: chưa có kỳ nào đạt publish gate.")
            continue
        weeks_shown = ", ".join(
            week_range(week) for week in sorted({row["week"] for row in period})
        )
        facts.append(
            f"{pack.name} · tuần {weeks_shown}: {len(period)} tin đã xuất bản, "
            f"{sum(bool(row['flags']) for row in period)} tin gắn cờ Cần kiểm tra; theo chiều: "
            f"{breakdown(period, 'dimension', labels)}; theo quốc gia: "
            f"{breakdown(period, 'country', {})}."
        )
        stories += top(period)
    return facts, stories


# Entity words too common to tell one fact from another.
COMMON_WORDS = {"cua", "cac", "nhung", "trong", "dich", "vu", "goi", "gia", "nam", "thang"}
# A question across countries ("các quốc gia", "nước nào", "so sánh các nước"), in plain text.
CROSS_COUNTRY = re.compile(
    r"\b(?:cac (?:quoc gia|nuoc|thi truong)|(?:quoc gia|nuoc|thi truong) (?:nao|khac)"
    r"|nhieu (?:quoc gia|nuoc|thi truong)|giua cac (?:quoc gia|nuoc|thi truong))\b"
)


def spread_by_country[T](items: Sequence[T], country: Callable[[T], str], pool: int) -> list[T]:
    """The best item of each country first, then the next of each, within the top pool items.

    Audit 26/11/2026: "Các quốc gia khác có số liệu chính sách và hỗ trợ nào…" got only Korean
    stories and figures because Korea holds most published policy stories, although Taiwan and
    Japan had published policies. Items past the pool keep their rank.
    """
    queues: dict[str, list[T]] = {}
    for item in items[:pool]:
        queues.setdefault(country(item), []).append(item)
    spread: list[T] = []
    while any(queues.values()):
        for queue in queues.values():
            if queue:
                spread.append(queue.pop(0))
    return [*spread, *items[pool:]]


STORY_COUNT = re.compile(r"\b(?:dem|tong|bao nhieu|so luong|so) (?:so )?(?:tin|bai)\b")
COUNT_END = re.compile(
    r"(?:\s+(?:(?:va gom nhung|theo tung|theo) (?:nuoc|quoc gia)(?: nao)?"
    r"|va bao nhieu tin theo quoc gia))?[?.!\s]*"
)


def count_only(question: str) -> bool:
    """Recognize a closed count question before bypassing the coverage review."""
    query = plain(question)
    query = re.sub(
        r"^(?:trong |o )?(?:ky|tuan)(?: bao cao)?(?: bat dau)?(?: tu| ngay)? "
        r"\d{1,4}[-/]\d{1,2}[-/]\d{1,4},\s*",
        "",
        query,
    )
    query = re.sub(
        r"(?: da (?:xuat ban|publish))?[?!. ]+chi can (?:tong|tong so)[?!. ]*$", "", query
    )
    match = STORY_COUNT.search(query)
    return bool(
        match
        and not re.search(r"[,?;.!]|\b(?:va|roi|kem|dong thoi)\b", query[: match.start()])
        and COUNT_END.fullmatch(query[match.end() :])
    )


def fact_kinds(query: str, config: Configuration) -> set[str]:
    text = plain(query)
    return {
        kind
        for kind, terms in config.pipeline.chatbot.fact_kind_terms.items()
        if any(re.search(rf"(?<!\w){re.escape(plain(term))}(?!\w)", text) for term in terms)
    }


def fact_line(fact: dict[str, Any]) -> str:
    return (
        f"Số liệu đã kiểm chứng · {fact['scope']} · {fact['country']} · {fact['kind_label']} · "
        f"{fact['entity']}: {fact['value']} {fact['unit']} · "
        f"{fact_date_label(fact['kind'])} {fact['as_of']} · "
        f"tin: {fact['title']}"
    )


def supplement_facts(
    rows: Rows,
    context: Rows,
    extra: Rows,
    config: Configuration,
    *,
    spread: bool = False,
) -> tuple[list[str], list[tuple[str, tuple[str, str, str]]], list[str]]:
    """More published figures for a news answer (facts-v1, 27/11/2026).

    Retrieval ranks up to story_top_k stories but only chunk_top_k become full cards. The
    verified figures of the next ranked stories in extra join as short fact lines, in rank
    order and spread by country for a cross-country question. Changes from the previous
    published week are computed by code for the figures of every story in the answer's
    context; two whole numbers in the same unit also get their difference. Returns the fact
    lines, their source origins and the change lines.
    """
    chat = config.pipeline.chatbot
    names = {pack.domain_id: pack.name for pack in config.domains}
    # By story, not version: the same story published in another run repeats its card's figures.
    shown = {str(row["story_id"]) for row in context}
    rank = {story_version(row): index for index, row in enumerate(latest_versions(extra))}
    candidates = [
        fact
        for fact in fact_rows(extra, names)
        if fact["version"] in rank and fact["version"][1] not in shown and not fact["incomplete"]
    ]
    candidates.sort(key=lambda fact: rank[fact["version"]])
    if spread:
        candidates = spread_by_country(candidates, lambda f: str(f["country"]), len(candidates))
    chosen = candidates[: chat.fact_supplement_items]
    lines = [fact_line(fact) for fact in chosen]
    origins = [(str(fact["url"]), fact["version"]) for fact in chosen]
    keys = {
        (fact["kind"], plain(fact["entity"]), fact["country"])
        for fact in [*fact_rows(context, names), *chosen]
    }
    changes = []
    for change in fact_changes(rows, names):
        if (change["kind"], plain(change["entity"]), change["country"]) not in keys:
            continue
        before, after = numeric(str(change["before"])), numeric(str(change["after"]))
        gap = (
            # Vietnamese digit groups, as the published values are written.
            f", chênh lệch {f'{abs(after - before):,}'.replace(',', '.')} {change['unit']}"
            if before is not None and after is not None and before != after
            else ""
        )
        changes.append(
            f"Số liệu thay đổi · {change['scope']} · {change['country']} · {change['entity']}: "
            f"{change['before']} (tuần {week_range(change['before_week'])}) → {change['after']} "
            f"{change['unit']} (tuần {week_range(change['after_week'])})"
            + (f", {change['direction']}" if change["direction"] else "")
            + gap
        )
    return lines, origins, changes


def fact_lookup(
    rows: Rows,
    config: Configuration,
    query: str,
    *,
    origins: list[tuple[str, tuple[str, str, str]]] | None = None,
    spread: bool = False,
) -> tuple[list[str], Rows]:
    """Verified facts that match the question's fact kinds or named entities, as cited lines.

    Rows are already narrowed to the resolved scopes, countries and weeks. An empty result
    means no fact matched, and the caller falls back to the usual news search.
    """
    chat = config.pipeline.chatbot
    names = {pack.domain_id: pack.name for pack in config.domains}
    text = plain(query)
    words = set(text.split())
    kinds = fact_kinds(query, config)

    def overlap(fact: dict[str, Any]) -> int:
        # Entity names only: story titles share common words with almost any question.
        tokens = set(plain(fact["entity"]).split()) - COMMON_WORDS
        return len({token for token in tokens if len(token) > 2} & words)

    def title_overlap(fact: dict[str, Any]) -> int:
        # Breaks ties toward the story that names the place or program the user asked about.
        tokens = set(plain(fact["title"]).split()) - COMMON_WORDS
        return len({token for token in tokens if len(token) > 2} & words)

    every = fact_rows(rows, names)
    named = [fact for fact in every if overlap(fact) > 0]
    if named:
        # A guessed fact kind only ranks: it must not drop the fact about the named entity.
        candidates = named
    else:
        candidates = [fact for fact in every if kinds and fact["kind"] in kinds]
    scored = sorted(
        candidates,
        key=lambda fact: (-overlap(fact), -title_overlap(fact), fact["kind"] not in kinds),
    )
    # Across countries, only figures of the asked kinds take part, all of them: a pool of the
    # top hits kept only Korea and Japan for the user's example, and name matches alone pulled
    # in unrelated kinds from other countries (26/11/2026).
    if spread and chat.country_spread_pool:
        pool = [fact for fact in scored if fact["kind"] in kinds] if kinds else scored
        scored = spread_by_country(pool, lambda fact: str(fact["country"]), len(pool))
    chosen = scored[: chat.max_fact_items]
    if not chosen:
        return [], []
    lines = [fact_line(fact) for fact in chosen]
    if origins is not None:
        origins.extend((fact["url"], fact["version"]) for fact in chosen)
    keys = {(fact["kind"], plain(fact["entity"]), fact["country"]) for fact in chosen}
    lines += [
        f"Số liệu thay đổi · {change['scope']} · {change['country']} · {change['entity']}: "
        f"{change['before']} (tuần {week_range(change['before_week'])}) → {change['after']} "
        f"{change['unit']} (tuần {week_range(change['after_week'])})"
        + (f", {change['direction']}" if change["direction"] else "")
        for change in fact_changes(rows, names)
        if (change["kind"], plain(change["entity"]), change["country"]) in keys
    ]
    # Story cards follow the fact ranking, so the story behind the best match comes first.
    rank = {
        version: index for index, version in reversed(list(enumerate(f["version"] for f in chosen)))
    }
    stories = [row for row in latest_versions(rows) if story_version(row) in rank]
    stories.sort(key=lambda row: (rank[story_version(row)], -float(row["score"])))
    return lines, stories[: chat.chunk_top_k]
