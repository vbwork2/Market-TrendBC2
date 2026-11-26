"""Keep the article being read as primary context, with related published stories apart."""

import re
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from bc02.assistant import profile as interests
from bc02.chat.context import ChatContext
from bc02.chat.index import story_text
from bc02.chat.retrieval import bm25, ranked
from bc02.config import Configuration
from bc02.pipeline.entities import load_entities
from bc02.pipeline.insights import FACT_KINDS, plain
from bc02.pipeline.topic_profiles import catalogue, matching, story_version

if TYPE_CHECKING:
    from bc02.chat.assistant import Item

Row = dict[str, Any]
# Wording that asks for something outside the selected article.
BEYOND = re.compile(
    r"\b(?:nuoc khac|quoc gia khac|noi khac|tuong tu|tin khac|bai khac|tin lien quan|so voi|"
    r"truoc day|truoc do|ky truoc|tuan truoc|chinh sach cu|thay doi gi so voi|moi hon)\b"
)
OTHER_COUNTRY = re.compile(r"\b(?:nuoc khac|quoc gia khac|noi khac)\b")
FOLLOW_COUNTRY = re.compile(r"^(?:(?:the|vay) )?con\b")
WATCHLIST_ASK = re.compile(
    r"\b(?:lien quan gi den|anh huong gi den|co lien quan den|co trung voi)\b.*"
    r"\b(?:theo doi|quan tam|danh sach)\b"
    r"|\b(?:cong ty|don vi|chu de|thuc the|muc) (?:ma )?(?:toi|minh|em) dang theo doi\b"
)
OUTSIDE_LABEL = "Tin liên quan, ngoài bài đang đọc"


def selected_row(rows: Sequence[Row], incoming: ChatContext, resolved: ChatContext) -> Row | None:
    """The published version the reader opened, if it is still available."""
    version = incoming.entity or resolved.entity
    return next((row for row in rows if version and story_version(row) == version), None)


def asks_watchlist_relevance(question: str) -> bool:
    """True when the reader asks how the open article relates to what they monitor."""
    return bool(WATCHLIST_ASK.search(plain(question)))


def watchlist_relevance_note(
    focus: Row,
    profile: interests.Profile | None,
    followed_topics: Sequence[str],
    config: Configuration,
) -> str:
    """Deterministic summary of how the open article relates to the user's tracked items."""
    topics = catalogue(config)
    catalog = load_entities(config)
    matched_topics = [
        f"{topics[key].name} ({topics[key].scope_name})"
        for key in followed_topics
        if key in topics and matching(topics[key], focus)
    ]
    matched_entities = (
        interests.watched_names(focus, profile, catalog) if profile is not None else []
    )
    interest_hits: list[str] = []
    if profile is not None:
        if focus["domain_id"] in profile.domains:
            scope = next(
                (pack.name for pack in config.domains if pack.domain_id == focus["domain_id"]),
                focus["domain_id"],
            )
            interest_hits.append(f"phạm vi {scope}")
        if focus["country"] in profile.countries:
            interest_hits.append(f"quốc gia {focus['country']}")
        row_kinds = {fact["kind"] for fact in focus.get("facts", [])}
        overlap = [FACT_KINDS[k] for k in profile.fact_kinds if k in row_kinds and k in FACT_KINDS]
        if overlap:
            interest_hits.append("loại số liệu " + ", ".join(overlap))

    parts: list[str] = []
    if matched_entities:
        parts.append("khớp thực thể bạn đang theo dõi: " + ", ".join(matched_entities))
    if matched_topics:
        parts.append("khớp chủ đề bạn đang theo dõi: " + ", ".join(matched_topics))
    if interest_hits:
        parts.append("phù hợp hồ sơ quan tâm (" + "; ".join(interest_hits) + ")")
    if parts:
        return "Đối chiếu danh sách theo dõi của bạn: bài đang đọc " + "; ".join(parts) + "."
    if followed_topics or (profile and profile.watched_entities):
        return (
            "Đối chiếu danh sách theo dõi của bạn: bài đang đọc không khớp trực tiếp thực thể "
            "hay chủ đề bạn đang theo dõi."
        )
    return (
        "Đối chiếu danh sách theo dõi của bạn: bạn chưa đăng ký theo dõi chủ đề hay thực thể nào."
    )


def related_rows(
    rows: Sequence[Row], focus: Row, question: str, countries: Sequence[str], limit: int
) -> list[Row]:
    """Published stories for a question reaching beyond the article, best match first."""
    query = plain(question)
    elsewhere = [country for country in countries if country != focus["country"]]
    if not BEYOND.search(query) and not (FOLLOW_COUNTRY.search(query) and elsewhere):
        return []
    other_only = bool(OTHER_COUNTRY.search(query)) and not countries
    focus_entities = {
        plain(fact["entity"])
        for fact in focus.get("facts", [])
        if fact.get("entity") and len(plain(fact["entity"])) >= 3
    }
    candidates = [
        row
        for row in rows
        if row["story_id"] != focus["story_id"]
        and (
            row["domain_id"] == focus["domain_id"]
            or (
                focus_entities
                and any(plain(f["entity"]) in focus_entities for f in row.get("facts", []))
            )
        )
        and (not countries or row["country"] in countries)
        and not (other_only and row["country"] == focus["country"])
    ]
    if not candidates:
        return []
    keys = {str(index): row for index, row in enumerate(candidates)}
    scores = bm25([story_text(row) for row in candidates], f"{focus['title']} {question}")
    return [keys[key] for key in ranked(scores, list(keys), keep_zero=False)][:limit]


def mark(items: Sequence["Item"], focus: Row) -> tuple[str, tuple[str, ...]]:
    """Label stories outside the article and return the primary and related item IDs."""
    primary = ""
    related: list[str] = []
    for item in items:
        if item.kind != "story" or item.row is None:
            continue
        if story_version(item.row) == story_version(focus):
            primary = item.id
            continue
        item.outside_article = True
        item.text = item.text.replace("] ", f"] {OUTSIDE_LABEL} · ", 1)
        related.append(item.id)
    return primary, tuple(related)
