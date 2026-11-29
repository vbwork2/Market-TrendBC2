"""Build topic read models from published story snapshots and their verified claims."""

import json
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from hashlib import sha256
from typing import Any

from bc02.config import Configuration
from bc02.pipeline.trends import snapshot_key, unique_rows

Row = dict[str, Any]
StoryVersion = tuple[str, str, str]
METHOD = "domain-taxonomy-v1"
START = "Mốc bắt đầu"
NEW = "Tin mới trong dữ liệu xuất bản"
UPDATED = "Nội dung tin được cập nhật"


@dataclass(frozen=True)
class Topic:
    id: str
    scope: str
    code: str
    name: str
    scope_name: str
    aliases: tuple[str, ...]
    description: str
    taxonomy_version: str


@dataclass(frozen=True)
class Change:
    topic: Topic
    row: Row
    kind: str
    previous: Row | None
    comparison_week: str | None

    @property
    def revision(self) -> str:
        return fingerprint(self.row)


def catalogue(config: Configuration) -> dict[str, Topic]:
    return {
        f"{pack.domain_id}/{code}": Topic(
            f"{pack.domain_id}/{code}",
            pack.domain_id,
            code,
            name,
            pack.name,
            tuple(pack.topic_aliases.get(code, [])),
            pack.topic_descriptions.get(
                code, f"Theo dõi {name.lower()} trong phạm vi {pack.name}."
            ),
            METHOD,
        )
        for pack in config.domains
        if pack.status == "active"
        for code, name in pack.topics.items()
    }


def story_version(row: Row) -> StoryVersion:
    return str(row["domain_id"]), str(row["story_id"]), str(row["run_id"])


def fingerprint(row: Row, *, source: bool = True) -> str:
    original = row.get("original", {})
    fields = (
        "title",
        "summary",
        "published_date",
        "links",
        "flags",
        "topics",
        "claims",
        "highlights",
        "contradictions",
    )
    content = {key: original.get(key, row.get(key)) for key in fields}
    for key in ("links", "flags", "topics"):
        content[key] = sorted(set(content[key] or []))
    if content["claims"]:
        content["claims"] = sorted(
            content["claims"],
            key=lambda claim: (claim["source_url"], claim["field"], claim["text"]),
        )
    if source:
        content["source_revision"] = sorted(row.get("article_ids", []))
    return sha256(json.dumps(content, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def known_by(rows: Iterable[Row], cutoff: datetime) -> list[Row]:
    """Legacy snapshots without a confirmed commit time cannot prove historical visibility."""
    return [
        row
        for row in rows
        if (published := row.get("snapshot_published_at"))
        and datetime.fromisoformat(published).astimezone(UTC) <= cutoff
    ]


def day(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def timeline_date(row: Row) -> tuple[str, date | None]:
    for field, label in (
        ("published_date", "Ngày bài đăng"),
        ("collected_date", "Ngày phát hiện"),
    ):
        if value := day(row.get(field)):
            return label, value
    return "Chưa xác định thời điểm", None


def matching(topic: Topic, row: Row) -> bool:
    return row["domain_id"] == topic.scope and topic.code in row["topics"]


def timeline(rows: Iterable[Row], topic: Topic | None = None) -> list[Row]:
    """Use one version per story across selected snapshots. Each entry is a news item."""
    versions: dict[str, Row] = {}
    for row in sorted(rows, key=snapshot_key, reverse=True):
        if topic is None or matching(topic, row):
            versions.setdefault(str(row["story_id"]), row)
    return sorted(
        versions.values(),
        key=lambda row: (timeline_date(row)[1] or date.min, snapshot_key(row)),
        reverse=True,
    )


def changes(
    rows: list[Row],
    topics: Iterable[Topic],
    targets: list[Row],
    *,
    compare_week: str | None = None,
) -> list[Change]:
    """Compare each target to the last known story version in earlier observed periods."""
    history = unique_rows(rows)
    by_scope: dict[str, list[Row]] = {}
    for row in sorted(history, key=snapshot_key, reverse=True):
        by_scope.setdefault(row["domain_id"], []).append(row)
    result = []
    for topic in topics:
        current = [row for row in targets if matching(topic, row)]
        if not current:
            continue
        # Targets are a single snapshot per scope, selected before presentation filters.
        week = current[0]["week"]
        earlier = [
            row
            for row in by_scope[topic.scope]
            if row["week"] < week and (compare_week is None or row["week"] <= compare_week)
        ]
        previous_week = earlier[0]["week"] if earlier else None
        previous: dict[str, Row] = {}
        for row in earlier:
            previous.setdefault(row["story_id"], row)
        for row in current:
            before = previous.get(row["story_id"])
            if before is not None:
                has_versions = bool(before.get("article_ids") and row.get("article_ids"))
                if fingerprint(before, source=has_versions) == fingerprint(
                    row, source=has_versions
                ):
                    continue
            kind = START if not previous_week else UPDATED if before is not None else NEW
            result.append(Change(topic, row, kind, before, previous_week))
    return sorted(result, key=lambda item: snapshot_key(item.row), reverse=True)


def evidence_rows(row: Row) -> list[Row]:
    """Project claims without returning stored source quotes or guessing a source for a claim."""
    if row.get("claims"):
        return [
            {"text": claim["text"], "links": [claim["source_url"]], "conditions": claim["field"]}
            for claim in row["claims"]
        ]
    return [{"text": row["summary"], "links": row["links"], "conditions": "Tóm tắt của mốc tin"}]
