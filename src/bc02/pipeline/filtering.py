"""Offline, reversible screening of collected documents before embedding and LLM calls."""

import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Literal
from urllib.parse import unquote, urlsplit

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.config import Configuration, StrictModel
from bc02.db.models import CrawlRun, RawDocument, utcnow
from bc02.pipeline.topics import contains_normalized_term, normalize
from bc02.policy.gate import PolicyDenied, check_url

FILTER_VERSION = "scope-market-v3"
FILTER_LABELS = {
    "candidate": "Ứng viên thị trường",
    "review": "Cần rà soát",
    "excluded": "Ngoài luồng xử lý",
    "unassessed": "Chưa lọc",
}
REASON_LABELS = {
    "outside_scope": "Chưa thấy nội dung trực tiếp thuộc scope",
    "no_market_signal": "Có liên quan nhưng chưa thấy tín hiệu thị trường cùng ngữ cảnh",
    "market_candidate": "Có từ khóa scope và tín hiệu thị trường cùng đoạn; cần AI kiểm chứng",
    "community_candidate": "Bài cộng đồng có từ khóa scope; cần AI chấm liên quan và kiểm chứng",
    "too_old": "Quá tuổi tin cho phép",
    "too_short": "Văn bản quá ngắn",
    "invalid_date": "Ngày đăng không hợp lệ, cần kiểm tra",
    "blocked_url": "URL bị policy chặn",
    "invalid_url": "URL không hợp lệ hoặc không phải host public",
}


class ScopeAssessment(StrictModel):
    status: Literal["candidate", "review", "excluded"]
    reason: str
    scope_terms: list[str]
    signals: list[str]


class FilterResult(StrictModel):
    version: str = FILTER_VERSION
    signature: str
    status: Literal["candidate", "review", "excluded"]
    reasons: list[str]
    eligible_scopes: list[str]
    scopes: dict[str, ScopeAssessment]


def filter_signature(config: Configuration) -> str:
    rules = {
        "version": FILTER_VERSION,
        "as_of": utcnow().date().isoformat(),
        "prefilter": config.pipeline.prefilter,
        "signals": config.pipeline.market_signals,
        "scope_only_streams": config.pipeline.scope_only_streams,
        "domains": [
            {
                "id": pack.domain_id,
                "status": pack.status,
                "terms": pack.filter_terms,
                "ignored": pack.ignored_phrases,
                "groups": pack.source_groups,
            }
            for pack in config.domains
        ],
    }
    return hashlib.sha256(json.dumps(rules, sort_keys=True).encode()).hexdigest()


def screen_document(
    title: str,
    text: str,
    published: Any,
    config: Configuration,
    source_group: str | None = None,
    now: datetime | None = None,
    stream: str | None = None,
) -> FilterResult:
    """Require direct scope and market vocabulary in one paragraph, independently per scope.

    This is a lexical shortlist, not a relevance verdict or a statistical trend. Documents
    without a signal stay in the raw archive for review, including advertising and folklore.
    Posts from `scope_only_streams` need only the scope term: a community question is itself
    a demand signal and rarely uses market vocabulary. The LLM still grades relevance.
    """
    now = now or utcnow()
    reasons = []
    if len(text) < config.pipeline.prefilter["min_chars"]:
        reasons.append("too_short")
    if published:
        try:
            date = datetime.fromisoformat(str(published))
            date = date if date.tzinfo else date.replace(tzinfo=now.tzinfo)
            if date < now - timedelta(days=config.pipeline.prefilter["max_age_days"]):
                reasons.append("too_old")
        except (ValueError, TypeError):
            reasons.append("invalid_date")
    scopes = {}
    for pack in config.domains:
        if pack.status != "active":
            continue
        # Mask ambiguous phrases before looking for shorter terms inside them.
        body = normalize(title) + "\n" + text
        for phrase in pack.ignored_phrases:
            body = re.sub(re.escape(normalize(phrase)), " ", normalize_lines(body))
        paragraphs = [normalize(line) for line in body.splitlines() if line.strip()]
        terms = list(dict.fromkeys(term for terms in pack.filter_terms.values() for term in terms))
        scoped = [
            paragraph
            for paragraph in paragraphs
            if (source_group is None or source_group in pack.source_groups)
            and any(contains_normalized_term(paragraph, term) for term in terms)
        ]
        matches = [term for term in terms if any(contains_normalized_term(p, term) for p in scoped)]
        signals = [
            category
            for category, vocabulary in config.pipeline.market_signals.items()
            if any(
                contains_normalized_term(paragraph, word)
                for paragraph in scoped
                for word in vocabulary
            )
        ]
        scope_only = bool(scoped) and stream in config.pipeline.scope_only_streams
        status: Literal["candidate", "review", "excluded"] = (
            "candidate" if signals or scope_only else "review" if scoped else "excluded"
        )
        scopes[pack.domain_id] = ScopeAssessment(
            status=status,
            reason="market_candidate"
            if signals
            else "community_candidate"
            if scope_only
            else "no_market_signal"
            if scoped
            else "outside_scope",
            scope_terms=matches,
            signals=signals,
        )
    eligible = [scope for scope, result in scopes.items() if result.status == "candidate"]
    status = (
        "excluded"
        if "too_short" in reasons or "too_old" in reasons
        else "review"
        if "invalid_date" in reasons
        else "candidate"
        if eligible
        else "review"
        if any(result.status == "review" for result in scopes.values())
        else "excluded"
    )
    return FilterResult(
        signature=filter_signature(config),
        status=status,
        reasons=reasons
        or list(dict.fromkeys(item.reason for item in scopes.values() if item.status == status)),
        eligible_scopes=eligible if status == "candidate" else [],
        scopes=scopes,
    )


def normalize_lines(text: str) -> str:
    return "\n".join(normalize(line) for line in text.splitlines())


def screen_raw(
    raw: RawDocument, config: Configuration, now: datetime | None = None
) -> FilterResult:
    """`now` is the period reference time; a backfilled past period passes its own date."""
    source = next((source for source in config.sources.sources if source.id == raw.source_id), None)
    result = screen_document(
        str(raw.details.get("title") or ""),
        raw.text,
        raw.details.get("published"),
        config,
        source.group if source else None,
        now=now,
        stream=source.stream if source else None,
    )
    try:
        check_url(raw.canonical_url)
    except PolicyDenied:
        result.status = "excluded"
        result.reasons = ["invalid_url"]
        result.eligible_scopes = []
        return result
    path = unquote(urlsplit(raw.canonical_url).path).lower()
    if any(re.search(pattern, path) for pattern in config.pipeline.listing_url_patterns):
        result.status = "excluded"
        result.reasons = ["listing_page"]
        result.eligible_scopes = []
    return result


def run_filtering(
    engine: Engine,
    config: Configuration,
    root: Path = Path("config"),
    preview: bool = False,
) -> dict[str, Any]:
    """Re-screen all live raw rows without requests, deletion or publication changes."""
    counts: Counter[str] = Counter()
    by_scope: Counter[str] = Counter()
    updated = 0
    with Session(engine) as session:
        documents = session.scalars(
            select(RawDocument)
            .join(CrawlRun, CrawlRun.id == RawDocument.run_id)
            .where(CrawlRun.fixture.is_(False))
            .order_by(RawDocument.id)
        )
        for raw in documents:
            result = screen_raw(raw, config)
            counts[result.status] += 1
            by_scope.update(result.eligible_scopes)
            assessment = result.model_dump()
            if raw.details.get("relevance_filter") != assessment:
                updated += 1
                if not preview:
                    # Preserve legacy metadata and the original keyword hints for comparison.
                    raw.details = {**raw.details, "relevance_filter": assessment}
        if not preview:
            session.commit()
    return {
        "preview": preview,
        "total": sum(counts.values()),
        "counts": dict(counts),
        "eligible_by_scope": dict(by_scope),
        "changed": updated,
        "version": FILTER_VERSION,
    }
