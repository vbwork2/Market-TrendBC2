"""Saved questions are private, scoped to published evidence and bounded per run."""

from dataclasses import replace
from datetime import timedelta

import pytest
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from streamlit.testing.v1 import AppTest
from test_chat import ScriptedModel
from test_process import process, seed

from bc02.assistant import watch as watch_module
from bc02.assistant.watch import (
    answer_digest,
    pending,
    recheck_after_publish,
    unwatch,
    waiting_counts,
    watch,
)
from bc02.chat import store
from bc02.chat.assistant import Reply
from bc02.chat.context import ChatContext
from bc02.chat.index import build_index
from bc02.config import load_config
from bc02.db.models import CrawlRun, StoryDomain, WatchedQuestion, utcnow
from bc02.pipeline.runner import run_fixture

USER = "fixture-owner"
QUESTION = "Giá gói ở cữ bao nhiêu?"
CONTEXT = ChatContext(domains=("o_cu",), countries=("Đài Loan",))


class MatchingEmbedding:
    model = "fixture-watch"

    def embed(self, text: str) -> list[float]:
        return [1.0] * 1024


def publish(engine, config, country, *, ready=True):
    run_id = run_fixture(engine, config)
    with Session(engine) as session:
        session.execute(
            update(StoryDomain)
            .where(
                StoryDomain.run_id == run_id,
                StoryDomain.domain_id == "o_cu",
            )
            .values(country=country, title=f"Gói ở cữ · {country}")
        )
        run = session.get(CrawlRun, run_id)
        run.metrics = {**run.metrics, "chat_index": {"status": "ready" if ready else "pending"}}
        session.commit()
    build_index(engine, config, MatchingEmbedding(), demo=True, run_id=run_id)
    return run_id


def test_two_published_runs_skip_unrelated_data_and_recheck_matching_evidence_once(engine):
    config = load_config()
    model = ScriptedModel(route={"countries": ["Hàn Quốc"]})
    calls = []

    def factory(settings):
        calls.append(settings.pipeline.chatbot.max_cost_usd_per_answer)
        return model

    key = watch(
        engine, config, USER, QUESTION, Reply("", "facts", status="index_pending", context=CONTEXT)
    )
    first = publish(engine, config, "Hàn Quốc")
    first_result = recheck_after_publish(
        engine, config, factory, MatchingEmbedding(), first, demo=True
    )
    assert first_result == {"checked": 1, "called": 0, "answered": 0}
    assert pending(engine, USER)[0].checked_run_id == first and not calls
    second = publish(engine, config, "Đài Loan")
    result = recheck_after_publish(engine, config, factory, MatchingEmbedding(), second, demo=True)
    assert result == {"checked": 1, "called": 1, "answered": 1}
    (answer,) = pending(engine, USER)
    assert answer.id == key and answer.status == "answered" and answer.answer["sources"]
    assert answer.context["checked_runs"] == [first, second]
    assert model.stages().count("chat_answer") == 1
    assert store.answer_logs(engine, f"watch-{key}")[0].cost == model.cost
    again = recheck_after_publish(engine, config, factory, MatchingEmbedding(), second, demo=True)
    assert again["called"] == 0 and len(calls) == 1


def test_daily_cap_and_incomplete_index_do_not_spend_or_consume_watch(engine):
    config = load_config()

    def unexpected(_):
        pytest.fail("No model should be constructed")

    watch(
        engine,
        config,
        USER,
        QUESTION,
        Reply("", "facts", status="insufficient_evidence", context=CONTEXT),
    )
    run = publish(engine, config, "Đài Loan", ready=False)
    assert (
        recheck_after_publish(engine, config, unexpected, MatchingEmbedding(), run, demo=True)[
            "called"
        ]
        == 0
    )
    with Session(engine) as session:
        item = session.get(CrawlRun, run)
        item.metrics = {**item.metrics, "chat_index": {"status": "ready"}}
        session.commit()
    store.log_answer(
        engine,
        store.new_session(engine, "other"),
        {},
        cost=config.pipeline.chatbot.max_cost_usd_per_day,
    )
    assert (
        recheck_after_publish(engine, config, unexpected, MatchingEmbedding(), run, demo=True)[
            "called"
        ]
        == 0
    )
    assert pending(engine, USER)[0].checked_run_id is None


def test_watch_masks_contacts_rejects_advice_caps_each_owner_and_aggregates(engine):
    config = load_config()
    config.pipeline.assistant.watch.max_per_user = 1
    reply = Reply("", "facts", status="no_published_data", context=CONTEXT)
    assert not pending(engine, USER)
    question = QUESTION + " Liên hệ a@example.com"
    key = watch(engine, config, USER, question, reply)
    assert watch(engine, config, USER, question, reply) == key
    assert pending(engine, USER)[0].question.endswith("[email]")
    for blocked in ("Tôi nên ăn gì sau sinh?", "Nên đầu tư ở đâu?"):
        with pytest.raises(ValueError):
            watch(engine, config, "other", blocked, reply)
    with pytest.raises(ValueError, match="tối đa 1"):
        watch(engine, config, USER, "Có thông tin mới về cơ sở không?", reply)
    assert waiting_counts(engine) == [
        {"scope": "o_cu", "country": "Đài Loan", "kind": "price", "count": 1},
        {"scope": "o_cu", "country": "Đài Loan", "kind": "service", "count": 1},
    ]
    unwatch(engine, "other", key)
    assert pending(engine, USER)
    unwatch(engine, USER, key)
    assert not pending(engine, USER)


def test_expired_questions_are_redacted_and_then_purged(engine):
    config = load_config()
    now = utcnow()
    at = now - timedelta(days=config.pipeline.assistant.watch.days + 1)
    watch(
        engine,
        config,
        USER,
        QUESTION,
        Reply("", "facts", status="index_pending", context=CONTEXT),
        now=at,
    )
    run = publish(engine, config, "Đài Loan")
    result = recheck_after_publish(
        engine, config, ScriptedModel, MatchingEmbedding(), run, demo=True, now=now
    )
    assert result["called"] == 0
    with Session(engine) as session:
        record = session.scalar(select(WatchedQuestion))
        assert record.status == "expired" and not record.user_name and not record.question
    store.purge_assistant(engine, config.pipeline.assistant, now)
    with Session(engine) as session:
        assert session.scalar(select(WatchedQuestion)) is None


def test_answer_digest_ignores_snapshot_and_citation_order_but_keeps_changes():
    first = Reply(
        "Giá 3.500.000 KRW [1]",
        "facts",
        sources=[
            {"story": ["o_cu", "story1", "run1"]},
            {"story": ["o_cu", "story2", "run1"]},
        ],
    )
    second = replace(
        first,
        text="Nguồn đưa 3500000 KRW [2]",
        sources=[
            {"story": ["o_cu", "story2", "run2"]},
            {"story": ["o_cu", "story1", "run2"]},
        ],
    )
    assert answer_digest(first) == answer_digest(second)
    assert answer_digest(first) != answer_digest(replace(second, text="Giá 3.800.000 KRW [2]"))


def test_watch_button_and_operations_table_keep_question_details_private(engine):
    app = AppTest.from_string(
        "import streamlit as st\n"
        "from bc02.config import load_config\n"
        "from bc02.db.session import engine_for\n"
        "from bc02.dashboard.chat import watch_button\n"
        "from bc02.dashboard.watch import render_market_operations\n"
        "engine = engine_for(st.session_state.test_url)\n"
        "watch_button(engine, load_config(), 'fixture-owner', st.session_state.question, "
        "st.session_state.reply, 0)\n"
        "render_market_operations(engine, load_config())\n"
    )
    app.session_state["test_url"] = str(engine.url)
    app.session_state["question"] = QUESTION
    app.session_state["reply"] = Reply("", "facts", status="index_pending", context=CONTEXT)
    app.run()
    assert not app.exception
    assert app.button(key="watch-question-0").label == "Báo tôi khi có thông tin"
    app.button(key="watch-question-0").click().run()
    assert not app.exception and pending(engine, USER)[0].question == QUESTION
    table = app.dataframe[0].value
    assert list(table.columns) == ["Scope", "Quốc gia", "Loại số liệu", "Số câu"]
    assert QUESTION not in table.to_string() and USER not in table.to_string()


def test_after_publish_checks_ready_index_and_keeps_publication_if_check_fails(
    engine,
    monkeypatch,
):
    calls = []

    def recheck(db, config, model, embedding, run_id):
        with Session(db) as session:
            run = session.get(CrawlRun, run_id)
            assert run.metrics["chat_index"]["status"] == "ready"
            assert any(run.metrics["publication"].values())
        calls.append(run_id)
        raise RuntimeError("fixture watch failure")

    monkeypatch.setattr(watch_module, "recheck_after_publish", recheck)
    seed(engine)
    run_id = process(engine)
    assert calls == [run_id]
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert any(run.metrics["publication"].values())
        assert "entity_suggestions" in run.metrics
