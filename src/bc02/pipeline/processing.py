"""Pure extraction, normalization and ranking operations."""

import math
from collections.abc import Collection, Sequence
from datetime import UTC, datetime
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import trafilatura
from readability import Document

from bc02.adapters.clients import Enrichment
from bc02.config import Configuration, DomainPack


def canonicalize(url: str) -> str:
    value = urlsplit(url)
    query = urlencode(
        sorted(
            (k, v)
            for k, v in parse_qsl(value.query)
            if not k.startswith("utm_") and k not in {"fbclid", "gclid"}
        )
    )
    return urlunsplit((value.scheme.lower(), value.netloc.lower(), value.path or "/", query, ""))


def extract(content: str, kind: str, language: str, config: Configuration) -> str:
    if "html" not in kind:
        return content.strip()
    order = config.pipeline.extraction["order_by_language"]
    for extractor in order.get(language, order["default"]):
        html = Document(content).summary() if extractor == "readability" else content
        text = trafilatura.extract(html, include_comments=False, include_images=False)
        if text:
            return text.strip()
    return ""


def cosine(left: list[float], right: list[float]) -> float:
    denominator = math.sqrt(sum(x * x for x in left) * sum(x * x for x in right))
    return sum(a * b for a, b in zip(left, right, strict=True)) / denominator if denominator else 0


def shingles(text: str, size: int) -> set[str]:
    # Character shingles work for Vietnamese, CJK and Latin text without a tokenizer.
    value = " ".join(text.lower().split())
    return {value[i : i + size] for i in range(max(1, len(value) - size + 1))}


def independent_sources(
    documents: Sequence[tuple[str, str, str]], seeding: Collection[str], config: Configuration
) -> int:
    """Count publishers after dropping seeding URLs and near-verbatim reposts (BRD 3.5).

    `documents` are (url, publisher, text), oldest first, so the original report is the one kept.
    """
    settings = config.pipeline.story_merge
    size = int(settings["repost_shingle_chars"])
    kept: list[set[str]] = []
    publishers: set[str] = set()
    for url, publisher, text in documents:
        if url in seeding:
            continue
        current = shingles(text, size)
        if any(
            len(current & prior) / len(current | prior) >= settings["repost_jaccard"]
            for prior in kept
        ):
            continue
        kept.append(current)
        publishers.add(publisher)
    return len(publishers)


def report_fields(result: Enrichment, reasons: Sequence[str] = ()) -> dict[str, Any]:
    """Sheet 1 details of a story snapshot; source quotes stay in enrichment_runs only."""
    return {
        "flag_reasons": list(dict.fromkeys([*result.review_reasons, *reasons])),
        "product_specs": [spec.model_dump(exclude={"evidence"}) for spec in result.product_specs],
        "highlights": [item.summary for item in result.highlights],
        "contradictions": [
            {
                "field": conflict.field,
                "values": [item.model_dump(exclude={"evidence"}) for item in conflict.values],
            }
            for conflict in result.contradictions
        ],
    }


def rank(
    relevance: int,
    published: datetime | None,
    publishers: int,
    tier: str,
    flags: list[str],
    domain: DomainPack,
    config: Configuration,
) -> float:
    weights = domain.ranking
    settings = config.pipeline.ranking
    if published is None:
        freshness = float(settings["missing_date_freshness"])
    else:
        age = max(0, (datetime.now(UTC) - published).total_seconds() / 86400)
        freshness = 0.5 ** (age / weights.half_life_days)
    sources = min(1, math.log1p(publishers) / math.log1p(settings["source_saturation"]))
    penalty = float(settings["penalties"]["tier_c"]) if tier == "C" else 0.0
    if "unreliable_source" in flags:
        penalty += float(settings["penalties"]["unreliable_source"])
    return (
        weights.relevance * relevance / 3
        + weights.freshness * freshness
        + weights.sources * sources
        - penalty
    )
