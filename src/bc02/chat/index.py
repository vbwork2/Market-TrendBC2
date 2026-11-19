"""Build the retrieval index from published snapshots only; safe to rerun.

Two levels (docs/chatbot_rag_research.md, section 4): the Vietnamese verified text of each
published story, and paragraph chunks of the source articles of those stories. Stories that
never passed the publish gate are not indexed, so the chatbot cannot reveal them.
"""

import logging
import re
from collections.abc import Mapping
from datetime import timedelta
from hashlib import sha256
from typing import Any

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from bc02.adapters.clients import EmbeddingClient
from bc02.config import Configuration
from bc02.dashboard.repository import published_rows
from bc02.db.locks import LockBusy, ensure_lock, job_lock
from bc02.db.models import Article, CrawlRun, RagChunk, RagStoryDoc, RawDocument, SourceRow
from bc02.observability import observation

SENTENCE_END = re.compile(r"(?<=[.!?。！？])\s+|(?<=[。！？])")
logger = logging.getLogger(__name__)


def digest(*parts: str) -> str:
    return sha256("\x1f".join(parts).encode("utf-8")).hexdigest()


def chunk_text(text: str, language: str, limits: Mapping[str, int]) -> list[str]:
    """Pack paragraphs up to the language limit; split longer paragraphs at sentence ends."""
    limit = limits.get(language, limits["default"])
    pieces: list[str] = []
    for paragraph in (line.strip() for line in text.splitlines()):
        if not paragraph:
            continue
        if len(paragraph) <= limit:
            pieces.append(paragraph)
            continue
        for sentence in SENTENCE_END.split(paragraph):
            sentence = sentence.strip()
            while len(sentence) > limit:
                pieces.append(sentence[:limit])
                sentence = sentence[limit:]
            if sentence:
                pieces.append(sentence)
    chunks: list[str] = []
    current = ""
    for piece in pieces:
        candidate = f"{current}\n{piece}" if current else piece
        if len(candidate) <= limit:
            current = candidate
        else:
            chunks.append(current)
            current = piece
    if current:
        chunks.append(current)
    return chunks


def story_key(row: Mapping[str, Any]) -> str:
    return digest(str(row["story_id"]), str(row["domain_id"]), str(row["run_id"]))


def story_text(row: Mapping[str, Any]) -> str:
    """Reader-facing verified fields, already translated to Vietnamese by published_rows."""
    lines = [str(row["title"]), str(row["summary"])]
    lines += [str(item) for item in row["highlights"]]
    lines += [
        f"{spec['product']} · {spec['attribute']}: {spec['value']}" for spec in row["product_specs"]
    ]
    return "\n".join(line for line in lines if line.strip())


def build_index(
    engine: Engine,
    config: Configuration,
    embedding: EmbeddingClient,
    demo: bool = False,
    *,
    run_id: str | None = None,
) -> dict[str, int]:
    """Embed new or changed story texts and chunks of their articles; skip what exists."""
    with (
        observation("chat.index", feature="indexing", enabled=not demo) as index,
        job_lock(
            engine, "chat_index", timedelta(minutes=config.pipeline.llm.lock_ttl_minutes)
        ) as holder,
    ):
        summary = index_locked(engine, config, embedding, demo, run_id, holder)
        index.update(output=summary)
        return summary


def index_locked(
    engine: Engine,
    config: Configuration,
    embedding: EmbeddingClient,
    demo: bool,
    run_id: str | None,
    holder: str,
) -> dict[str, int]:
    chat = config.pipeline.chatbot
    max_chars = int(config.pipeline.embedding["max_chars"])
    model = str(getattr(embedding, "model", "unknown"))
    rows = published_rows(engine, demo, include_history=True, evidence=True, run_id=run_id)
    summary = {"stories": 0, "story_docs": 0, "chunks": 0, "articles_without_text": 0}
    with Session(engine) as session:
        known_docs = indexed_hashes(session, rows, model)
        seen: set[str] = set()
        for row in rows:
            key = story_key(row)
            if key in seen:
                continue
            seen.add(key)
            text = story_text(row)
            text_hash = digest(text)
            if known_docs.get(key) == text_hash:
                continue
            session.merge(
                RagStoryDoc(
                    id=key,
                    story_id=row["story_id"],
                    domain_id=row["domain_id"],
                    run_id=row["run_id"],
                    text=text,
                    text_hash=text_hash,
                    embedding=embedding.embed(text[:max_chars]),
                    model=model,
                )
            )
            summary["story_docs"] += 1
        story_ids = sorted({str(row["story_id"]) for row in rows})
        summary["stories"] = len(story_ids)
        article_ids = {article for row in rows for article in row.get("article_ids", [])}
        known_chunks = set(
            session.scalars(
                select(RagChunk.id).where(
                    RagChunk.article_id.in_(article_ids),
                    RagChunk.chunker_version == chat.chunker_version,
                    RagChunk.model == model,
                )
            )
        )
        articles = session.execute(
            select(Article, RawDocument, SourceRow.name)
            .join(RawDocument, RawDocument.id == Article.id)
            .join(SourceRow, SourceRow.id == RawDocument.source_id)
            .where(Article.id.in_(article_ids))
        ).all()
        for article, raw, source_name in articles:
            # Raw text past its retention period is gone; only the story level remains.
            if not raw.text.strip():
                summary["articles_without_text"] += 1
                continue
            date = article.published_at.date().isoformat() if article.published_at else ""
            heading = " | ".join(part for part in (article.title, source_name, date) if part)
            for position, text in enumerate(
                chunk_text(raw.text, article.language, chat.chunk_chars)
            ):
                key = digest(article.id, chat.chunker_version, str(position), text)
                if key in known_chunks:
                    continue
                known_chunks.add(key)
                session.merge(
                    RagChunk(
                        id=key,
                        article_id=article.id,
                        story_id=article.story_id,
                        position=position,
                        language=article.language,
                        url=raw.canonical_url,
                        heading=heading,
                        text=text,
                        embedding=embedding.embed(f"{heading}\n{text}"[:max_chars]),
                        chunker_version=chat.chunker_version,
                        model=model,
                    )
                )
                summary["chunks"] += 1
        ensure_lock(session, "chat_index", holder)
        session.commit()
    return summary


def index_after_publish(
    engine: Engine,
    config: Configuration,
    embedding: EmbeddingClient,
    run_id: str,
) -> list[str]:
    """Retry pending index jobs across runs, outside the publish transaction."""
    with Session(engine) as session:
        runs = list(
            session.scalars(
                select(CrawlRun)
                .where(CrawlRun.fixture.is_(False), CrawlRun.status.in_(("published", "held")))
                .order_by(CrawlRun.started_at.desc())
            )
        )
    candidates = [
        run
        for run in runs
        if any(run.metrics.get("publication", {}).values())
        and (run.id == run_id or run.metrics.get("chat_index", {}).get("status") == "pending")
        and run.metrics.get("chat_index", {}).get("attempts", 0)
        < config.pipeline.chatbot.index_attempts
    ]
    ready = []
    for candidate in candidates[: config.pipeline.chatbot.index_attempts]:
        attempts = candidate.metrics.get("chat_index", {}).get("attempts", 0)
        if attempts >= config.pipeline.chatbot.index_attempts:
            continue
        attempts += 1
        status = "ready"
        per_scope = {}
        try:
            build_index(engine, config, embedding, run_id=candidate.id)
            rows = published_rows(engine, False, include_history=True, run_id=candidate.id)
            per_scope = {
                scope: {"eligible": eligible, "indexed": indexed}
                for (scope, _), (eligible, indexed) in coverage(engine, rows, embedding).items()
            }
            if any(count["eligible"] != count["indexed"] for count in per_scope.values()):
                status = "pending"
        except LockBusy:
            status = "pending"
            attempts -= 1
        except Exception:
            status = "pending"
            logger.warning("Chat index attempt failed for publication %s", candidate.id)
        with Session(engine) as session:
            run = session.get(CrawlRun, candidate.id)
            if run is not None:
                run.metrics = {
                    **run.metrics,
                    "chat_index": {
                        "status": status,
                        "attempts": attempts,
                        **({"coverage": per_scope} if per_scope else {}),
                    },
                }
                session.commit()
                if status == "ready":
                    ready.append(candidate.id)
    return ready


def indexed_hashes(
    session: Session,
    rows: list[dict[str, Any]],
    model: str,
) -> dict[str, str]:
    return dict(
        session.execute(
            select(RagStoryDoc.id, RagStoryDoc.text_hash).where(
                RagStoryDoc.id.in_({story_key(row) for row in rows}),
                RagStoryDoc.model == model,
            )
        )
        .tuples()
        .all()
    )


def coverage(
    engine: Engine,
    rows: list[dict[str, Any]],
    embedding: EmbeddingClient,
) -> dict[tuple[str, str], tuple[int, int]]:
    """Eligible and indexed story documents by exact scope snapshot."""
    with Session(engine) as session:
        known = indexed_hashes(session, rows, str(getattr(embedding, "model", "unknown")))
    counts: dict[tuple[str, str], tuple[int, int]] = {}
    for row in rows:
        key = (row["domain_id"], row["run_id"])
        total, ready = counts.get(key, (0, 0))
        counts[key] = (
            total + 1,
            ready + int(known.get(story_key(row)) == digest(story_text(row))),
        )
    return counts


def index_size(engine: Engine, chunker_version: str) -> dict[str, int]:
    with Session(engine) as session:
        chunks = select(func.count(RagChunk.id)).where(RagChunk.chunker_version == chunker_version)
        return {
            "story_docs": int(session.scalar(select(func.count(RagStoryDoc.id))) or 0),
            "chunks": int(session.scalar(chunks) or 0),
        }
