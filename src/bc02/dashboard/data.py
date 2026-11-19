"""Read model for the E2E flow page: the contract the front-end needs from any backend.

Collected document metadata is available for inspection. Raw article text never crosses
this boundary; summaries reach the dashboard only through published snapshots.
"""

import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session, load_only

from bc02.config import Configuration
from bc02.dashboard.time_display import publication_sort_key
from bc02.db.models import Article, CrawlRun, RawDocument, SourceRow
from bc02.pipeline.filtering import filter_signature

COLLECTION_STATUSES = ("collected", "empty", "partial")
PROCESSING_STATUSES = ("processing", "processing_failed", "published", "held")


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
    # Only current market candidates are eligible; processing always screens again.
    eligible: int = 0
    by_filter: dict[str, int] = field(default_factory=dict)
    by_source: dict[str, int] = field(default_factory=dict)
    by_scope: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class CollectedDocument:
    title: str
    url: str
    source: str
    published: str
    collected_at: datetime
    last_seen_at: datetime
    language: str
    scopes: tuple[str, ...]
    processed: bool
    filter_status: str = "unassessed"
    filter_reasons: tuple[str, ...] = ()
    eligible_scopes: tuple[str, ...] = ()
    id: str = ""
    source_id: str = ""
    stream: str = ""
    region: str = ""
    relevant_scopes: tuple[str, ...] = ()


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
    def collected_documents(
        self,
        status: str | None = None,
        scope: str | None = None,
        query: str = "",
        *,
        preview: bool = True,
        newest_published: bool = False,
    ) -> list[CollectedDocument]: ...
    def latest_processing(self) -> ProcessingView | None: ...
    def processing_history(self) -> list[ProcessingView]: ...
    def readiness(self) -> list[Readiness]: ...
    def publications(
        self, history: list[ProcessingView] | None = None
    ) -> list[ScopePublication]: ...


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
                select(RawDocument.id, RawDocument.source_id, RawDocument.details)
                .join(CrawlRun, CrawlRun.id == RawDocument.run_id)
                .where(CrawlRun.fixture.is_(False))
            )
            documents = list(session.execute(live))
            processed = set(
                session.scalars(
                    select(Article.id).where(Article.id.in_([doc.id for doc in documents]))
                )
            )
        by_source: dict[str, int] = {}
        by_scope: dict[str, int] = {}
        by_filter: dict[str, int] = {}
        eligible = 0
        signature = filter_signature(self.config)
        for doc in documents:
            by_source[doc.source_id] = by_source.get(doc.source_id, 0) + 1
            decision = doc.details.get("relevance_filter", {})
            current = decision.get("signature") == signature
            status = decision.get("status", "unassessed") if current else "unassessed"
            by_filter[status] = by_filter.get(status, 0) + 1
            eligible += int(
                current and bool(decision.get("eligible_scopes")) and doc.id not in processed
            )
            for scope in decision.get("eligible_scopes", []) if current else []:
                by_scope[scope] = by_scope.get(scope, 0) + 1
        return RawInventory(
            total=len(documents),
            unprocessed=len(documents) - len(processed),
            eligible=eligible,
            by_filter=by_filter,
            by_source=by_source,
            by_scope=by_scope,
        )

    def collected_documents(
        self,
        status: str | None = None,
        scope: str | None = None,
        query: str = "",
        *,
        preview: bool = True,
        newest_published: bool = False,
    ) -> list[CollectedDocument]:
        """Select metadata only; never load raw text into the dashboard process."""
        missing = str(self.config.pipeline.extraction["missing_value"])
        signature = filter_signature(self.config)
        with Session(self.engine) as session:
            rows = session.execute(
                select(
                    RawDocument.id.label("document_id"),
                    RawDocument.source_id,
                    RawDocument.canonical_url,
                    RawDocument.details,
                    RawDocument.last_seen_at,
                    CrawlRun.started_at,
                    SourceRow.name,
                    SourceRow.stream,
                    Article.id,
                )
                .join(CrawlRun, CrawlRun.id == RawDocument.run_id)
                .join(SourceRow, SourceRow.id == RawDocument.source_id)
                .outerjoin(Article, Article.id == RawDocument.id)
                .where(CrawlRun.fixture.is_(False))
                .order_by(RawDocument.last_seen_at.desc(), RawDocument.id)
            ).mappings()
            documents = []
            for row in rows:
                decision = row["details"].get("relevance_filter", {})
                if decision.get("signature") != signature:
                    decision = {}
                current_status = decision.get("status", "unassessed")
                eligible_scopes = tuple(decision.get("eligible_scopes", []))
                scoped = decision.get("scopes", {})
                if status and current_status != status:
                    continue
                if scope and scoped.get(scope, {}).get("status") not in {"candidate", "review"}:
                    continue
                if (
                    query.casefold()
                    not in (
                        str(row["details"].get("title", "")) + " " + row["canonical_url"]
                    ).casefold()
                ):
                    continue
                documents.append(
                    CollectedDocument(
                        title=str(row["details"].get("title") or missing),
                        url=row["canonical_url"],
                        source=row["name"],
                        published=str(row["details"].get("published") or missing),
                        collected_at=row["started_at"],
                        last_seen_at=row["last_seen_at"],
                        language=str(row["details"].get("language") or missing),
                        scopes=tuple(row["details"].get("candidate_scopes", [])),
                        processed=row["id"] is not None,
                        filter_status=current_status,
                        filter_reasons=tuple(decision.get("reasons", [])),
                        eligible_scopes=eligible_scopes,
                        id=row["document_id"],
                        source_id=row["source_id"],
                        stream=row["stream"],
                        region=str(row["details"].get("region") or missing),
                        relevant_scopes=tuple(
                            key
                            for key, value in scoped.items()
                            if value.get("status") in {"candidate", "review"}
                        ),
                    )
                )
                if (
                    preview
                    and not newest_published
                    and len(documents) >= self.config.pipeline.dashboard.collected_preview_rows
                ):
                    break
        if newest_published:
            timezone = self.config.pipeline.timezone
            documents.sort(
                key=lambda doc: publication_sort_key(doc.published, timezone), reverse=True
            )
        return (
            documents[: self.config.pipeline.dashboard.collected_preview_rows]
            if preview
            else documents
        )

    def latest_processing(self) -> ProcessingView | None:
        history = self.processing_history(limit=1)
        return history[0] if history else None

    def processing_history(self, *, limit: int | None = None) -> list[ProcessingView]:
        with Session(self.engine) as session:
            runs = session.scalars(
                select(CrawlRun)
                .options(
                    load_only(CrawlRun.id, CrawlRun.started_at, CrawlRun.status, CrawlRun.metrics)
                )
                .where(CrawlRun.fixture.is_(False), CrawlRun.status.in_(PROCESSING_STATUSES))
                .order_by(
                    CrawlRun.started_at.desc(),
                    CrawlRun.metrics["executed_at"].as_string().desc().nulls_last(),
                    CrawlRun.id.desc(),
                )
                .limit(limit)
            )
            return [
                ProcessingView(
                    run_id=run.id,
                    started_at=run.started_at,
                    status=run.status,
                    metrics={
                        key: value
                        for key, value in run.metrics.items()
                        if key not in {"gate", "publication"}
                    },
                    publication=dict(run.metrics.get("publication", {})),
                    gate={
                        scope: tuple(GateCheck(**check) for check in checks)
                        for scope, checks in run.metrics.get("gate", {}).items()
                    },
                )
                for run in runs
            ]

    def readiness(self) -> list[Readiness]:
        required = self.config.pipeline.publish_gate.min_source_streams_per_scope
        streams = sorted(
            {source.stream for source in self.config.sources.sources if source.enabled}
        )
        provider = os.getenv("LLM_PROVIDER", "fake")
        # Report only whether secrets exist; never read their values into the page.
        llm_ready = provider == "openai" and all(
            os.getenv(name) for name in ("OPENAI_API_KEY", "OPENAI_MODEL")
        )
        return [
            Readiness(
                "sources_review",
                "Danh sách nguồn đã rà soát",
                f"review_status: {self.config.sources.review_status}",
                self.config.sources.review_status == "approved",
            ),
            Readiness(
                "llm",
                "LLM đã duyệt để trích xuất và kiểm chứng",
                f"LLM_PROVIDER={provider}" + ("" if llm_ready else ", thiếu cấu hình"),
                llm_ready,
            ),
            Readiness(
                "embedding",
                "Embedding BGE-M3 thật",
                "Đã cấu hình" if os.getenv("BGE_M3_URL") else "Thiếu endpoint BGE-M3",
                os.getenv("EMBEDDING_PROVIDER") == "bge_m3" and bool(os.getenv("BGE_M3_URL")),
            ),
            Readiness(
                "streams",
                "Đủ luồng nguồn đang bật",
                f"Đang bật {len(streams)}, cần ít nhất {required}. "
                f"{', '.join(streams) or 'Không có luồng đang bật'}",
                len(streams) >= required,
            ),
        ]

    def publications(self, history: list[ProcessingView] | None = None) -> list[ScopePublication]:
        """Use the latest successful publication per scope in newest-first history."""
        # The domains pointer is shared with fixture runs, so read live publication history.
        if history is None:
            history = self.processing_history()
        result = []
        for pack in self.config.domains:
            if pack.status != "active":
                continue
            run = next((run for run in history if run.publication.get(pack.domain_id)), None)
            result.append(
                ScopePublication(
                    pack.domain_id,
                    pack.name,
                    run.run_id if run else None,
                    run.started_at if run else None,
                )
            )
        return result
