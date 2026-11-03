"""Validate configuration and cross-file references before running jobs."""

from pathlib import Path
from typing import Any, Literal

import yaml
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
    # Controlled trend vocabulary: the LLM may only pick these ids.
    topics: dict[str, str] = Field(default_factory=dict)
    source_groups: list[str]
    relevance_rubric: str
    ranking: Ranking
    schedule: str


class Source(StrictModel):
    id: str
    name: str
    connector: Literal["rss", "web_list", "naver", "web_search"]
    group: str
    stream: Literal["newsletter_website", "web_crawl", "search_engine"]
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

    @model_validator(mode="after")
    def check_query_url(self) -> "Source":
        if self.query_url is not None and "{query}" not in self.query_url:
            raise ValueError(f"query_url of {self.id} needs a {{query}} placeholder")
        if self.query_terms and self.query_url is None:
            raise ValueError(f"query_terms of {self.id} need a query_url")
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


class PublishGate(StrictModel):
    blocked_domains_allowed: Literal[0]
    min_story_link_coverage: float = Field(ge=1, le=1)
    max_llm_error_rate: float = Field(gt=0, le=0.1)
    min_source_streams_per_scope: int = Field(ge=3)


class LLMSettings(StrictModel):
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
    prompt_version: str
    check_max_output_tokens: int = Field(gt=0)
    check_prompt: str = Field(min_length=1)
    check_prompt_version: str
    check_output_dir: Path


class TrendSettings(StrictModel):
    min_observed_weeks: int = Field(ge=2)
    baseline_weeks: int = Field(ge=1)
    min_stories_for_signal: int = Field(ge=1)
    rising_ratio: float = Field(gt=1)
    example_links: int = Field(ge=1)


class DeliverySettings(StrictModel):
    top_stories_in_email: int = Field(ge=1)
    min_files_per_month: int = Field(ge=1)
    output_dir: Path
    outbox_dir: Path
    subject: str = Field(pattern=r"\{week\}")


class DashboardSettings(StrictModel):
    collected_preview_rows: int = Field(gt=0)
    stories_per_page: int = Field(default=10, gt=0, le=50)


class PipelineConfig(StrictModel):
    timezone: str
    backfill_weeks: int = Field(gt=0)
    dimension_labels: dict[str, str]
    crawler: Crawler
    extraction: dict[str, Any]
    prefilter: dict[str, int]
    story_merge: dict[str, float]
    embedding: dict[str, Any]
    llm: LLMSettings
    trends: TrendSettings
    ranking: dict[str, Any]
    publish_gate: PublishGate
    delivery: DeliverySettings
    dashboard: DashboardSettings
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


def read_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_config(root: Path = Path("config")) -> Configuration:
    if not (root / "blocklist.txt").is_file():
        raise FileNotFoundError(root / "blocklist.txt")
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
        path = (root / domain.relevance_rubric).resolve()
        if not path.is_relative_to((root / "rubrics").resolve()):
            raise ValueError("Rubric must stay inside config/rubrics")
        rubrics[domain.domain_id] = Rubric(path=path, text=path.read_text(encoding="utf-8"))
    return Configuration(pipeline=pipeline, sources=sources, domains=domains, rubrics=rubrics)
