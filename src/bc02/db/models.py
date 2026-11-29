"""Application tables: publication snapshots per scope and period, plus the crawl frontier."""

from datetime import UTC, datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class SourceRow(Base):
    __tablename__ = "sources"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str]
    connector: Mapped[str]
    publisher: Mapped[str]
    stream: Mapped[str]
    tier: Mapped[str]
    enabled: Mapped[bool] = mapped_column(default=False)
    config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class CrawlRun(Base):
    __tablename__ = "crawl_runs"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    status: Mapped[str] = mapped_column(default="running")
    fixture: Mapped[bool] = mapped_column(default=True)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class RawDocument(Base):
    __tablename__ = "raw_documents"
    __table_args__ = (UniqueConstraint("canonical_url", "content_hash"),)
    id: Mapped[str] = mapped_column(String, primary_key=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("sources.id"))
    run_id: Mapped[str] = mapped_column(ForeignKey("crawl_runs.id"))
    canonical_url: Mapped[str]
    content_hash: Mapped[str]
    text: Mapped[str] = mapped_column(Text)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Domain(Base):
    __tablename__ = "domains"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str]
    pack: Mapped[dict[str, Any]] = mapped_column(JSON)
    published_run_id: Mapped[str | None] = mapped_column(ForeignKey("crawl_runs.id"))


class Story(Base):
    __tablename__ = "stories"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Article(Base):
    __tablename__ = "articles"
    id: Mapped[str] = mapped_column(ForeignKey("raw_documents.id"), primary_key=True)
    story_id: Mapped[str] = mapped_column(ForeignKey("stories.id"))
    title: Mapped[str]
    language: Mapped[str]
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    embedding: Mapped[list[float]] = mapped_column(JSON().with_variant(Vector(1024), "postgresql"))


class StoryDomain(Base):
    __tablename__ = "story_domains"
    story_id: Mapped[str] = mapped_column(ForeignKey("stories.id"), primary_key=True)
    domain_id: Mapped[str] = mapped_column(ForeignKey("domains.id"), primary_key=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("crawl_runs.id"), primary_key=True)
    dimension: Mapped[str]
    relevance: Mapped[int]
    score: Mapped[float] = mapped_column(Float)
    title: Mapped[str]
    summary: Mapped[str] = mapped_column(Text)
    country: Mapped[str]
    language: Mapped[str]
    tier: Mapped[str]
    flags: Mapped[list[str]] = mapped_column(JSON)
    links: Mapped[list[str]] = mapped_column(JSON)
    topics: Mapped[list[str]] = mapped_column(JSON, default=list)
    published_date: Mapped[str]
    collected_date: Mapped[str] = mapped_column(default="[Chưa có thông tin]")
    # Publishers after removing reposts and seeding (BRD 3.5).
    independent_sources: Mapped[int] = mapped_column(default=0)
    flag_reasons: Mapped[list[str]] = mapped_column(JSON, default=list)
    product_specs: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    highlights: Mapped[list[str]] = mapped_column(JSON, default=list)
    contradictions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    selected: Mapped[bool] = mapped_column(default=False)


class EnrichmentRun(Base):
    __tablename__ = "enrichment_runs"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    story_id: Mapped[str] = mapped_column(ForeignKey("stories.id"))
    domain_id: Mapped[str] = mapped_column(ForeignKey("domains.id"))
    run_id: Mapped[str] = mapped_column(ForeignKey("crawl_runs.id"))
    model: Mapped[str]
    prompt_version: Mapped[str]
    cost: Mapped[float]
    valid: Mapped[bool]
    result: Mapped[dict[str, Any]] = mapped_column(JSON)


class Translation(Base):
    """Cached Vietnamese text for one source string; a display layer over published snapshots.

    The key hashes the source text. The recorded prompt version determines when to refresh it.
    """

    __tablename__ = "translations"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    source_text: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    model: Mapped[str]
    prompt_version: Mapped[str]
    cost: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ReportDelivery(Base):
    """One weekly email per data mode; the key makes a rerun in the same week a no-op."""

    __tablename__ = "report_deliveries"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    week: Mapped[str]
    fixture: Mapped[bool]
    kind: Mapped[str]
    # Published run per scope included in the file; empty for a no-news notice.
    run_ids: Mapped[dict[str, str]] = mapped_column(JSON, default=dict)
    stories: Mapped[int] = mapped_column(default=0)
    file_name: Mapped[str | None]
    # Only the count: recipient addresses stay in the environment.
    recipients: Mapped[int] = mapped_column(default=0)
    transport: Mapped[str]
    status: Mapped[str] = mapped_column(default="sent")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Feedback(Base):
    __tablename__ = "feedback"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    story_id: Mapped[str] = mapped_column(ForeignKey("stories.id"))
    domain_id: Mapped[str] = mapped_column(ForeignKey("domains.id"))
    run_id: Mapped[str] = mapped_column(ForeignKey("crawl_runs.id"))
    value: Mapped[str]
    sender: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CrawlUrl(Base):
    """Crawl frontier: one row per canonical link, with why it was kept or dropped.

    Holds metadata only (no article text), so link-level funnels and EDA survive reruns.
    """

    __tablename__ = "crawl_urls"
    canonical_url: Mapped[str] = mapped_column(String, primary_key=True)
    source_id: Mapped[str] = mapped_column(String, index=True)
    stream: Mapped[str]
    status: Mapped[str] = mapped_column(String, index=True)
    reason: Mapped[str] = mapped_column(default="")
    title: Mapped[str] = mapped_column(default="")
    published: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    date_source: Mapped[str] = mapped_column(default="")
    attempts: Mapped[int] = mapped_column(default=0)
    raw_id: Mapped[str | None]
    run_id: Mapped[str]
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RagStoryDoc(Base):
    """Vietnamese verified text of one published (story, scope, period) for retrieval."""

    __tablename__ = "rag_story_docs"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    story_id: Mapped[str] = mapped_column(ForeignKey("stories.id"), index=True)
    domain_id: Mapped[str] = mapped_column(ForeignKey("domains.id"))
    run_id: Mapped[str] = mapped_column(ForeignKey("crawl_runs.id"))
    text: Mapped[str] = mapped_column(Text)
    text_hash: Mapped[str]
    embedding: Mapped[list[float]] = mapped_column(JSON().with_variant(Vector(1024), "postgresql"))
    model: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RagChunk(Base):
    """Paragraph chunk of a source article that belongs to a published story."""

    __tablename__ = "rag_chunks"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    article_id: Mapped[str] = mapped_column(ForeignKey("raw_documents.id"), index=True)
    story_id: Mapped[str] = mapped_column(ForeignKey("stories.id"), index=True)
    position: Mapped[int]
    language: Mapped[str]
    url: Mapped[str]
    # Title, source and date: added before embedding and keyword search, never displayed alone.
    heading: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(JSON().with_variant(Vector(1024), "postgresql"))
    chunker_version: Mapped[str]
    model: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ChatSession(Base):
    __tablename__ = "chat_sessions"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    user_name: Mapped[str] = mapped_column(String, index=True)
    title: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ChatMessage(Base):
    """One answer log. Since 13/11/2026 content is empty; payload keeps the context log."""

    __tablename__ = "chat_messages"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("chat_sessions.id"), index=True)
    role: Mapped[str]
    content: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    model: Mapped[str] = mapped_column(default="")
    prompt_version: Mapped[str] = mapped_column(default="")
    cost: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ChatMemory(Base):
    """A work preference the user stated, reused in later conversations until it expires."""

    __tablename__ = "chat_memories"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    user_name: Mapped[str] = mapped_column(String, index=True)
    text: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ApprovedEntity(Base):
    """Entities a reader added from the chatbot; merged with config/entities.yaml on read."""

    __tablename__ = "approved_entities"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    kind: Mapped[str] = mapped_column(String)
    country: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DashboardAccount(Base):
    __tablename__ = "dashboard_accounts"
    __table_args__ = (
        CheckConstraint("user_name IN ('admin', 'demo')", name="ck_dashboard_accounts_user_name"),
    )

    user_name: Mapped[str] = mapped_column(String(16), primary_key=True)
    password_hash: Mapped[str] = mapped_column(String(128))


class UserProfile(Base):
    __tablename__ = "user_profiles"

    user_name: Mapped[str] = mapped_column(String, primary_key=True)
    full_name: Mapped[str] = mapped_column(String, default="")
    display_name: Mapped[str] = mapped_column(String, default="")
    roles: Mapped[list[str]] = mapped_column(JSON, default=list)
    domains: Mapped[list[str]] = mapped_column(JSON, default=list)
    countries: Mapped[list[str]] = mapped_column(JSON, default=list)
    fact_kinds: Mapped[list[str]] = mapped_column(JSON, default=list)
    detail: Mapped[str | None] = mapped_column(String)
    watched_entities: Mapped[list[dict[str, str]]] = mapped_column(JSON, default=list)
    report_audience: Mapped[str] = mapped_column(String, default="")
    report_group: Mapped[str] = mapped_column(String, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class UserEvent(Base):
    __tablename__ = "user_events"
    __table_args__ = (Index("ix_user_events_user_time", "user_name", "created_at"),)

    id: Mapped[str] = mapped_column(String, primary_key=True)
    user_name: Mapped[str]
    kind: Mapped[str]
    target: Mapped[str]
    facets: Mapped[dict[str, list[str]]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )


class UserVisit(Base):
    __tablename__ = "user_visits"

    user_name: Mapped[str] = mapped_column(String, primary_key=True)
    previous_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    current_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WatchedQuestion(Base):
    __tablename__ = "watched_questions"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    user_name: Mapped[str] = mapped_column(index=True)
    question: Mapped[str] = mapped_column(Text)
    context: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(default="waiting")
    answer: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    answer_digest: Mapped[str] = mapped_column(default="")
    checked_run_id: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class TopicSummary(Base):
    __tablename__ = "topic_summaries"
    __table_args__ = (UniqueConstraint("topic_id", "domain_id", "run_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True)
    topic_id: Mapped[str]
    domain_id: Mapped[str]
    run_id: Mapped[str]
    week: Mapped[str]
    sentences: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    status: Mapped[str]
    model: Mapped[str]
    prompt_version: Mapped[str]
    cost: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SummaryRead(Base):
    __tablename__ = "summary_reads"

    user_name: Mapped[str] = mapped_column(String, primary_key=True)
    topic_id: Mapped[str] = mapped_column(String, primary_key=True)
    summary_id: Mapped[str] = mapped_column(ForeignKey("topic_summaries.id", ondelete="CASCADE"))
    read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MarketSummary(Base):
    __tablename__ = "market_summaries"
    __table_args__ = (UniqueConstraint("week", "signature"),)

    id: Mapped[str] = mapped_column(String, primary_key=True)
    week: Mapped[str]
    signature: Mapped[str]
    run_ids: Mapped[dict[str, str]] = mapped_column(JSON)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    model: Mapped[str]
    prompt_version: Mapped[str]
    cost: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class JobLock(Base):
    """Cross-process lock so the scheduler, CLI and dashboard never crawl at the same time."""

    __tablename__ = "job_locks"
    name: Mapped[str] = mapped_column(String, primary_key=True)
    holder: Mapped[str]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
