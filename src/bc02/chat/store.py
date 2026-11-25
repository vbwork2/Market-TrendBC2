"""Answer logs and per-user memory of the chatbot.

Conversation text is not stored (13/11/2026): the open conversation lives in the page session
and only its recent turns are sent as context. Each answer leaves one log row (intent, context
item IDs, problems, model, prompt version, cost) under a conversation ID, with no question or
answer text. Logs and memory expire after chatbot.history_days (30 days, approved 11/11/2026);
users can also delete a memory at any time.
"""

from datetime import datetime, timedelta
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import Engine, delete, func, select, update
from sqlalchemy.orm import Session

from bc02.config import AssistantSettings
from bc02.db.models import (
    ChatMemory,
    ChatMessage,
    ChatSession,
    SummaryRead,
    UserEvent,
    UserProfile,
    UserVisit,
    WatchedQuestion,
    utcnow,
)


def new_session(engine: Engine, user: str) -> str:
    """A conversation ID for answer logs; the title stays empty so no question is stored."""
    with Session(engine) as session:
        item = ChatSession(id=str(uuid4()), user_name=user, title="")
        session.add(item)
        session.commit()
        return item.id


def answer_logs(engine: Engine, session_id: str) -> list[ChatMessage]:
    with Session(engine) as session:
        query = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at, ChatMessage.id)
        )
        return list(session.scalars(query))


def log_answer(
    engine: Engine,
    session_id: str,
    payload: dict[str, Any],
    model: str = "",
    prompt_version: str = "",
    cost: float = 0.0,
) -> None:
    """One assistant row per answer; content stays empty, payload holds the context log."""
    with Session(engine) as session:
        now = utcnow()
        session.add(
            ChatMessage(
                id=str(uuid4()),
                session_id=session_id,
                role="assistant",
                content="",
                payload=payload,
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


def purge_personal_data(engine: Engine, user: str) -> None:
    """Delete the assistant records for one self-declared name in a single transaction."""
    user = user.strip()
    if not user:
        return
    with engine.begin() as connection:
        # Keep answer costs in the daily budget after removing the profile identity.
        connection.execute(
            update(ChatSession).where(ChatSession.user_name == user).values(user_name="")
        )
        connection.execute(delete(ChatMemory).where(ChatMemory.user_name == user))
        for model in (UserProfile, UserEvent, UserVisit, WatchedQuestion, SummaryRead):
            connection.execute(delete(model).where(model.user_name == user))


def purge_assistant(
    engine: Engine, settings: AssistantSettings, now: datetime | None = None
) -> None:
    """Enforce retention for assistant events and questions, including after a feature rollback."""
    at = now or utcnow()
    with engine.begin() as connection:
        connection.execute(
            delete(UserEvent).where(UserEvent.created_at < at - timedelta(days=settings.event_days))
        )
        connection.execute(delete(WatchedQuestion).where(WatchedQuestion.expires_at <= at))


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
