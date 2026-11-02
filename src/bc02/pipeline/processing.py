"""Pure extraction, normalization and ranking operations."""

import math
from datetime import UTC, datetime
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import trafilatura
from readability import Document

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
