"""Build a local review set from published links and stored article embeddings."""

import csv
import math
import random
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.adapters.clients import MISSING
from bc02.config import Configuration
from bc02.dashboard.repository import published_rows
from bc02.db.models import Article, CrawlRun, RawDocument
from bc02.pipeline.entities import load_entities
from bc02.pipeline.insights import plain
from bc02.pipeline.topic_profiles import Row, day
from bc02.pipeline.translation import needs_translation

PAIR_COUNT = 200
MIN_CROSS_LANGUAGE = 80
PAIR_PATH = Path("data/labels/cluster_pairs.csv")


@dataclass(frozen=True)
class ClusterArticle:
    id: str
    title: str
    summary: str
    language: str
    published: date | None
    url: str
    vector: list[float]
    anchors: frozenset[tuple[str, ...]] = frozenset()


def load_cluster_articles(
    engine: Engine, config: Configuration, fixture: bool = False
) -> list[ClusterArticle]:
    rows = published_rows(engine, fixture, include_history=True, evidence=True)
    catalog = load_entities(config)
    snapshots: dict[tuple[str, str], Row] = {}
    for row in sorted(rows, key=lambda item: (item["period_at"], item["score"]), reverse=True):
        for link in row["links"]:
            snapshots.setdefault((row["story_id"], link), row)
    result = []
    seen = set()
    with Session(engine) as session:
        documents = session.execute(
            select(Article, RawDocument.canonical_url)
            .join(RawDocument, RawDocument.id == Article.id)
            .join(CrawlRun, CrawlRun.id == RawDocument.run_id)
            .where(CrawlRun.fixture == fixture)
            .order_by(RawDocument.last_seen_at.desc(), Article.id)
        )
        for article, url in documents:
            snapshot = snapshots.get((article.story_id, url))
            language = article.language.lower().split("-", 1)[0]
            if snapshot is None or url in seen or not language or language in {"und", "unknown"}:
                continue
            row = snapshot
            vector = [float(value) for value in article.embedding]
            if (
                len(vector) != config.pipeline.embedding["dimensions"]
                or not any(vector)
                or not all(math.isfinite(value) for value in vector)
            ):
                continue
            summary = str(row["summary"])
            if needs_translation(
                summary, row["language"], config.pipeline.llm.max_foreign_script_ratio
            ):
                summary = MISSING
            anchors: set[tuple[str, ...]] = set()
            for claim in row.get("claims", []):
                match = re.fullmatch(r"facts\.([0-9]+)\.(entity|value)", claim["field"])
                if claim["source_url"] != url or not match:
                    continue
                index, field = int(match[1]), match[2]
                facts = row.get("facts", [])
                if index >= len(facts):
                    continue
                fact = facts[index]
                if field == "entity" and (
                    entity := catalog.canonical(fact["entity"], row["country"])
                ):
                    anchors.add(("entity", entity.id))
                if field == "value" and re.search(r"\d", str(fact["value"])):
                    anchors.add(
                        (
                            "number",
                            plain(row["country"]),
                            str(fact["kind"]),
                            plain(str(fact["value"])),
                            plain(str(fact["unit"])),
                        )
                    )
            published = article.published_at.date() if article.published_at else None
            if published is None and len(row["links"]) == 1:
                published = day(row["published_date"])
            seen.add(url)
            result.append(
                ClusterArticle(
                    article.id,
                    article.title,
                    summary,
                    language,
                    published,
                    url,
                    vector,
                    frozenset(anchors),
                )
            )
    return sorted(result, key=lambda item: item.id)


def similarities(
    articles: list[ClusterArticle], minimum: float, maximum: float = 1.0
) -> Iterator[tuple[int, int, float]]:
    if len(articles) < 2:
        return
    matrix = np.asarray([item.vector for item in articles], dtype=np.float64)
    lengths = np.linalg.norm(matrix, axis=1)
    matrix /= lengths[:, None]
    for index, vector in enumerate(matrix[:-1]):
        scores = np.clip(matrix[index + 1 :] @ vector, -1.0, 1.0)
        for offset in np.flatnonzero((scores >= minimum) & (scores <= maximum)):
            yield index, index + 1 + int(offset), float(scores[offset])


def sample_pairs(
    articles: list[ClusterArticle], count: int = PAIR_COUNT, min_cross: int = MIN_CROSS_LANGUAGE
) -> list[tuple[int, int]]:
    rng = random.Random(19)
    by_language: dict[bool, list[tuple[int, int]]] = {False: [], True: []}
    counts = {False: 0, True: 0}
    for first, second, _ in similarities(articles, 0.65, 0.9):
        if MISSING in (articles[first].summary, articles[second].summary):
            continue
        cross = articles[first].language != articles[second].language
        counts[cross] += 1
        sample = by_language[cross]
        if len(sample) < count:
            sample.append((first, second))
        elif (position := rng.randrange(counts[cross])) < count:
            sample[position] = (first, second)
    if counts[True] < min_cross or sum(counts.values()) < count:
        raise ValueError(
            f"Need {count} eligible pairs including {min_cross} cross-language; "
            f"found {sum(counts.values())} including {counts[True]}"
        )
    cross_sample = by_language[True]
    rng.shuffle(cross_sample)
    chosen = cross_sample[:min_cross] + rng.sample(
        by_language[False] + cross_sample[min_cross:], count - min_cross
    )
    rng.shuffle(chosen)
    return chosen


def spreadsheet_text(value: str) -> str:
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def export_cluster_labels(articles: list[ClusterArticle], path: Path = PAIR_PATH) -> dict[str, int]:
    pairs = sample_pairs(articles)
    fields = ("id", "title", "summary_vi", "language", "published", "url")
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation preserves any labels already entered by the reviewer.
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow([f"{field}_{side}" for side in ("a", "b") for field in fields] + ["label"])
        for a, b in pairs:
            values: list[str] = []
            for index in (a, b):
                item = articles[index]
                values.extend(
                    (
                        item.id,
                        spreadsheet_text(item.title),
                        spreadsheet_text(item.summary),
                        item.language,
                        item.published.isoformat() if item.published else "",
                        item.url,
                    )
                )
            writer.writerow(values + [""])
    return {
        "pairs": len(pairs),
        "cross_language": sum(articles[a].language != articles[b].language for a, b in pairs),
    }


def labeled_pairs(path: Path, articles: Iterable[ClusterArticle]) -> dict[tuple[str, str], bool]:
    by_id = {item.id: item for item in articles}
    labels: dict[tuple[str, str], bool] = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for line, row in enumerate(csv.DictReader(stream), start=2):
            a, b, label = (row.get(key) or "" for key in ("id_a", "id_b", "label"))
            pair = tuple(sorted((a, b)))
            key = (pair[0], pair[1])
            if a == b or a not in by_id or b not in by_id or key in labels:
                raise ValueError(f"Invalid, stale or duplicate pair on line {line}")
            if label.strip().lower() not in {"same", "different"}:
                raise ValueError(f"Label on line {line} must be same or different")
            labels[key] = label.strip().lower() == "same"
    cross = sum(by_id[a].language != by_id[b].language for a, b in labels)
    if len(labels) != PAIR_COUNT or cross < MIN_CROSS_LANGUAGE:
        raise ValueError(
            f"Expected {PAIR_COUNT} labels, including {MIN_CROSS_LANGUAGE} cross-language"
        )
    return labels
