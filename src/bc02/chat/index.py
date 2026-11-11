"""Build the retrieval index from published snapshots only; safe to rerun.

Two levels (docs/chatbot_rag_research.md, section 4): the Vietnamese verified text of each
published story, and paragraph chunks of the source articles of those stories. Stories that
never passed the publish gate are not indexed, so the chatbot cannot reveal them.
"""

import re
from collections.abc import Mapping
from hashlib import sha256
from typing import Any

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from bc02.adapters.clients import EmbeddingClient
from bc02.config import Configuration
from bc02.dashboard.repository import published_rows
from bc02.db.models import Article, RagChunk, RagStoryDoc, RawDocument, SourceRow

SENTENCE_END = re.compile(r"(?<=[.!?。！？])\s+|(?<=[。！？])")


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
    engine: Engine, config: Configuration, embedding: EmbeddingClient, demo: bool = False
) -> dict[str, int]:
    """Embed new or changed story texts and chunks of their articles; skip what exists."""
    chat = config.pipeline.chatbot
    max_chars = int(config.pipeline.embedding["max_chars"])
    model = str(getattr(embedding, "model", "unknown"))
    rows = published_rows(engine, demo, include_history=True)
    summary = {"stories": 0, "story_docs": 0, "chunks": 0, "articles_without_text": 0}
    with Session(engine) as session:
        known_docs: dict[str, str] = {
            key: text_hash
            for key, text_hash in session.execute(select(RagStoryDoc.id, RagStoryDoc.text_hash))
        }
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
        known_chunks = set(session.scalars(select(RagChunk.id)))
        articles = session.execute(
            select(Article, RawDocument, SourceRow.name)
            .join(RawDocument, RawDocument.id == Article.id)
            .join(SourceRow, SourceRow.id == RawDocument.source_id)
            .where(Article.story_id.in_(story_ids))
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
                session.add(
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
        session.commit()
    return summary


def index_size(engine: Engine, chunker_version: str) -> dict[str, int]:
    with Session(engine) as session:
        chunks = select(func.count(RagChunk.id)).where(RagChunk.chunker_version == chunker_version)
        return {
            "story_docs": int(session.scalar(select(func.count(RagStoryDoc.id))) or 0),
            "chunks": int(session.scalar(chunks) or 0),
        }
