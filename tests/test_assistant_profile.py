"""A1 behavior, identity and migration checks with fixture data and fake clients."""

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from dashboard_helpers import active_view, choose_page
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from streamlit.testing.v1 import AppTest
from test_chat import QUESTION, ScriptedModel
from test_insights import PRICE, story

from bc02 import config as configuration
from bc02.adapters.clients import FakeEmbeddingClient
from bc02.assistant.profile import Profile, Suggestion, delete_all, load, log_event, matches, save
from bc02.assistant.profile import suggestions as recent_suggestions
from bc02.chat import store
from bc02.chat.assistant import ask
from bc02.chat.context import ChatContext
from bc02.config import AssistantSettings
from bc02.db.models import (
    SummaryRead,
    TopicSummary,
    UserEvent,
    UserProfile,
    UserVisit,
    WatchedQuestion,
)
from bc02.db.session import fixture_database_url
from bc02.pipeline.runner import run_fixture

NOW = datetime(2026, 11, 18, 0, tzinfo=UTC)
USER = "fixture-reader"
PERIOD = "2026-11-16T00:00:00+00:00"
PERSONAL_MODELS = (UserProfile, UserEvent, UserVisit, WatchedQuestion, SummaryRead)


@pytest.mark.parametrize("backend", ["sqlite", "postgresql"])
def test_assistant_migration_round_trip(tmp_path, monkeypatch, backend):
    if backend == "sqlite":
        url = f"sqlite:///{tmp_path / 'migration-test.db'}"
    else:
        url = os.getenv("BC02_MIGRATION_TEST_DATABASE_URL")
        if not url:
            pytest.skip("Set BC02_MIGRATION_TEST_DATABASE_URL to a fresh local PostgreSQL test DB")
        parsed = make_url(url)
        assert parsed.get_backend_name() == "postgresql" and parsed.host in {"127.0.0.1", "::1"}
        fixture_database_url(url)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    engine = create_engine(url)
    try:
        assert not inspect(engine).get_table_names(), "Use a fresh test database"
        command.upgrade(config, "0009")
        before = set(inspect(engine).get_table_names())
        existing = store.new_session(engine, USER)
        command.upgrade(config, "0010")
        expected = {item.__tablename__ for item in (*PERSONAL_MODELS, TopicSummary)}
        assert set(inspect(engine).get_table_names()) == before | expected
        save(engine, USER, Profile(countries=["Hàn Quốc"]))
        save(engine, USER, Profile(countries=["Đài Loan"]))
        assert load(engine, USER) == Profile(countries=["Đài Loan"])
        command.downgrade(config, "0009")
        assert set(inspect(engine).get_table_names()) == before
        store.log_answer(engine, existing, {})
        assert len(store.answer_logs(engine, existing)) == 1
        command.upgrade(config, "head")
        assert load(engine, USER) is None
        assert "market_summaries" in inspect(engine).get_table_names()
        command.downgrade(config, "0010")
        assert set(inspect(engine).get_table_names()) == before | expected
        assert len(store.answer_logs(engine, existing)) == 1
        command.upgrade(config, "head")
    finally:
        engine.dispose()


def test_suggestions_use_recent_actions_until_accepted(engine):
    profile = Profile(domains=["o_cu"], countries=["Hàn Quốc"], fact_kinds=["price"])
    save(engine, USER, profile)
    row = story("taiwan", "r1", PERIOD, country="Đài Loan", facts=[PRICE, PRICE])
    log_event(engine, USER, "open_story", "old", row, NOW - timedelta(days=31))
    log_event(engine, "other", "open_story", "other", row, NOW)
    log_event(engine, "", "open_story", "anonymous", row, NOW)
    for index in range(4):
        log_event(engine, USER, "open_story", f"news-{index}", row, NOW)
    settings = AssistantSettings()
    assert recent_suggestions(engine, USER, profile, settings, NOW) == []
    log_event(engine, USER, "open_story", "news-5", row, NOW)
    assert recent_suggestions(engine, USER, profile, settings, NOW) == [
        Suggestion("countries", "Đài Loan", 5)
    ]
    assert load(engine, USER) == profile


def test_retention_and_delete_only_the_named_assistant_data(engine):
    row = story("sample", "r1", PERIOD)
    for user in (USER, "other"):
        save(engine, user, Profile())
        log_event(engine, user, "open_story", "old", row, NOW - timedelta(days=31))
        log_event(engine, user, "open_story", "recent", row, NOW)
    with Session(engine) as session:
        session.add(
            TopicSummary(
                id="summary",
                topic_id="test",
                domain_id="o_cu",
                run_id="r1",
                week=PERIOD[:10],
                model="fake",
                status="ok",
                prompt_version="test",
            )
        )
        session.flush()
        for user in (USER, "other"):
            session.add(UserVisit(user_name=user, current_at=NOW))
            session.add(SummaryRead(user_name=user, topic_id="test", summary_id="summary"))
            session.add(
                WatchedQuestion(
                    id=user, user_name=user, question="[đã che]", expires_at=NOW + timedelta(days=1)
                )
            )
        session.add(
            WatchedQuestion(id="expired", user_name=USER, question="[đã che]", expires_at=NOW)
        )
        session.commit()
    store.purge_assistant(engine, AssistantSettings(), NOW)
    with Session(engine) as session:
        assert list(session.scalars(select(UserEvent.target))) == ["recent", "recent"]
        assert set(session.scalars(select(WatchedQuestion.id))) == {USER, "other"}
    delete_all(engine, USER)
    with Session(engine) as session:
        for model in PERSONAL_MODELS:
            assert list(session.scalars(select(model.user_name))) == ["other"]
        assert session.get(TopicSummary, "summary") is not None


def test_profile_is_memory_only_when_enabled(engine):
    config = configuration.load_config()
    run_fixture(engine, config)
    profile = Profile(countries=["Hàn Quốc"], fact_kinds=["price"])
    save(engine, USER, profile)
    for enabled in (False, True):
        config.pipeline.dashboard.personal_assistant = enabled
        model = ScriptedModel(route={"intent": "report"})
        ask(
            engine,
            config,
            model,
            FakeEmbeddingClient(),
            USER,
            store.new_session(engine, USER),
            QUESTION,
            demo=True,
            context=ChatContext(domains=("o_cu",)),
        )
        prompt = dict(model.calls)["chat_route"]
        memory_block = prompt.split("<memory>", 1)[1].split("</memory>", 1)[0]
        assert ("Người dùng quan tâm: Hàn Quốc, Giá và chi phí" in memory_block) is enabled
        assert USER not in prompt
    assert store.memories(engine, USER) == []


def test_updates_and_market_use_profile_defaults(engine, monkeypatch, tmp_path):
    import bc02.dashboard.app as dashboard

    config = configuration.load_config()
    config.pipeline.dashboard.personal_assistant = True
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    monkeypatch.setenv("BC02_FIXTURE_DEMO", "1")
    monkeypatch.setenv("TEST_DATABASE_URL", str(engine.url))
    rows = [
        story("kr-low", "r1", PERIOD, facts=[PRICE], score=0.6),
        story("tw-price", "r1", PERIOD, country="Đài Loan", facts=[PRICE], score=0.95),
        story("kr-other", "r1", PERIOD, score=0.95),
        story("kr-high", "r1", PERIOD, facts=[PRICE], score=0.8),
    ]
    monkeypatch.setattr(dashboard, "reader_data", lambda *args: (rows, []))
    profile = Profile(countries=["Hàn Quốc"], fact_kinds=["price"])
    save(engine, USER, profile)
    assert [row["story_id"] for row in rows if matches(row, profile)] == ["kr-low", "kr-high"]
    app = AppTest.from_function(dashboard_entrypoint, default_timeout=30)
    app.query_params["page"] = "Cập nhật của tôi"
    app.run()
    assert not app.exception and "Phù hợp với bạn" not in [item.value for item in app.subheader]
    assert app.radio(key="update_mode").value == "Chủ đề đang theo dõi"
    app.text_input(key="chat_user").set_value(USER).run()
    assert not app.exception
    assert app.multiselect(key="update_country").value == ["Hàn Quốc"]
    assert app.multiselect(key="update_kind").value == ["price"]
    assert "Phù hợp với bạn" in [item.value for item in app.subheader]
    cards = [item.value for item in app.text if item.value.startswith("Tin ")]
    assert cards[:2] == ["Tin kr-high", "Tin kr-low"]
    assert set(cards[2:]) == {"Tin kr-other", "Tin tw-price"}
    choose_page(app, "Số liệu thị trường")
    assert not app.exception and active_view(app) == "Số liệu thị trường"
    assert app.multiselect(key="market_country").value == ["Hàn Quốc"]
    assert app.multiselect(key="market_kind").value == ["Giá và chi phí"]
    app.multiselect(key="market_country").set_value(["Đài Loan"]).run()
    choose_page(app, "Hồ sơ của tôi")
    assert not app.exception and app.text_input(key="chat_user").value == USER
    choose_page(app, "Số liệu thị trường")
    assert app.multiselect(key="market_country").value == ["Đài Loan"]


def dashboard_entrypoint():
    from bc02.dashboard.app import main

    main()


def test_profile_setup_acceptance_and_delete_in_dashboard(engine, monkeypatch, tmp_path):
    config = configuration.load_config()
    config.pipeline.dashboard.personal_assistant = True
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    monkeypatch.setenv("BC02_FIXTURE_DEMO", "1")
    monkeypatch.setenv("TEST_DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    app.query_params["page"] = "Cập nhật của tôi"
    app.run().text_input(key="chat_user").set_value(USER).run()
    next(button for button in app.button if button.label == "Thiết lập hồ sơ").click().run()
    assert not app.exception and active_view(app) == "Hồ sơ của tôi"
    next(item for item in app.multiselect if item.label == "Quốc gia").set_value(["Hàn Quốc"])
    next(button for button in app.button if button.label == "Lưu hồ sơ").click().run()
    assert load(engine, USER) == Profile(countries=["Hàn Quốc"])
    for _ in range(5):
        log_event(engine, USER, "open_story", "fixture", {"country": "Đài Loan"})
    app.run()
    assert load(engine, USER).countries == ["Hàn Quốc"]
    next(
        button for button in app.button if button.label == "Thêm Đài Loan vào hồ sơ?"
    ).click().run()
    assert load(engine, USER).countries == ["Hàn Quốc", "Đài Loan"]
    assert app.button(key="profile-delete").disabled
    app.checkbox(key="profile-delete-confirm").check().run()
    app.button(key="profile-delete").click().run()
    assert not app.exception and load(engine, USER) is None
