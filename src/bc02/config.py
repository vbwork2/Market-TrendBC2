"""Validate configuration and cross-file references before running jobs."""

import re
from datetime import date
from pathlib import Path
from typing import Any, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import yaml
from lxml import etree
from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Ranking(StrictModel):
    relevance: float = Field(ge=0, le=1)
    freshness: float = Field(ge=0, le=1)
    sources: float = Field(ge=0, le=1)
    half_life_days: float = Field(gt=0)

    @model_validator(mode="after")
    def check_sum(self) -> "Ranking":
        if abs(self.relevance + self.freshness + self.sources - 1) > 1e-9:
            raise ValueError("Ranking weights must sum to 1")
        return self


class DomainPack(StrictModel):
    domain_id: str
    name: str
    status: Literal["active", "draft", "inactive"]
    languages: list[str]
    dimensions: list[str]
    queries: dict[str, list[str]]
    discovery_terms: dict[str, list[str]] = Field(default_factory=dict)
    # Direct scope vocabulary is narrower than the discovery vocabulary.
    filter_terms: dict[str, list[str]] = Field(default_factory=dict)
    ignored_phrases: list[str] = Field(default_factory=list)
    # Controlled trend vocabulary: the LLM may only pick these ids.
    topics: dict[str, str] = Field(default_factory=dict)
    topic_aliases: dict[str, list[str]] = Field(default_factory=dict)
    topic_descriptions: dict[str, str] = Field(default_factory=dict)
    # Source term -> Vietnamese rendering the LLM must use, so translations stay consistent.
    glossary: dict[str, str] = Field(default_factory=dict)
    source_groups: list[str]
    relevance_rubric: str
    ranking: Ranking
    schedule: str


class CommunitySettings(StrictModel):
    mode: Literal["html", "embedded_json"]
    article_path_pattern: str
    # html mode, boards addressed by query (read.php?bn=15&num=1): only these keys are kept,
    # in this order, and the rebuilt query must match article_query_pattern. Without keys,
    # article URLs carry no query at all.
    article_query_keys: list[str] = Field(default_factory=list)
    article_query_pattern: str = ""
    links_xpath: str = ""
    title_xpath: str = ""
    body_xpath: str = ""
    date_xpath: str = ""
    script_xpath: str = ""
    items_path: str = ""
    title_field: str = ""
    body_field: str = ""
    date_field: str = ""
    slug_field: str = ""
    community_field: str = ""
    url_template: str = ""
    # html mode: elements removed from the page before any field is read, such as author
    # lines, replies or reactions that sit inside the post container.
    exclude_xpaths: list[str] = Field(default_factory=list)
    # html mode: strptime format for a non-ISO date, read in date_timezone.
    date_format: str = ""
    date_timezone: str = "UTC"

    @model_validator(mode="after")
    def check_extraction(self) -> "CommunitySettings":
        try:
            re.compile(self.article_path_pattern)
            ZoneInfo(self.date_timezone)
            for xpath in (
                self.links_xpath,
                self.title_xpath,
                self.body_xpath,
                self.date_xpath,
                self.script_xpath,
                *self.exclude_xpaths,
            ):
                if xpath:
                    etree.XPath(xpath)
        except (re.error, etree.XPathSyntaxError, ZoneInfoNotFoundError) as exc:
            raise ValueError("Community source has an invalid pattern, XPath or timezone") from exc
        required = (
            (self.links_xpath, self.title_xpath, self.body_xpath, self.date_xpath)
            if self.mode == "html"
            else (
                self.script_xpath,
                self.items_path,
                self.title_field,
                self.body_field,
                self.date_field,
                self.slug_field,
                self.community_field,
                self.url_template,
            )
        )
        if not all(required):
            raise ValueError("Community sources need explicit content and date selectors")
        if self.mode == "embedded_json" and not all(
            slot in self.url_template for slot in ("{origin}", "{community}", "{slug}")
        ):
            raise ValueError("Community URL template needs origin, community and slug")
        return self


class Source(StrictModel):
    id: str
    name: str
    connector: Literal["rss", "web_list", "sitemap", "naver", "web_search", "community", "api"]
    group: str
    stream: Literal["newsletter_website", "web_crawl", "search_engine", "social_community"]
    languages: list[str]
    tier: Literal["A", "B", "C"]
    enabled: bool
    url: str | None = None
    render_js: bool = False
    region: str = "[Chưa có thông tin]"
    purpose: str = ""
    terms_status: Literal["pending", "approved", "restricted"] = "pending"
    terms_url: str | None = None
    allowed_hosts: list[str] = Field(default_factory=list)
    # Keyword feed of the source itself, e.g. a tag or search feed with a {query} slot.
    query_url: str | None = None
    query_terms: list[str] = Field(default_factory=list)
    # Search feeds wrap article links in a redirect URL; this query parameter holds the target.
    unwrap_param: str | None = None
    # web_list pagination: extra list pages 2..max_pages from a {page} template.
    page_url: str | None = None
    max_pages: int = Field(default=1, ge=1, le=20)
    # Backfill crawl only: read list pages up to this number to reach older posts on a busy
    # board. Regular polls keep max_pages (user decision 12/11/2026, community sources).
    backfill_max_pages: int | None = Field(default=None, ge=2, le=150)
    # sitemap: keep only article URLs whose path contains one of these fragments.
    include_paths: list[str] = Field(default_factory=list)
    # sitemap index: read only child sitemaps whose URL contains one of these fragments.
    sitemap_children: list[str] = Field(default_factory=list)
    # Overrides crawler.discovery_filter, e.g. scope_hints on a whole-site news firehose.
    discovery_filter: Literal["none", "scope_hints"] | None = None
    community: CommunitySettings | None = None
    api: Literal["pubmed", "clinicaltrials"] | None = None

    @model_validator(mode="after")
    def check_query_url(self) -> "Source":
        if self.connector == "community" and self.community is None:
            raise ValueError("Community connector needs explicit extraction settings")
        if self.community is not None and self.connector != "community":
            raise ValueError("Community settings need the community connector")
        if (self.connector == "api") != (self.api is not None):
            raise ValueError("The api connector requires a supported API name")
        if self.connector in {"api", "web_search"} and (
            self.query_url or self.page_url or (self.enabled and not self.url)
        ):
            raise ValueError("API sources require an endpoint and use structured queries")
        if self.query_url is not None and "{query}" not in self.query_url:
            raise ValueError(f"query_url of {self.id} needs a {{query}} placeholder")
        if (
            self.query_terms
            and self.query_url is None
            and self.connector not in {"api", "web_search"}
        ):
            raise ValueError(f"query_terms of {self.id} need a query_url")
        if self.render_js and self.connector != "web_list":
            raise ValueError(f"render_js of {self.id} needs the web_list connector")
        if self.page_url is not None and "{page}" not in self.page_url:
            raise ValueError(f"page_url of {self.id} needs a {{page}} placeholder")
        if self.max_pages > 1 and self.page_url is None:
            raise ValueError(f"max_pages of {self.id} needs a page_url")
        if self.backfill_max_pages is not None and (
            self.page_url is None or self.backfill_max_pages < self.max_pages
        ):
            raise ValueError(f"backfill_max_pages of {self.id} needs a page_url and >= max_pages")
        return self


class Sources(StrictModel):
    version: int
    review_status: str
    source_groups: dict[str, str]
    sources: list[Source]


class Crawler(StrictModel):
    min_seconds_between_requests_per_domain: float = Field(ge=2)
    max_429_retries: int = Field(ge=0, le=3)
    stop_source_on_403: Literal[True]
    skip_source_if_robots_unreadable: Literal[True]
    request_timeout_seconds: float = Field(gt=0)
    max_items_per_source: int = Field(gt=0)
    # Sources run in parallel; the per-domain spacing above still holds across workers.
    max_workers: int = Field(ge=1, le=64)
    poll_interval_minutes: int = Field(ge=30)
    # none: fetch every in-window link and leave topic filtering to the later steps.
    discovery_filter: Literal["none", "scope_hints"]
    max_fetch_attempts: int = Field(ge=1, le=5)
    max_sitemaps_per_source: int = Field(ge=1)
    lock_ttl_minutes: int = Field(gt=0)


class WebSearchSettings(StrictModel):
    max_queries_per_run: int = Field(default=45, ge=1)
    lookback_days: int = Field(default=7, ge=1)
    max_results: int = Field(default=20, ge=1, le=20)


class BrowserSettings(StrictModel):
    """Playwright limits for sources with render_js: true; requests still pass the policy client."""

    navigation_timeout_seconds: float = Field(gt=0)
    settle_timeout_seconds: float = Field(ge=0)
    max_requests_per_page: int = Field(gt=0)


class PublishGate(StrictModel):
    min_story_link_coverage: float = Field(ge=1, le=1)
    max_llm_error_rate: float = Field(gt=0, le=0.1)
    # Each scope needs verified stories from at least three streams (user decision 2026-11-12).
    min_source_streams_per_scope: int = Field(ge=3, le=3)
    # Streams count over verified stories of the scope published in this many days before
    # the period, not just the current run (user decision 2026-11-10).
    source_stream_window_days: int = Field(gt=0)


class LLMSettings(StrictModel):
    lock_ttl_minutes: int = Field(gt=0)
    evidence_segment_chars: int = Field(gt=0, le=1000)
    relevance_scale: list[int]
    max_error_rate: float = Field(gt=0, le=0.1)
    api_url: str
    timeout_seconds: float = Field(gt=0)
    max_input_chars: int = Field(gt=0)
    max_output_tokens: int = Field(gt=0)
    max_calls_per_run: int = Field(gt=0)
    max_cost_usd_per_run: float = Field(gt=0)
    max_stories_per_scope: int = Field(gt=0)
    max_documents_per_story: int = Field(ge=1)
    max_repair_attempts: int = Field(ge=0, le=1)
    triage_input_chars: int = Field(gt=0)
    triage_max_output_tokens: int = Field(gt=0)
    prompt_version: str
    # Above this share of Hangul, kana or Han characters, a Vietnamese field is rejected.
    max_foreign_script_ratio: float = Field(gt=0, lt=1)
    check_max_output_tokens: int = Field(gt=0)
    check_prompt: str = Field(min_length=1)
    check_prompt_version: str
    check_output_dir: Path


class TranslationSettings(StrictModel):
    """Post-publication Vietnamese translation of reader-facing text."""

    enabled: bool
    prompt_version: str
    batch_size: int = Field(gt=0, le=100)
    max_output_tokens: int = Field(gt=0)
    foreign_terms: list[str] = Field(default_factory=list)
    # Used only with TRANSLATION_PROVIDER=gemini (user choice 24/11/2026).
    gemini_api_url: str = "https://generativelanguage.googleapis.com/v1beta/models"


class TrendSettings(StrictModel):
    min_observed_weeks: int = Field(ge=2)
    baseline_weeks: int = Field(ge=1)
    min_stories_for_signal: int = Field(ge=1)
    min_week_stories: int = Field(ge=1)
    share_change_points: float = Field(gt=0)
    example_links: int = Field(ge=1)


class MarketSummarySettings(StrictModel):
    enabled: bool = False
    prompt_version: str = Field(default="market-reading-v2", min_length=1)
    max_cost_usd_per_run: float = Field(default=0.30, gt=0)


class DeliverySettings(StrictModel):
    lock_ttl_minutes: int = Field(gt=0)
    top_stories_in_email: int = Field(ge=1)
    min_files_per_month: int = Field(ge=1)
    output_dir: Path
    outbox_dir: Path
    subject: str = Field(pattern=r"\{week\}")
    # 15/11/2026: rule-based notable items shown in the dashboard, Excel summary and email.
    signals_in_report: int = Field(default=5, ge=1, le=10)
    extra_sections: bool = True
    outbox_only: bool = False
    open_questions_in_report: int = Field(default=5, ge=1, le=20)
    market_summary: MarketSummarySettings = Field(default_factory=MarketSummarySettings)


class DashboardSettings(StrictModel):
    topic_workspace: bool = True
    topic_workspace_db: Path = Path("data/topic_workspace.db")
    discourse_review: bool = False
    personal_assistant: bool = False
    collected_preview_rows: int = Field(gt=0)
    stories_per_page: int = Field(default=10, gt=0, le=50)
    # Page opened without a ?page= link; "about" restores the 13/11 start page.
    start_page: Literal["quick_overview", "about"] = "quick_overview"
    hot_window_days: int = Field(default=7, gt=0)
    hot_limit: int = Field(default=5, gt=0, le=20)


class ChatAgentSettings(StrictModel):
    enabled: bool = False
    prompt_version: str = Field(default="chat-agent-v12", min_length=1)
    max_tool_calls: int = Field(default=6, ge=1, le=6)
    max_tool_chars: int = Field(default=6000, ge=500, le=20000)


class ChatPlanSettings(StrictModel):
    """Split a compound question into requested parts (TODO 7.1 A, 23/11/2026)."""

    enabled: bool = False
    # Appended to the answer prompt version while enabled, so logs tell the prompts apart.
    prompt_version: str = Field(default="plan-v6.1", min_length=1)
    max_parts: int = Field(default=4, ge=2, le=6)
    max_output_tokens: int = Field(default=2100, gt=0)


class ChatAdaptiveSettings(StrictModel):
    """Length by question type, evidence-based insight and the router's `need` (TODO 7.5 B)."""

    # Answer and verifier rules. Off keeps the chat-v12 prompts byte for byte.
    enabled: bool = False
    # Appended to the answer prompt version while enabled, so logs tell the prompts apart.
    prompt_version: str = Field(default="adaptive-v3", min_length=1)
    # Ask the router for `need` and log it. It does not change retrieval yet.
    route_need: bool = False
    need_prompt_version: str = Field(default="need-v1", min_length=1)


class ChatVisualSettings(StrictModel):
    enabled: bool = False
    auto: bool = False
    max_per_answer: int = Field(default=2, ge=1, le=6)
    min_line_points: int = Field(default=3, ge=3)
    max_bar_groups: int = Field(default=7, ge=2)
    max_flow_nodes: int = Field(default=12, ge=2)
    max_label_chars: int = Field(default=80, ge=20, le=200)


class ChatCompanionSettings(StrictModel):
    """Assistant behaviour around the verified answer (25/11/2026); off means chat-v23 as is."""

    # Presentation of verified sentences only; claims and citations stay unchanged.
    group_paragraphs: bool = False
    local_dates: bool = False
    # A one-story answer ends with its publication date, source count and review flag.
    provenance: bool = False
    # Tracking and entity requests answered by code; saving needs a click.
    commands: bool = False
    # 27/11/2026: the chat agent may offer to add a published name to the entity catalogue;
    # the row is written only when the reader presses the button.
    register_entities: bool = False
    # 27/11/2026: route subscription, report-group, and entity-tracking requests to the tool
    # agent while regular Q&A stays on the router.
    action_agent: bool = False
    scope_terms: dict[str, list[str]] = Field(default_factory=dict)
    # Model-facing changes stay off until a paired run shows they help.
    focused_retrieval: bool = False
    behavior_enabled: bool = False
    behavior_version: str = Field(default="assistant-v3", min_length=1)
    article_focus: bool = False
    article_version: str = Field(default="article-v1", min_length=1)
    # Analyst-brief layout: the writer tags each sentence with a role and code renders the lead,
    # a table across subjects, notable changes, one cross-source observation and gaps.
    brief_layout: bool = False
    brief_version: str = Field(default="brief-v1", min_length=1)
    # sections-v1 (26/11/2026): with brief_layout on, replaces the brief roles with the project
    # user's edited example: a lead, short headed sections with bulleted points, the gap line
    # and a closing sentence. Review flags and dates stay in the source list.
    section_layout: bool = False
    section_version: str = Field(default="sections-v2", min_length=1)
    related_story_limit: int = Field(default=3, ge=1, le=6)


class ChatbotSettings(StrictModel):
    """Q&A over published snapshots (docs/chatbot_rag_research.md); values are assumptions."""

    prompt_version: str
    temperature: float | None = Field(default=None, ge=0, le=2)
    chunker_version: str
    index_attempts: int = Field(default=3, ge=1, le=5)
    # Maximum characters per chunk by source language; "default" covers the rest.
    chunk_chars: dict[str, int]
    max_question_chars: int = Field(gt=0, le=4000)
    context_turns: int = Field(ge=0, le=20)
    story_top_k: int = Field(gt=0)
    chunk_top_k: int = Field(gt=0)
    max_context_chars: int = Field(gt=0)
    excerpt_chars: int = Field(gt=0, le=1000)
    max_excerpts_per_article: int = Field(ge=1)
    # Published summary sentences of the one cited story appended after a short answer.
    story_context_sentences: int = Field(default=0, ge=0, le=3)
    # A question across countries takes the best story of each country among this many top
    # retrieval hits first; 0 keeps plain relevance order.
    country_spread_pool: int = Field(default=0, ge=0, le=200)
    # facts-v1 (27/11/2026): verified figures of the ranked stories past chunk_top_k join a news
    # answer as fact lines, with week-over-week changes computed by code, in their own budget.
    fact_supplement: bool = False
    fact_supplement_version: str = Field(default="facts-v1", min_length=1)
    fact_supplement_items: int = Field(default=12, ge=0, le=40)
    fact_supplement_chars: int = Field(default=3000, ge=0)
    # Verified facts of the one cited story that the answer left out, copied into one sentence.
    story_context_facts: int = Field(default=0, ge=0, le=4)
    # Summary sentences matching these patterns are commentary or background, never appended.
    story_context_blocked_patterns: list[str] = []
    # Closest published stories listed by date when no checked sentence is left; 0 keeps the
    # bare fallback line.
    fallback_stories: int = Field(default=0, ge=0, le=5)
    # A Latin name in at most this many stories may widen a scope that lacks it; 0 turns it off.
    named_story_limit: int = Field(default=0, ge=0, le=50)
    max_output_tokens: int = Field(gt=0)
    route_max_output_tokens: int = Field(gt=0)
    # Reasoning effort for the answer writer only; "" sends none and keeps the model default.
    # Reasoning tokens count against max_output_tokens, so the writer gets this many more.
    writer_reasoning_effort: Literal["", "none", "low", "medium", "high"] = ""
    writer_reasoning_tokens: int = Field(default=3000, ge=0)
    max_calls_per_answer: int = Field(ge=3, le=10)
    max_cost_usd_per_answer: float = Field(gt=0)
    max_cost_usd_per_day: float = Field(gt=0)
    max_answers_per_day: int = Field(gt=0)
    max_repair_attempts: int = Field(ge=0, le=1)
    history_days: int = Field(gt=0)
    max_memories_per_user: int = Field(ge=0)
    max_memory_chars: int = Field(gt=0)
    refusal_patterns: dict[
        Literal["medical", "strategy", "full_text", "unpublished", "external_action"], list[str]
    ]
    advice_patterns: list[str]
    memory_blocked_patterns: list[str]
    # Words that mark a fact lookup question per Fact.kind (15/11/2026, assumption).
    fact_kind_terms: dict[
        Literal["price", "capacity", "demand", "funding", "policy", "service", "technology"],
        list[str],
    ] = {}
    max_fact_items: int = Field(default=12, gt=0, le=40)
    agent: ChatAgentSettings = Field(default_factory=ChatAgentSettings)
    plan: ChatPlanSettings = Field(default_factory=ChatPlanSettings)
    adaptive: ChatAdaptiveSettings = Field(default_factory=ChatAdaptiveSettings)
    visuals: ChatVisualSettings = Field(default_factory=ChatVisualSettings)
    companion: ChatCompanionSettings = Field(default_factory=ChatCompanionSettings)

    @model_validator(mode="after")
    def check_patterns(self) -> "ChatbotSettings":
        if "default" not in self.chunk_chars or any(v <= 0 for v in self.chunk_chars.values()):
            raise ValueError("chatbot.chunk_chars needs a positive default")
        patterns = [p for items in self.refusal_patterns.values() for p in items]
        for pattern in [*patterns, *self.advice_patterns, *self.memory_blocked_patterns]:
            re.compile(pattern)
        return self


class AssistantDigestSettings(StrictModel):
    max_items: int = Field(default=5, gt=0)
    min_absence_hours: int = Field(default=12, ge=0)


class AssistantWatchSettings(StrictModel):
    max_per_user: int = Field(default=10, gt=0)
    days: int = Field(default=60, gt=0)
    max_reruns_per_run: int = Field(default=20, gt=0)
    min_retrieval_score: float = Field(default=0.55, ge=0, le=1)


class AssistantSummarySettings(StrictModel):
    enabled: bool = False
    prompt_version: str = Field(default="topic-summary-v1", min_length=1)
    max_sentences: int = Field(default=6, gt=0)
    max_stories: int = Field(default=12, gt=0)
    max_topics_per_run: int = Field(default=30, gt=0)
    max_cost_usd_per_run: float = Field(default=0.5, gt=0)


class AssistantPrepSettings(StrictModel):
    max_facts: int = Field(default=30, gt=0)
    max_stories: int = Field(default=15, gt=0)


class EntitySettings(StrictModel):
    suggest_min_stories: int = Field(default=2, ge=2)
    suggest_window_days: int = Field(default=42, gt=0)
    alias_cosine: float = Field(default=0.85, ge=0, le=1)


class AssistantSettings(StrictModel):
    roles: list[str] = Field(default_factory=lambda: ["Nghiên cứu", "Kinh doanh", "Sản phẩm"])
    event_days: int = Field(default=30, gt=0)
    suggest_after_events: int = Field(default=5, gt=0)
    digest: AssistantDigestSettings = Field(default_factory=AssistantDigestSettings)
    watch: AssistantWatchSettings = Field(default_factory=AssistantWatchSettings)
    summary: AssistantSummarySettings = Field(default_factory=AssistantSummarySettings)
    prep: AssistantPrepSettings = Field(default_factory=AssistantPrepSettings)


class EdaSettings(StrictModel):
    output_dir: Path
    crawl_dir: Path
    legacy_before: date
    random_seed: int
    excluded_samples_per_scope: int = Field(ge=0)
    context_chars: int = Field(gt=0, le=500)
    near_duplicate_documents: int = Field(ge=0, le=1000)
    near_duplicate_max_chars: int = Field(gt=0)
    shingle_size: int = Field(gt=0)
    near_duplicate_threshold: float = Field(gt=0, le=1)


class EvaluationSettings(StrictModel):
    output_dir: Path
    max_documents: int = Field(gt=0)
    random_seed: int
    max_calls_per_run: int = Field(gt=0)
    max_cost_usd_per_run: float = Field(gt=0)
    max_output_tokens: int = Field(gt=0)
    prompt_version: str
    semantic_min_similarity: float = Field(ge=-1, le=1)
    useful_relevance: int = Field(ge=1, le=3)
    event_context_chars: int = Field(gt=0)
    audit_source_ids: list[str]
    audit_articles_per_source: int = Field(ge=0)
    corpus_start: date | None = None
    train_weeks: int = Field(gt=0)
    test_weeks: int = Field(gt=0)
    # V3 reciprocal rank fusion constant for the offline E5 comparison only.
    rrf_k: int = Field(gt=0)
    # Bootstrap replicates for the one-standard-error weight selection and stability report.
    selection_bootstrap: int = Field(ge=0)


class RankingLabelSettings(StrictModel):
    """AI proxy grades for E5 when no human judges exist; research only, never runtime."""

    output_dir: Path
    # Indexes into ranking_survey.llm_personas: two independent raters, one adjudicator.
    rater_personas: list[int] = Field(min_length=2, max_length=2)
    adjudicator_persona: int = Field(ge=0)
    excerpt_chars: int = Field(gt=0)
    max_documents: int = Field(ge=1)
    max_output_tokens: int = Field(gt=0)
    max_cost_usd: float = Field(gt=0)
    prompt_version: str
    # Listwise mode: one call grades a whole week x scope list.
    listwise_excerpt_chars: int = Field(gt=0)
    listwise_max_output_tokens: int = Field(gt=0)
    listwise_prompt_version: str


class SurveyLevels(StrictModel):
    relevance: list[int] = Field(min_length=2)
    age_days: list[int] = Field(min_length=2)
    independent_sources: list[int] = Field(min_length=2)


class SurveySettings(StrictModel):
    """Pairwise preference survey for E5; research only, never read by runtime ranking."""

    output_dir: Path
    random_seed: int
    versions: int = Field(ge=1)
    tasks_per_version: int = Field(ge=4)
    repeated_tasks: int = Field(ge=0)
    levels: SurveyLevels
    half_life_grid: list[float] = Field(min_length=1)
    saturation_grid: list[int] = Field(min_length=1)
    ridge: float = Field(gt=0)
    bootstrap_samples: int = Field(ge=0)
    # AI proxy respondents when no business users can answer; never human evidence.
    llm_personas: list[str] = Field(min_length=1)
    llm_max_cost_usd: float = Field(gt=0)
    llm_max_output_tokens: int = Field(gt=0)
    llm_prompt_version: str


class PipelineConfig(StrictModel):
    timezone: str
    backfill_weeks: int = Field(gt=0)
    dimension_labels: dict[str, str]
    crawler: Crawler
    web_search: WebSearchSettings = Field(default_factory=WebSearchSettings)
    browser: BrowserSettings
    extraction: dict[str, Any]
    prefilter: dict[str, int]
    # Regexes on the URL path of a fetched document; a match is a listing, not an article.
    listing_url_patterns: list[str] = Field(default_factory=list)
    market_signals: dict[str, list[str]]
    scope_only_streams: list[
        Literal["newsletter_website", "web_crawl", "search_engine", "social_community"]
    ]
    story_merge: dict[str, float]
    # Spelling variants of a market -> one Vietnamese name for Sheet 2 country counts.
    country_aliases: dict[str, str] = Field(default_factory=dict)
    embedding: dict[str, Any]
    llm: LLMSettings
    translation: TranslationSettings
    trends: TrendSettings
    ranking: dict[str, Any]
    publish_gate: PublishGate
    delivery: DeliverySettings
    dashboard: DashboardSettings
    chatbot: ChatbotSettings
    assistant: AssistantSettings = Field(default_factory=AssistantSettings)
    entities: EntitySettings = Field(default_factory=EntitySettings)
    eda: EdaSettings
    evaluation: EvaluationSettings
    ranking_survey: SurveySettings
    ranking_labels: RankingLabelSettings
    alerts: dict[str, float]
    retention: dict[str, int]


class Rubric(StrictModel):
    path: Path
    text: str = Field(min_length=50)


class Configuration(StrictModel):
    pipeline: PipelineConfig
    sources: Sources
    domains: list[DomainPack]
    rubrics: dict[str, Rubric]
    entities_file: Path = Field(default=Path("config/entities.yaml"), exclude=True)


def read_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_config(root: Path = Path("config")) -> Configuration:
    pipeline = PipelineConfig.model_validate(read_yaml(root / "pipeline.yaml"))
    sources = Sources.model_validate(read_yaml(root / "sources.yaml"))
    domains = [
        DomainPack.model_validate(read_yaml(p)) for p in sorted((root / "domains").glob("*.yaml"))
    ]
    if not domains:
        raise ValueError("No domain packs found")
    if len({d.domain_id for d in domains}) != len(domains):
        raise ValueError("Duplicate domain_id")
    if len({s.id for s in sources.sources}) != len(sources.sources):
        raise ValueError("Duplicate source id")
    for source in sources.sources:
        if source.group not in sources.source_groups:
            raise ValueError(f"Unknown source_group: {source.group}")
    rubrics = {}
    for domain in domains:
        if set(domain.source_groups) - sources.source_groups.keys():
            raise ValueError(f"Unknown source_group in {domain.domain_id}")
        if not domain.dimensions or set(domain.dimensions) - pipeline.dimension_labels.keys():
            raise ValueError(f"Invalid information dimension in {domain.domain_id}")
        if domain.status == "active" and not domain.topics:
            raise ValueError(f"Active domain {domain.domain_id} needs trend topics")
        if (domain.topic_aliases.keys() | domain.topic_descriptions.keys()) - domain.topics.keys():
            raise ValueError(f"Unknown topic metadata in {domain.domain_id}")
        if domain.status == "active" and not any(domain.filter_terms.values()):
            raise ValueError(f"Active domain {domain.domain_id} needs filter_terms")
        path = (root / domain.relevance_rubric).resolve()
        if not path.is_relative_to((root / "rubrics").resolve()):
            raise ValueError("Rubric must stay inside config/rubrics")
        rubrics[domain.domain_id] = Rubric(path=path, text=path.read_text(encoding="utf-8"))
    if not pipeline.market_signals or any(
        not terms or any(not term.strip() for term in terms)
        for terms in pipeline.market_signals.values()
    ):
        raise ValueError("market_signals needs nonempty categories and terms")
    config = Configuration(
        pipeline=pipeline,
        sources=sources,
        domains=domains,
        rubrics=rubrics,
        entities_file=root / "entities.yaml",
    )
    from bc02.pipeline.entities import load_entities

    load_entities(config)
    return config
