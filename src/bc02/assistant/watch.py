"""Recheck saved questions against newly indexed published evidence."""

import json
import re
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import asdict
from datetime import UTC, date, datetime, timedelta
from itertools import product
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import Engine, delete, select, update
from sqlalchemy.orm import Session

from bc02.adapters.clients import EmbeddingClient
from bc02.chat import store
from bc02.chat.assistant import ChatModel, Reply, ask, fixed_context_rows
from bc02.chat.context import ChatContext
from bc02.chat.facts import fact_kinds
from bc02.chat.guard import REFUSALS, mask_pii, refusal_kind
from bc02.chat.index import digest, story_key, story_text
from bc02.chat.retrieval import cosine
from bc02.config import Configuration
from bc02.dashboard.repository import published_rows
from bc02.db.locks import job_lock
from bc02.db.models import ChatSession, CrawlRun, RagStoryDoc, WatchedQuestion, utcnow
from bc02.pipeline.insights import numeric
from bc02.pipeline.topic_profiles import Row
from bc02.pipeline.trends import snapshot_key, week_start

WATCHABLE = {"ok", "insufficient_evidence", "index_pending", "no_published_data"}


def saved_context(context: ChatContext) -> dict[str, Any]:
    return dict(json.loads(json.dumps(asdict(context), default=lambda value: value.isoformat())))


def restore_context(data: dict[str, Any]) -> ChatContext:
    return ChatContext(
        topic_id=data.get("topic_id", ""),
        domains=tuple(data.get("domains", ())),
        countries=tuple(data.get("countries", ())),
        start=date.fromisoformat(data["start"]) if data.get("start") else None,
        end=date.fromisoformat(data["end"]) if data.get("end") else None,
        snapshots=tuple(tuple(pair) for pair in data.get("snapshots", ())),
        entity=tuple(data["entity"]) if data.get("entity") else None,
        weeks=tuple(data.get("weeks", ())),
        as_of=datetime.fromisoformat(data["as_of"]) if data.get("as_of") else None,
    )


def watch_scope(context: ChatContext, config: Configuration) -> str:
    """Say in plain words what a saved question rechecks and when it stops."""
    names = {pack.domain_id: pack.name for pack in config.domains}
    scopes = ", ".join(names.get(domain, domain) for domain in context.domains) or "mọi phạm vi"
    countries = ", ".join(context.countries) or "mọi quốc gia"
    settings = config.pipeline.assistant.watch
    return (
        f"Phạm vi: {scopes}, {countries}. Kiểm tra lại sau mỗi kỳ xuất bản, trả kết quả một "
        f"lần, hết hạn sau {settings.days} ngày."
    )


def answer_digest(reply: Reply) -> str:
    """Compare cited story identities and reported numbers independently of prose and order."""
    sources = {
        tuple(map(str, source["story"][:2])) if source.get("story") else (str(source["url"]),)
        for source in reply.sources
        if source.get("story") or source.get("url")
    }
    tokens = re.findall(r"\d+(?:[.,]\d+)*", re.sub(r"\[\d+\]", "", reply.text))
    values = {str(value) if (value := numeric(token)) is not None else token for token in tokens}
    return digest(json.dumps(sorted(sources)), json.dumps(sorted(values)))


def watch(
    engine: Engine,
    config: Configuration,
    user: str,
    question: str,
    reply: Reply,
    *,
    now: datetime | None = None,
) -> str:
    user = user.strip()
    question = mask_pii(" ".join(question.split()))
    chat = config.pipeline.chatbot
    if not user or not question or len(question) > chat.max_question_chars:
        raise ValueError("Nhập tên và câu hỏi hợp lệ.")
    if rule := refusal_kind(question, chat):
        raise ValueError(REFUSALS[rule])
    if reply.status not in WATCHABLE:
        raise ValueError("Trạng thái câu trả lời này chưa hỗ trợ theo dõi.")
    at = now or utcnow()
    settings = config.pipeline.assistant.watch
    with (
        job_lock(engine, f"watch-user-{digest(user)}", timedelta(minutes=2)),
        Session(engine) as session,
    ):
        active = list(
            session.scalars(
                select(WatchedQuestion).where(
                    WatchedQuestion.user_name == user,
                    WatchedQuestion.expires_at > at,
                )
            )
        )
        for item in active:
            if (
                item.question.casefold() == question.casefold()
                and restore_context(item.context) == reply.context
            ):
                return item.id
        if len(active) >= settings.max_per_user:
            raise ValueError(f"Mỗi người được theo dõi tối đa {settings.max_per_user} câu.")
        key = str(uuid4())
        session.add(
            WatchedQuestion(
                id=key,
                user_name=user,
                question=question,
                context={
                    **saved_context(reply.context),
                    "fact_kinds": sorted(fact_kinds(question, config)),
                },
                status="waiting",
                answer_digest=answer_digest(reply) if reply.status == "ok" else "",
                created_at=at,
                expires_at=at + timedelta(days=settings.days),
            )
        )
        session.commit()
        return key


def unwatch(engine: Engine, user: str, watch_id: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            delete(WatchedQuestion).where(
                WatchedQuestion.id == watch_id,
                WatchedQuestion.user_name == user.strip(),
            )
        )


def pending(engine: Engine, user: str, now: datetime | None = None) -> list[WatchedQuestion]:
    """Active watches for one reader, with newly answered questions first."""
    if not user.strip():
        return []
    with Session(engine) as session:
        return list(
            session.scalars(
                select(WatchedQuestion)
                .where(
                    WatchedQuestion.user_name == user.strip(),
                    WatchedQuestion.expires_at > (now or utcnow()),
                    WatchedQuestion.status.in_(("answered", "waiting")),
                )
                .order_by(
                    WatchedQuestion.answered_at.desc().nulls_last(), WatchedQuestion.created_at
                )
            )
        )


def waiting_counts(engine: Engine, now: datetime | None = None) -> list[Row]:
    """Return only aggregate scope, country and fact-kind combinations."""
    counts: Counter[tuple[str, str, str]] = Counter()
    with Session(engine) as session:
        contexts: Iterable[Row] = session.scalars(
            select(WatchedQuestion.context).where(
                WatchedQuestion.status == "waiting",
                WatchedQuestion.expires_at > (now or utcnow()),
            )
        )
        for value in contexts:
            counts.update(
                product(
                    value.get("domains") or [""],
                    value.get("countries") or [""],
                    value.get("fact_kinds") or [""],
                )
            )
    return [
        {"scope": scope, "country": country, "kind": kind, "count": count}
        for (scope, country, kind), count in sorted(counts.items())
    ]


def prefilter(
    engine: Engine,
    config: Configuration,
    embedding: EmbeddingClient,
    question: str,
    context: ChatContext,
    rows: list[Row],
) -> bool:
    candidates = {story_key(row): row for row in fixed_context_rows(rows, context, config)}
    if not candidates:
        return False
    model = str(getattr(embedding, "model", "unknown"))
    with Session(engine) as session:
        vectors = [
            doc.embedding
            for doc in session.scalars(
                select(RagStoryDoc).where(
                    RagStoryDoc.id.in_(candidates),
                    RagStoryDoc.model == model,
                )
            )
            if doc.text_hash == digest(story_text(candidates[doc.id]))
        ]
    return bool(vectors) and max(cosine(vectors, embedding.embed(question))) >= (
        config.pipeline.assistant.watch.min_retrieval_score
    )


def new_rows(history: list[Row], run_id: str) -> list[Row]:
    current = [row for row in history if row["run_id"] == run_id]
    if not current:
        return []
    cutoff = snapshot_key(current[0])
    before: dict[tuple[str, str], Row] = {}
    for row in sorted(history, key=snapshot_key):
        if snapshot_key(row) < cutoff:
            before[row["domain_id"], row["story_id"]] = row
    fields = ("title", "summary", "country", "topics", "flags", "links", "facts", "article_ids")
    return [
        row
        for row in current
        if any(
            before.get((row["domain_id"], row["story_id"]), {}).get(field) != row.get(field)
            for field in fields
        )
    ]


def checked_runs(item: WatchedQuestion) -> list[str]:
    return list(
        item.context.get("checked_runs", [item.checked_run_id] if item.checked_run_id else [])
    )


def mark_checked(
    engine: Engine,
    run_id: str,
    watch_id: str,
    at: datetime,
    week: str,
    *,
    model_call: bool,
) -> bool:
    with Session(engine) as session:
        item = session.get(WatchedQuestion, watch_id, with_for_update=True)
        if item is None or item.status != "waiting" or run_id in checked_runs(item):
            return False
        expires = item.expires_at
        if (expires if expires.tzinfo else expires.replace(tzinfo=UTC)) <= at:
            return False
        weeks = list(dict.fromkeys([*item.context.get("checked_weeks", []), week]))
        item.context = {
            **item.context,
            "checked_runs": [*checked_runs(item), run_id],
            "checked_weeks": weeks,
        }
        item.checked_run_id = run_id
        if model_call:
            run = session.get(CrawlRun, run_id, with_for_update=True)
            if run is None:
                return False
            count = int(run.metrics.get("watch_model_calls", 0))
            run.metrics = {**run.metrics, "watch_model_calls": count + 1}
            if session.get(ChatSession, f"watch-{watch_id}") is None:
                session.add(ChatSession(id=f"watch-{watch_id}", user_name="system", title=""))
        session.commit()
        return True


def recheck_after_publish(
    engine: Engine,
    config: Configuration,
    model: Callable[[Configuration], ChatModel],
    embedding: EmbeddingClient,
    run_id: str,
    *,
    now: datetime | None = None,
    demo: bool = False,
) -> dict[str, int]:
    stats = {"checked": 0, "called": 0, "answered": 0}
    at = now or utcnow()
    settings = config.pipeline.assistant.watch
    chat = config.pipeline.chatbot
    with job_lock(engine, "watch-recheck", timedelta(minutes=config.pipeline.llm.lock_ttl_minutes)):
        with Session(engine) as session:
            run = session.get(CrawlRun, run_id)
            if (
                run is None
                or run.fixture != demo
                or run.status not in {"published", "held"}
                or not any(run.metrics.get("publication", {}).values())
                or run.metrics.get("chat_index", {}).get("status") != "ready"
            ):
                return stats
            calls = int(run.metrics.get("watch_model_calls", 0))
            started = run.started_at
            if started.tzinfo is None:
                started = started.replace(tzinfo=UTC)
            week = week_start(started.astimezone(ZoneInfo(config.pipeline.timezone)).date())
            session.execute(
                update(WatchedQuestion)
                .where(
                    WatchedQuestion.expires_at <= at,
                    WatchedQuestion.status != "expired",
                )
                .values(
                    status="expired",
                    user_name="",
                    question="",
                    context={},
                    answer=None,
                    answer_digest="",
                )
            )
            waiting = [
                item
                for item in session.scalars(
                    select(WatchedQuestion)
                    .where(
                        WatchedQuestion.status == "waiting",
                        WatchedQuestion.expires_at > at,
                        WatchedQuestion.created_at <= at,
                    )
                    .order_by(WatchedQuestion.created_at, WatchedQuestion.id)
                )
                if run_id not in checked_runs(item)
            ][: settings.max_reruns_per_run]
            session.expunge_all()
            session.commit()
        if not waiting:
            return stats
        candidates = new_rows(
            published_rows(engine, demo, include_history=True, evidence=True), run_id
        )
        for question in waiting:
            context = restore_context(question.context)
            matches = prefilter(engine, config, embedding, question.question, context, candidates)
            if not matches:
                if mark_checked(engine, run_id, question.id, at, week, model_call=False):
                    stats["checked"] += 1
                continue
            cost, answers = store.usage_today(engine, config.pipeline.timezone, now)
            remaining = chat.max_cost_usd_per_day - cost
            if (
                calls >= settings.max_reruns_per_run
                or answers >= chat.max_answers_per_day
                or remaining <= 0
            ):
                break
            capped = chat.model_copy(
                update={
                    "max_cost_usd_per_answer": min(remaining, chat.max_cost_usd_per_answer),
                }
            )
            client = model(
                config.model_copy(
                    update={
                        "pipeline": config.pipeline.model_copy(update={"chatbot": capped}),
                    }
                )
            )
            # Reserve the run before calling the provider so a retry cannot spend twice.
            if not mark_checked(engine, run_id, question.id, at, week, model_call=True):
                continue
            calls += 1
            stats["checked"] += 1
            stats["called"] += 1
            reply = ask(
                engine,
                config,
                client,
                embedding,
                question.user_name,
                f"watch-{question.id}",
                question.question,
                now=now,
                demo=demo,
                context=context,
                fixed_context=True,
            )
            if (
                reply.status != "ok"
                or not reply.sources
                or answer_digest(reply) == question.answer_digest
            ):
                continue
            sources = [
                {
                    key: mask_pii(value) if key in {"title", "text"} else value
                    for key, value in source.items()
                    if key != "excerpt"
                }
                for source in reply.sources
            ]
            with Session(engine) as session:
                item = session.get(WatchedQuestion, question.id, with_for_update=True)
                if item is None or item.status != "waiting":
                    continue
                item.status = "answered"
                item.answer = {"text": mask_pii(reply.text), "sources": sources}
                item.answer_digest = answer_digest(reply)
                item.answered_at = now or utcnow()
                session.commit()
                stats["answered"] += 1
    return stats
