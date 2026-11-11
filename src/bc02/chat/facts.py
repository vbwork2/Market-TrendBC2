"""Counts for trend, period comparison and report questions, computed from published rows.

The language model never counts: it only rephrases these facts and must cite them. Trend
labels come from the E6 rule in trends.py, so fewer observed weeks means counts only.
"""

from collections import Counter
from collections.abc import Sequence
from typing import Any

from bc02.config import Configuration, DomainPack
from bc02.pipeline.trends import topic_signals, unique_rows, weekly_topic_counts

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
            f"{pack.name}: có {len(weeks)} kỳ đã xuất bản. Nhãn Tăng/Giảm chỉ được gắn khi có "
            f"ít nhất {settings.min_observed_weeks} kỳ."
        )
        shown = weeks[-settings.min_observed_weeks :]
        for label, per_week in weekly_topic_counts(rows, pack.domain_id, config).items():
            series = ", ".join(f"tuần {week}: {per_week.get(week, 0)} tin" for week in shown)
            signal = signals.get((pack.domain_id, label))
            status = f" Trạng thái: {signal['status']}." if signal else ""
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
                f"{pack.name} · tuần {week}: {len(items)} tin; theo chiều: "
                f"{breakdown(items, 'dimension', labels)}; theo chủ đề: "
                f"{topic_breakdown(items, pack)}; theo quốc gia: {breakdown(items, 'country', {})}."
            )
        before = {row["story_id"] for row in by_week[previous]}
        new = [row for row in by_week[latest] if row["story_id"] not in before]
        facts.append(
            f"{pack.name}: tuần {latest} có {len(new)} tin mới so với tuần {previous} và "
            f"{len(by_week[latest]) - len(new)} tin đã có từ tuần {previous}."
        )
        stories += top(new)
    return facts, stories


def report_facts(
    rows: Rows, config: Configuration, domain_ids: Sequence[str], weeks: Sequence[str]
) -> tuple[list[str], Rows]:
    labels = config.pipeline.dimension_labels
    facts: list[str] = []
    stories: Rows = []
    for pack in scoped_packs(config, domain_ids):
        scoped = [row for row in unique_rows(rows) if row["domain_id"] == pack.domain_id]
        period = [row for row in scoped if str(row["week"]) in weeks] if weeks else []
        period = period or [row for row in scoped if row["current"]]
        if not period:
            facts.append(f"{pack.name}: chưa có kỳ nào đạt publish gate.")
            continue
        week = ", ".join(sorted({str(row["week"]) for row in period}))
        facts.append(
            f"{pack.name} · kỳ tuần {week}: {len(period)} tin đã xuất bản, "
            f"{sum(bool(row['flags']) for row in period)} tin gắn cờ Cần kiểm tra; theo chiều: "
            f"{breakdown(period, 'dimension', labels)}; theo quốc gia: "
            f"{breakdown(period, 'country', {})}."
        )
        stories += top(period)
    return facts, stories
