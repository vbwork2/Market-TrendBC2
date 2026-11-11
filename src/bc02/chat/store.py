"""Chat history (sessions, messages), conversation context and per-user memory.

Everything expires after chatbot.history_days (30 days, approved 11/11/2026). Users can also
delete a memory at any time. Stored user text is masked before it reaches this module.
"""

from datetime import datetime, timedelta
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import Engine, delete, func, select
from sqlalchemy.orm import Session

from bc02.db.models import ChatMemory, ChatMessage, ChatSession, utcnow

TITLE_CHARS = 60


def new_session(engine: Engine, user: str, title: str) -> str:
    with Session(engine) as session:
        item = ChatSession(id=str(uuid4()), user_name=user, title=title[:TITLE_CHARS])
        session.add(item)
        session.commit()
        return item.id


def sessions(engine: Engine, user: str) -> list[ChatSession]:
    with Session(engine) as session:
        query = (
            select(ChatSession)
            .where(ChatSession.user_name == user)
            .order_by(ChatSession.updated_at.desc())
        )
        return list(session.scalars(query))


def messages(engine: Engine, session_id: str) -> list[ChatMessage]:
    with Session(engine) as session:
        query = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at, ChatMessage.id)
        )
        return list(session.scalars(query))


def recent_turns(engine: Engine, session_id: str, turns: int) -> list[tuple[str, str]]:
    """Last user/assistant messages of the conversation, oldest first."""
    if turns <= 0:
        return []
    return [(item.role, item.content) for item in messages(engine, session_id)[-2 * turns :]]


def add_message(
    engine: Engine,
    session_id: str,
    role: str,
    content: str,
    payload: dict[str, Any] | None = None,
    model: str = "",
    prompt_version: str = "",
    cost: float = 0.0,
) -> None:
    with Session(engine) as session:
        now = utcnow()
        session.add(
            ChatMessage(
                id=str(uuid4()),
                session_id=session_id,
                role=role,
                content=content,
                payload=payload or {},
                model=model,
                prompt_version=prompt_version,
                cost=cost,
                created_at=now,
            )
        )
        chat = session.get(ChatSession, session_id)
        if chat is not None:
            chat.updated_at = now
        session.commit()


def memories(engine: Engine, user: str) -> list[ChatMemory]:
    with Session(engine) as session:
        query = (
            select(ChatMemory)
            .where(ChatMemory.user_name == user)
            .order_by(ChatMemory.updated_at.desc())
        )
        return list(session.scalars(query))


def remember(engine: Engine, user: str, items: list[str], limit: int) -> list[str]:
    """Save new items, refresh repeated ones and keep the newest `limit` memories."""
    if limit <= 0 or not items:
        return []
    saved = []
    with Session(engine) as session:
        existing = {
            item.text.casefold(): item
            for item in session.scalars(select(ChatMemory).where(ChatMemory.user_name == user))
        }
        now = utcnow()
        for text in items:
            found = existing.get(text.casefold())
            if found is not None:
                found.updated_at = now
                continue
            session.add(ChatMemory(id=str(uuid4()), user_name=user, text=text, updated_at=now))
            saved.append(text)
        session.flush()
        ordered = session.scalars(
            select(ChatMemory)
            .where(ChatMemory.user_name == user)
            .order_by(ChatMemory.updated_at.desc(), ChatMemory.created_at.desc())
        ).all()
        for item in ordered[limit:]:
            session.delete(item)
        session.commit()
    return saved


def forget(engine: Engine, user: str, memory_id: str) -> None:
    with Session(engine) as session:
        session.execute(
            delete(ChatMemory).where(ChatMemory.id == memory_id, ChatMemory.user_name == user)
        )
        session.commit()


def purge(engine: Engine, days: int, now: datetime | None = None) -> int:
    """Delete messages, empty sessions and memories older than the retention period."""
    cutoff = (now or utcnow()) - timedelta(days=days)
    with Session(engine) as session:
        removed = session.execute(delete(ChatMessage).where(ChatMessage.created_at < cutoff))
        kept = select(ChatMessage.session_id).distinct()
        session.execute(
            delete(ChatSession).where(ChatSession.updated_at < cutoff, ChatSession.id.not_in(kept))
        )
        session.execute(delete(ChatMemory).where(ChatMemory.updated_at < cutoff))
        session.commit()
        return int(getattr(removed, "rowcount", 0) or 0)


def usage_today(engine: Engine, timezone: str, now: datetime | None = None) -> tuple[float, int]:
    """Cost and number of answers since local midnight, for the daily chatbot cap."""
    local = (now or utcnow()).astimezone(ZoneInfo(timezone))
    start = local.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(ZoneInfo("UTC"))
    with Session(engine) as session:
        cost, answers = session.execute(
            select(
                func.coalesce(func.sum(ChatMessage.cost), 0.0), func.count(ChatMessage.id)
            ).where(ChatMessage.role == "assistant", ChatMessage.created_at >= start)
        ).one()
    return float(cost), int(answers)
