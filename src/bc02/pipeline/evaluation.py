"""Local, versioned evaluation inputs with provenance; AI labels never become human truth."""

import hashlib
import json
import random
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Literal
from zoneinfo import ZoneInfo

from pydantic import Field, model_validator
from sqlalchemy import Engine

from bc02.config import Configuration, StrictModel
from bc02.pipeline.eda import load_snapshot, missing, parse_date


class ReferenceLabel(StrictModel):
    relevance: int = Field(ge=0, le=3, strict=True)
    evidence: str = Field(min_length=1, max_length=500)
    annotator: str = Field(min_length=1)
    rubric_version: str = Field(min_length=1)
    origin: Literal["human"]


class EvaluationItem(StrictModel):
    document_id: str
    content_hash: str
    url: str
    source_id: str
    title: str
    language: str
    collected_at: datetime
    published_at: str | None
    cohort: Literal["legacy", "metadata_incomplete", "unassigned"]
    event_id: str
    event_origin: Literal["content_hash", "human"] = "content_hash"
    split: Literal["legacy", "unassigned", "train_dev", "test", "boundary", "outside"]
    label_origin: Literal["none", "human"] = "none"
    expected_output: dict[str, ReferenceLabel] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_origin(self) -> "EvaluationItem":
        if bool(self.expected_output) != (self.label_origin == "human"):
            raise ValueError("Reference labels must have explicit human provenance")
        return self


def signature(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def apply_splits(items: list[EvaluationItem], config: Configuration) -> None:
    settings = config.pipeline.evaluation
    if settings.corpus_start is None:
        return
    start = datetime.combine(
        settings.corpus_start, datetime.min.time(), ZoneInfo(config.pipeline.timezone)
    )
    boundary = start + timedelta(weeks=settings.train_weeks)
    end = boundary + timedelta(weeks=settings.test_weeks)
    groups: dict[str, list[EvaluationItem]] = defaultdict(list)
    for item in items:
        if item.cohort == "legacy":
            item.split = "legacy"
            continue
        item.split = (
            "outside"
            if not start <= item.collected_at < end
            else ("train_dev" if item.collected_at < boundary else "test")
        )
        groups[item.event_id].append(item)
    for members in groups.values():
        if len({item.split for item in members}) > 1:
            for item in members:
                item.split = "boundary"


def prepare_evaluation(engine: Engine, config: Configuration) -> Path:
    snapshot = load_snapshot(engine)
    settings = config.pipeline.evaluation
    all_items: list[EvaluationItem] = []
    for raw in snapshot["documents"]:
        details = raw["details"] or {}
        collected = parse_date(snapshot["runs"][raw["run_id"]]["started_at"])
        assert collected is not None
        cohort: Literal["legacy", "metadata_incomplete", "unassigned"] = (
            "legacy"
            if collected.astimezone(ZoneInfo(config.pipeline.timezone)).date()
            < (config.pipeline.eda.legacy_before)
            else "metadata_incomplete"
            if any(missing(details.get(key)) for key in ("title", "language", "published"))
            else "unassigned"
        )
        all_items.append(
            EvaluationItem(
                document_id=raw["id"],
                content_hash=raw["content_hash"],
                url=raw["canonical_url"],
                source_id=raw["source_id"],
                title=str(details.get("title") or "")[:500],
                language=str(details.get("language") or "[Chưa có thông tin]"),
                collected_at=collected,
                published_at=details.get("published"),
                cohort=cohort,
                event_id="hash:" + raw["content_hash"],
                split="legacy" if cohort == "legacy" else "unassigned",
            )
        )
    # Assign all event boundaries before sampling, so an omitted member cannot hide leakage.
    apply_splits(all_items, config)
    groups: dict[str, list[EvaluationItem]] = defaultdict(list)
    for item in all_items:
        groups[f"{item.cohort}:{item.source_id}"].append(item)
    rng = random.Random(settings.random_seed)
    for pool in groups.values():
        pool.sort(key=lambda item: item.document_id)
        rng.shuffle(pool)
    selected: list[EvaluationItem] = []
    while groups and len(selected) < settings.max_documents:
        for key in sorted(list(groups)):
            selected.append(groups[key].pop())
            if not groups[key]:
                del groups[key]
            if len(selected) >= settings.max_documents:
                break
    payload = [
        item.model_dump(mode="json") for item in sorted(selected, key=lambda row: row.document_id)
    ]
    version = signature({"items": payload, "config": config.model_dump(mode="json")})
    directory = settings.output_dir / "datasets" / version
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "items.jsonl"
    content = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in payload)
    if path.exists() and path.read_text(encoding="utf-8") != content:
        raise ValueError("Dataset version is immutable")
    path.write_text(content, encoding="utf-8")
    (directory / "manifest.json").write_text(
        json.dumps(
            {
                "version": version,
                "documents": len(selected),
                "corpus_documents": len(all_items),
                "seed": settings.random_seed,
                "label_origin": "none",
                "sampling": "round_robin_source_cohort",
                "full_text_exported": False,
                "corpus_start": str(settings.corpus_start),
                "event_grouping": "Exact content hash only; other reposts/translations "
                "need reviewed event IDs",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return path


def load_items(path: Path, config: Configuration) -> list[EvaluationItem]:
    items = [
        EvaluationItem.model_validate_json(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if len({item.document_id for item in items}) != len(items):
        raise ValueError("Duplicate document in evaluation dataset")
    scopes = {pack.domain_id for pack in config.domains if pack.status == "active"}
    for item in items:
        if set(item.expected_output) - scopes:
            raise ValueError("Unknown reference scope")
        if item.collected_at.tzinfo is None:
            raise ValueError("Evaluation collection time must include a timezone")
    splits: dict[str, set[str]] = defaultdict(set)
    for item in items:
        splits[item.event_id].add(item.split)
    if any("test" in values and "train_dev" in values for values in splits.values()):
        raise ValueError("Event leakage between train/dev and test")
    return items


def import_reference_labels(dataset: Path, labels: Path, config: Configuration) -> Path:
    """Create a new immutable version, leaving AI predictions and the input version intact."""
    items = load_items(dataset, config)
    by_id = {item.document_id: item for item in items}
    allowed_scopes = {pack.domain_id for pack in config.domains if pack.status == "active"}
    seen: set[tuple[str, str]] = set()
    for line in labels.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        document_id, scope = row["document_id"], row["scope"]
        if document_id not in by_id or scope not in allowed_scopes or (document_id, scope) in seen:
            raise ValueError("Unknown or duplicate reference item/scope")
        seen.add((document_id, scope))
        reference = ReferenceLabel.model_validate(row["label"])
        item = by_id[document_id]
        item.expected_output[scope] = reference
        item.label_origin = "human"
        if row.get("event_id"):
            item.event_id, item.event_origin = row["event_id"], "human"
    apply_splits(items, config)
    payload = [item.model_dump(mode="json") for item in items]
    directory = config.pipeline.evaluation.output_dir / "datasets" / signature(payload)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "items.jsonl"
    target.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in payload), encoding="utf-8"
    )
    return target
