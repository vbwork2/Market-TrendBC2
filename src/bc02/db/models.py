"""Application tables: publication snapshots per scope and period, plus the crawl frontier."""

from datetime import UTC, datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, Text, UniqueConstraint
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

    The key hashes the prompt version and source text, so a new prompt translates again.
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
    """One turn; user text is stored after masking emails, phone and ID numbers."""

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


class JobLock(Base):
    """Cross-process lock so the scheduler, CLI and dashboard never crawl at the same time."""

    __tablename__ = "job_locks"
    name: Mapped[str] = mapped_column(String, primary_key=True)
    holder: Mapped[str]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
