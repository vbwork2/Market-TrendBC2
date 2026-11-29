"""Unified lightweight conversational intelligence and adaptive answer planner.

Runs deterministically (zero extra LLM calls) across all assistant capabilities to classify
user need, appropriate response depth, presentation format, synthesis needs, and context
continuity before retrieval or answer composition.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from bc02.assistant.profile import Profile
from bc02.chat.context import ChatContext
from bc02.pipeline.insights import plain

AssistantNeed = Literal[
    "direct_lookup",
    "detailed_explanation",
    "article_understanding",
    "entity_discovery",
    "entity_comparison",
    "trend_analysis",
    "multi_source_synthesis",
    "tracking_registration",
    "tracking_modification",
    "tracking_status",
    "monitoring_updates",
    "personalized_digest",
    "follow_up",
    "insufficient_evidence",
]
AnswerDepth = Literal["concise", "standard", "detailed"]
AnswerFormat = Literal["prose", "comparison_table", "bullet_list", "timeline"]

COMPARE_RE = re.compile(
    r"\b(?:so sanh|doi chieu|khac nhau|giong va khac|giong nhau|chenh lech|dat hon|re hon|"
    r"giua .+ va)\b"
)
OPEN_COMPARE_RE = re.compile(r"\b(?:so sanh|doi chieu|so voi|khac gi|vuot troi o dau)\b")
TREND_RE = re.compile(
    r"\b(?:xu huong|dien bien|thay doi the nao|qua cac (?:tuan|ky)|bien dong|"
    r"tang hay giam|tang giam|dong thoi gian|cac moc)\b"
)
EXPLAIN_RE = re.compile(
    r"\b(?:nghia la gi|y nghia|giai thich|vi sao|tai sao|co dai dien|chung minh duoc gi|"
    r"ai bi anh huong|dieu kien|pham vi ap dung|quan trong nhat|diem chinh|can luu y|"
    r"thieu thong tin gi|con thieu gi)\b"
)
SYNTHESIS_RE = re.compile(
    r"\b(?:tong hop|tong quan|tom tat|co gi dang chu y|co gi moi|tinh hinh|cac thong bao|"
    r"nhieu nguon|toan canh)\b"
)
DIRECT_FACT_RE = re.compile(
    r"\b(?:bao nhieu|gia bao nhieu|muc gia|o dau|khi nao|ngay nao|ai cong bo|don vi nao|"
    r"co quan nao|may phong|bao nhieu phong|co khong|phai khong|dung khong)\b"
)
TABLE_RE = re.compile(r"\b(?:lap bang|dang bang|trinh bay bang|ke bang|bang so sanh|bang gia)\b")
LIST_RE = re.compile(r"\b(?:liet ke|danh sach|nhung (?:tin|muc|don vi|cong ty|goi) nao)\b")
FOLLOW_UP_RE = re.compile(
    r"^(?:(?:the|vay) )?(?:con|so voi|the thi|vay thi|rieng|them)\b"
    r"|^(?:co )?(?:so lieu|thong tin|chi tiet) (?:cu the|chi tiet|ro) hon\b"
    r"|^co (?:thay doi|dien bien|tin) gi moi(?: hon)?(?: chua| khong)?\W*$"
)
WATCHLIST_RE = re.compile(
    r"\b(?:lien quan gi den|anh huong gi den|co lien quan den)\b.*"
    r"\b(?:theo doi|quan tam|danh sach)\b"
    r"|\b(?:cong ty|chu de|thuc the|muc) (?:ma )?(?:toi|minh|em) dang theo doi\b"
)

COMMAND_NEEDS: dict[str, AssistantNeed] = {
    "track_request": "tracking_registration",
    "track_remove": "tracking_modification",
    "track_modify": "tracking_modification",
    "track_status": "tracking_status",
    "track_updates": "monitoring_updates",
    "entity_list": "entity_discovery",
    "entity_info": "entity_discovery",
}


@dataclass(frozen=True)
class AnswerPlan:
    """Adaptive plan shared across retrieval, prompt guidance, and response composition."""

    need: AssistantNeed
    depth: AnswerDepth
    preferred_format: AnswerFormat
    is_follow_up: bool = False
    article_primary: bool = False
    needs_synthesis: bool = False
    needs_comparison: bool = False
    references_watchlist: bool = False
    entities_mentioned: tuple[str, ...] = ()
    countries_mentioned: tuple[str, ...] = ()
    profile_detail: str = ""


def plan_interaction(
    question: str,
    *,
    context: ChatContext | None = None,
    profile: Profile | None = None,
    history: str = "",
    selected_article: bool = False,
    focused: bool = False,
    detected_intent: str | None = None,
    countries: Sequence[str] = (),
    entities: Sequence[str] = (),
) -> AnswerPlan:
    """Classify the user's need, depth, and format independently of the retrieval route."""
    query = plain(question).strip()
    ctx = context or ChatContext()
    is_follow_up = bool(history.strip()) and bool(FOLLOW_UP_RE.search(query))
    article_primary = selected_article or bool(ctx.entity)
    refs_watchlist = bool(WATCHLIST_RE.search(query))
    profile_detail = profile.detail if profile and profile.detail else ""

    if detected_intent in COMMAND_NEEDS:
        need = COMMAND_NEEDS[detected_intent]
        fmt: AnswerFormat = (
            "bullet_list" if need in {"entity_discovery", "tracking_status"} else "prose"
        )
        return AnswerPlan(
            need=need,
            depth="concise" if profile_detail == "short" else "standard",
            preferred_format=fmt,
            is_follow_up=is_follow_up,
            article_primary=article_primary,
            needs_synthesis=need == "monitoring_updates",
            references_watchlist=refs_watchlist
            or need in {"monitoring_updates", "tracking_status"},
            entities_mentioned=tuple(entities),
            countries_mentioned=tuple(countries),
            profile_detail=profile_detail,
        )

    needs_comparison = (
        bool(COMPARE_RE.search(query) or focused and OPEN_COMPARE_RE.search(query))
        or len(countries) >= 2
        or len(entities) >= 2
    )
    needs_trend = bool(TREND_RE.search(query))
    needs_explain = bool(EXPLAIN_RE.search(query))
    needs_synthesis = bool(SYNTHESIS_RE.search(query))
    direct_fact = bool(DIRECT_FACT_RE.search(query))

    if article_primary and not (needs_comparison and len(countries) >= 2):
        need = "article_understanding"
    elif needs_comparison:
        need = "entity_comparison"
    elif needs_trend:
        need = "trend_analysis"
    elif (
        needs_synthesis
        and profile is not None
        and re.search(r"\b(?:dang de (?:toi|minh) xem|cho (?:toi|minh)|cua (?:toi|minh))\b", query)
    ):
        need = "personalized_digest"
    elif needs_synthesis:
        need = "multi_source_synthesis"
    elif needs_explain:
        need = "detailed_explanation"
    elif is_follow_up and not direct_fact:
        need = "follow_up"
    elif direct_fact:
        need = "direct_lookup"
    else:
        need = "detailed_explanation"

    if TABLE_RE.search(query):
        preferred_format: AnswerFormat = "comparison_table"
    elif needs_trend and "moc" in query or "dong thoi gian" in query:
        preferred_format = "timeline"
    elif LIST_RE.search(query):
        preferred_format = "bullet_list"
    else:
        preferred_format = "prose"

    if profile_detail == "short" or need == "direct_lookup":
        depth: AnswerDepth = "concise"
    elif profile_detail == "full" or need in {
        "entity_comparison",
        "multi_source_synthesis",
        "trend_analysis",
    }:
        depth = "detailed"
    else:
        depth = "standard"

    return AnswerPlan(
        need=need,
        depth=depth,
        preferred_format=preferred_format,
        is_follow_up=is_follow_up,
        article_primary=article_primary,
        needs_synthesis=need
        in {"multi_source_synthesis", "personalized_digest", "entity_comparison"},
        needs_comparison=needs_comparison,
        references_watchlist=refs_watchlist,
        entities_mentioned=tuple(entities),
        countries_mentioned=tuple(countries),
        profile_detail=profile_detail,
    )


def guidance_for(plan: AnswerPlan) -> str:
    """Turn an AnswerPlan into concise, non-rigid writing guidance for the answer model."""
    parts: list[str] = []
    if plan.need == "direct_lookup":
        parts.append(
            "Need: direct lookup. Give the requested value or yes/no answer in the first "
            "sentence with its unit, effective date and essential condition, and omit unrelated "
            "background."
        )
    elif plan.need == "entity_comparison":
        parts.append(
            "Need: comparison. State the main difference or comparability limit first, then "
            "cover each entity or country with matching attributes (value, unit, date, "
            "conditions) without repeating identical sentence skeletons. Never convert currencies "
            "or rank markets when units or package terms differ."
        )
    elif plan.need == "trend_analysis":
        parts.append(
            "Need: trend analysis. Order verified milestones chronologically, state exact "
            "observed changes and periods with no new figures, and distinguish observed counts "
            "from unproven demand or forecasts."
        )
    elif plan.need in {"multi_source_synthesis", "personalized_digest"}:
        parts.append(
            "Need: synthesis. Group related developments by theme or entity rather than listing "
            "each article separately, highlight what changed and who is affected, and separate "
            "verified facts from evidence-grounded observations and open gaps."
        )
    elif plan.need == "article_understanding":
        parts.append(
            "Need: article explanation. Answer the specific question about the open article "
            "directly instead of repeating its full summary. Clarify what numbers, dates or "
            "conditions mean as stated in the article."
        )
    elif plan.need == "detailed_explanation":
        parts.append(
            "Need: explanation. Lead with the core takeaway, then explain relevant conditions, "
            "affected groups and evidence limits concisely."
        )
    elif plan.need == "follow_up":
        parts.append(
            "Need: follow-up. Build directly on the established conversation context without "
            "restating prior background unless needed to clarify a change."
        )

    if plan.depth == "concise":
        parts.append("Depth: concise — keep only facts needed to answer accurately.")
    elif plan.depth == "detailed":
        parts.append(
            "Depth: analytical — synthesize meaningful differences, changes and evidence limits "
            "supported by the cited items."
        )

    if plan.references_watchlist:
        parts.append(
            "Watchlist link: explain explicitly how the cited evidence matches or does not match "
            "the user's tracked entities or topics shown in context/memory."
        )

    return (" ".join(parts) + " ") if parts else ""
