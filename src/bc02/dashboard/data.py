"""Read model for the E2E flow page: the contract the front-end needs from any backend.

Every view is an aggregate or configuration value. Raw article text and titles never cross
this boundary; article content reaches the dashboard only through published snapshots.
"""

import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.config import Configuration
from bc02.db.models import Article, CrawlRun, RawDocument

COLLECTION_STATUSES = ("collected", "empty")
PROCESSING_STATUSES = ("processing", "published", "held")


@dataclass(frozen=True)
class SourceView:
    id: str
    name: str
    group: str
    stream: str
    region: str
    languages: tuple[str, ...]
    tier: str
    enabled: bool
    query_feeds: int


@dataclass(frozen=True)
class SourceFunnel:
    source_id: str
    stream: str
    discovered: int
    too_old: int
    off_topic: int
    fetched: int
    failed: int
    saved: int
    topical_rate: float
    error: str


@dataclass(frozen=True)
class CollectionView:
    run_id: str
    started_at: datetime
    status: str
    sources: tuple[SourceFunnel, ...]

    def total(self, name: str) -> int:
        return sum(int(getattr(source, name)) for source in self.sources)


@dataclass(frozen=True)
class RawInventory:
    total: int
    unprocessed: int
    # Only unprocessed documents with a keyword scope hint are sent to the LLM.
    eligible: int = 0
    by_source: dict[str, int] = field(default_factory=dict)
    by_scope: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class GateCheck:
    id: str
    label: str
    value: Any
    threshold: str
    passed: bool


@dataclass(frozen=True)
class ProcessingView:
    run_id: str
    started_at: datetime
    status: str
    metrics: dict[str, Any]
    publication: dict[str, bool]
    gate: dict[str, tuple[GateCheck, ...]]


@dataclass(frozen=True)
class Readiness:
    id: str
    label: str
    detail: str
    ready: bool


@dataclass(frozen=True)
class ScopePublication:
    domain_id: str
    name: str
    published_run_id: str | None
    published_at: datetime | None


class FlowData(Protocol):
    def sources(self) -> list[SourceView]: ...
    def latest_collection(self) -> CollectionView | None: ...
    def raw_inventory(self) -> RawInventory: ...
    def latest_processing(self) -> ProcessingView | None: ...
    def readiness(self) -> list[Readiness]: ...
    def publications(self) -> list[ScopePublication]: ...


class DatabaseFlowData:
    """FlowData backed by the pipeline database and the validated configuration."""

    def __init__(self, engine: Engine, config: Configuration) -> None:
        self.engine = engine
        self.config = config

    def sources(self) -> list[SourceView]:
        return [
            SourceView(
                id=source.id,
                name=source.name,
                group=source.group,
                stream=source.stream,
                region=source.region,
                languages=tuple(source.languages),
                tier=source.tier,
                enabled=source.enabled,
                query_feeds=len(source.query_terms) if source.query_url else 0,
            )
            for source in self.config.sources.sources
        ]

    def latest_run(self, statuses: tuple[str, ...]) -> CrawlRun | None:
        with Session(self.engine) as session:
            return session.scalar(
                select(CrawlRun)
                .where(CrawlRun.fixture.is_(False), CrawlRun.status.in_(statuses))
                .order_by(CrawlRun.started_at.desc())
                .limit(1)
            )

    def latest_collection(self) -> CollectionView | None:
        run = self.latest_run(COLLECTION_STATUSES)
        if run is None:
            return None
        funnels = []
        for source_id, stats in run.metrics.get("sources", {}).items():
            funnels.append(
                SourceFunnel(
                    source_id=source_id,
                    stream=str(stats.get("stream", "")),
                    discovered=int(stats.get("discovered", 0)),
                    too_old=int(stats.get("too_old", 0)),
                    off_topic=int(stats.get("off_topic", 0)),
                    fetched=int(stats.get("fetched", 0)),
                    failed=int(stats.get("failed", 0)),
                    saved=int(stats.get("new", 0)) + int(stats.get("duplicates", 0)),
                    topical_rate=float(stats.get("topical_rate", 0.0)),
                    error=str(stats.get("error", "")),
                )
            )
        return CollectionView(run.id, run.started_at, run.status, tuple(funnels))

    def raw_inventory(self) -> RawInventory:
        with Session(self.engine) as session:
            live = (
                select(RawDocument)
                .join(CrawlRun, CrawlRun.id == RawDocument.run_id)
                .where(CrawlRun.fixture.is_(False))
            )
            documents = list(session.scalars(live))
            processed = set(
                session.scalars(
                    select(Article.id).where(Article.id.in_([doc.id for doc in documents]))
                )
            )
        by_source: dict[str, int] = {}
        by_scope: dict[str, int] = {}
        for doc in documents:
            by_source[doc.source_id] = by_source.get(doc.source_id, 0) + 1
            for scope in doc.details.get("candidate_scopes", []):
                by_scope[scope] = by_scope.get(scope, 0) + 1
        return RawInventory(
            total=len(documents),
            unprocessed=len(documents) - len(processed),
            eligible=sum(
                bool(doc.details.get("candidate_scopes")) and doc.id not in processed
                for doc in documents
            ),
            by_source=by_source,
            by_scope=by_scope,
        )

    def latest_processing(self) -> ProcessingView | None:
        run = self.latest_run(PROCESSING_STATUSES)
        if run is None:
            return None
        gate = {
            scope: tuple(GateCheck(**check) for check in checks)
            for scope, checks in run.metrics.get("gate", {}).items()
        }
        return ProcessingView(
            run_id=run.id,
            started_at=run.started_at,
            status=run.status,
            metrics={
                key: value
                for key, value in run.metrics.items()
                if key not in {"gate", "publication"}
            },
            publication=dict(run.metrics.get("publication", {})),
            gate=gate,
        )

    def readiness(self) -> list[Readiness]:
        required = self.config.pipeline.publish_gate.min_source_streams_per_scope
        streams = sorted(
            {source.stream for source in self.config.sources.sources if source.enabled}
        )
        contact = os.getenv("CONTACT_EMAIL", "")
        provider = os.getenv("LLM_PROVIDER", "fake")
        # Report only whether secrets exist; never read their values into the page.
        llm_ready = provider == "openai" and all(
            os.getenv(name) for name in ("OPENAI_API_KEY", "OPENAI_MODEL")
        )
        approved = os.getenv("BLOCKLIST_APPROVED", "false").lower() == "true"
        return [
            Readiness(
                "blocklist",
                "Blocklist được DPO và VinSOC duyệt",
                "BLOCKLIST_APPROVED=true" if approved else "BLOCKLIST_APPROVED=false",
                approved,
            ),
            Readiness(
                "sources_review",
                "Danh sách nguồn đã rà soát",
                f"review_status: {self.config.sources.review_status}",
                self.config.sources.review_status == "approved",
            ),
            Readiness(
                "contact",
                "Email liên hệ thật cho User-Agent",
                "Đã đặt" if contact and "example" not in contact else "Đang dùng giá trị mẫu",
                bool(contact) and "example" not in contact,
            ),
            Readiness(
                "llm",
                "LLM đã duyệt để trích xuất và kiểm chứng",
                f"LLM_PROVIDER={provider}" + ("" if llm_ready else ", thiếu cấu hình"),
                llm_ready,
            ),
            Readiness(
                "streams",
                "Đủ luồng nguồn đang bật",
                f"{len(streams)}/{required}: {', '.join(streams) or 'không có'}",
                len(streams) >= required,
            ),
        ]

    def publications(self) -> list[ScopePublication]:
        # The domains pointer is shared with fixture runs, so read live publication history.
        with Session(self.engine) as session:
            runs = list(
                session.scalars(
                    select(CrawlRun)
                    .where(CrawlRun.fixture.is_(False), CrawlRun.status.in_(PROCESSING_STATUSES))
                    .order_by(CrawlRun.started_at.desc())
                )
            )
        result = []
        for pack in self.config.domains:
            if pack.status != "active":
                continue
            run = next(
                (r for r in runs if r.metrics.get("publication", {}).get(pack.domain_id)), None
            )
            result.append(
                ScopePublication(
                    pack.domain_id,
                    pack.name,
                    run.id if run else None,
                    run.started_at if run else None,
                )
            )
        return result
