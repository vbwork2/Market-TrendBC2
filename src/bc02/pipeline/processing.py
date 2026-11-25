"""Pure extraction, normalization and ranking operations."""

import json
import math
import re
from collections.abc import Collection, Sequence
from datetime import UTC, datetime
from html.parser import HTMLParser
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import trafilatura
from readability import Document

from bc02.adapters.clients import Enrichment
from bc02.config import Configuration, DomainPack

APPENDED_TRACKING = re.compile(r"(?:&[\w.-]+=[^&/]*)+$")
PATH_TRACKING_KEYS = frozenset(("ref", "fbclid", "gclid"))


def canonicalize(url: str) -> str:
    value = urlsplit(url)
    path = value.path
    # Some RSS links append "&ref=rss" to the path without "?" (audit 24/11/2026).
    appended = APPENDED_TRACKING.search(path) if not value.query else None
    if appended and all(
        key in PATH_TRACKING_KEYS or key.startswith("utm_")
        for key, _ in parse_qsl(appended.group(0)[1:])
    ):
        path = path[: appended.start()]
    query = urlencode(
        sorted(
            (k, v)
            for k, v in parse_qsl(value.query)
            if not k.startswith("utm_") and k not in {"fbclid", "gclid"}
        )
    )
    return urlunsplit((value.scheme.lower(), value.netloc.lower(), path or "/", query, ""))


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


PUBLISHED_META = {
    "article:published_time",
    "og:published_time",
    "datepublished",
    "pubdate",
    "publishdate",
    "date",
    "dc.date.issued",
    "dcterms.created",
}
MODIFIED_META = {"article:modified_time", "og:updated_time", "datemodified", "last-modified"}


class DateParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.values: list[str] = []
        self.modified: list[str] = []
        self.titles: list[str] = []
        self.language = ""
        self.json_blocks: list[str] = []
        self._title = False
        self._json = False
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        if tag == "html":
            self.language = values.get("lang") or values.get("xml:lang", "")
        elif tag == "meta":
            key = values.get("property") or values.get("name") or values.get("itemprop") or ""
            if key.lower() in PUBLISHED_META and values.get("content"):
                self.values.append(values["content"])
            if key.lower() in MODIFIED_META and values.get("content"):
                self.modified.append(values["content"])
            if key.lower() in {"og:title", "twitter:title"} and values.get("content"):
                self.titles.append(values["content"])
        elif tag == "time" and values.get("itemprop", "").lower() == "datepublished":
            self.values.append(values.get("datetime", ""))
        elif tag == "script" and values.get("type", "").lower() == "application/ld+json":
            self._json, self._parts = True, []
        elif tag == "title":
            self._title = True

    def handle_data(self, data: str) -> None:
        if self._json:
            self._parts.append(data)
        elif self._title:
            self.titles.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._json:
            self.json_blocks.append("".join(self._parts))
            self._json = False
        elif tag == "title":
            self._title = False


def structured_dates(value: Any) -> list[str]:
    """Read article publication dates, never dates nested under comments or author profiles."""
    if isinstance(value, list):
        return [date for item in value for date in structured_dates(item)]
    if not isinstance(value, dict):
        return []
    types = value.get("@type", [])
    types = [types] if isinstance(types, str) else types
    allowed = {"Article", "NewsArticle", "BlogPosting", "MedicalScholarlyArticle", "WebPage"}
    dates = (
        [value["datePublished"]]
        if ((not types or set(types) & allowed) and isinstance(value.get("datePublished"), str))
        else []
    )
    return dates + structured_dates(value.get("@graph", []))


def page_metadata(content: str) -> dict[str, Any]:
    parser = DateParser()
    try:
        parser.feed(content[:200_000])
    except (AssertionError, ValueError):
        pass
    values = list(parser.values)
    for block in parser.json_blocks:
        try:
            values.extend(structured_dates(json.loads(block)))
        except (ValueError, TypeError):
            continue

    def dates(items: list[str]) -> list[datetime]:
        result = []
        for value in items:
            try:
                parsed = datetime.fromisoformat(value.strip().replace(" ", "T", 1))
            except ValueError:
                continue
            result.append(parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC))
        return result

    published = dates(values)
    modified = dates(parser.modified)
    return {
        "title": next((value.strip() for value in parser.titles if value.strip()), ""),
        "language": parser.language.strip().lower().replace("_", "-").split("-", 1)[0],
        "published": published[0] if published else None,
        "modified": modified[0] if modified else None,
        "publication_conflict": len(set(published)) > 1,
    }


def published_from_html(content: str) -> datetime | None:
    """Publication time declared in page metadata; naive values are read as UTC."""
    result: datetime | None = page_metadata(content)["published"]
    return result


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


def ranking_features(
    relevance: int,
    published: datetime | None,
    publishers: int,
    tier: str,
    flags: list[str],
    domain: DomainPack,
    config: Configuration,
    as_of: datetime,
) -> tuple[float, float, float, float]:
    """Normalized R, F, S and penalty P at a reference time; offline replays freeze as_of."""
    settings = config.pipeline.ranking
    if published is None:
        freshness = float(settings["missing_date_freshness"])
    else:
        age = max(0, (as_of - published).total_seconds() / 86400)
        freshness = 0.5 ** (age / domain.ranking.half_life_days)
    sources = min(1, math.log1p(publishers) / math.log1p(settings["source_saturation"]))
    penalty = float(settings["penalties"]["tier_c"]) if tier == "C" else 0.0
    if "unreliable_source" in flags:
        penalty += float(settings["penalties"]["unreliable_source"])
    return relevance / 3, freshness, sources, penalty


def rank(
    relevance: int,
    published: datetime | None,
    publishers: int,
    tier: str,
    flags: list[str],
    domain: DomainPack,
    config: Configuration,
    as_of: datetime | None = None,
) -> float:
    weights = domain.ranking
    r, f, s, p = ranking_features(
        relevance, published, publishers, tier, flags, domain, config, as_of or datetime.now(UTC)
    )
    return weights.relevance * r + weights.freshness * f + weights.sources * s - p
