"""A1 behavior, identity and migration checks with fixture data and fake clients."""

import os
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from alembic.config import Config
from dashboard_helpers import active_view, choose_page, native_app, native_layout
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from streamlit.testing.v1 import AppTest
from test_chat import QUESTION, ScriptedModel
from test_insights import PRICE, story

from bc02 import config as configuration
from bc02.adapters.clients import FakeEmbeddingClient
from bc02.assistant.profile import (
    Profile,
    Suggestion,
    WatchedEntity,
    delete_all,
    load,
    log_event,
    matches,
    save,
    watched_names,
)
from bc02.assistant.profile import suggestions as recent_suggestions
from bc02.chat import store
from bc02.chat.assistant import ask
from bc02.chat.context import ChatContext
from bc02.config import AssistantSettings
from bc02.db.models import (
    ChatSession,
    SummaryRead,
    TopicSummary,
    UserEvent,
    UserProfile,
    UserVisit,
    WatchedQuestion,
)
from bc02.db.session import fixture_database_url
from bc02.pipeline.entities import Entity, EntityCatalog
from bc02.pipeline.runner import run_fixture

NOW = datetime(2026, 11, 18, 0, tzinfo=UTC)
USER = "fixture-reader"
ACCOUNT = "admin"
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
        command.downgrade(config, "0009")
        assert set(inspect(engine).get_table_names()) == before
        store.log_answer(engine, existing, {})
        assert len(store.answer_logs(engine, existing)) == 1
        command.upgrade(config, "0011_market_summaries")
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO user_profiles "
                    "(user_name, roles, domains, countries, fact_kinds, updated_at) "
                    "VALUES ('legacy-profile', '[]', '[]', '[]', '[\"price\"]', CURRENT_TIMESTAMP)"
                )
            )
        command.upgrade(config, "head")
        assert load(engine, USER) == Profile()
        assert load(engine, "legacy-profile") == Profile(fact_kinds=["price"])
        save(engine, USER, Profile(countries=["Đài Loan"]))
        assert load(engine, USER) == Profile(countries=["Đài Loan"])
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


def test_watched_entities_match_names_and_curated_aliases_in_the_selected_country():
    catalog = EntityCatalog(
        version="test",
        entities=[
            Entity(
                id="public_center",
                name="Public Centre",
                kind="facility",
                country="Hàn Quốc",
                aliases=["Local Centre"],
            ),
        ],
    )
    profile = Profile(watched_entities=[WatchedEntity(name="Public Centre", country="Hàn Quốc")])
    fact = {"entity": "Local Centre"}
    assert watched_names({"country": "Hàn Quốc", "facts": [fact]}, profile, catalog) == [
        "Public Centre"
    ]
    assert watched_names({"country": "Đài Loan", "facts": [fact]}, profile, catalog) == []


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
    chat = store.new_session(engine, USER)
    store.log_answer(engine, chat, {}, cost=0.1)
    store.remember(engine, USER, ["Ưu tiên Việt Nam"], 10)
    delete_all(engine, USER)
    assert not store.memories(engine, USER)
    assert store.usage_today(engine, "Asia/Ho_Chi_Minh") == (0.1, 1)
    with Session(engine) as session:
        for model in PERSONAL_MODELS:
            assert list(session.scalars(select(model.user_name))) == ["other"]
        assert session.get(TopicSummary, "summary") is not None
        assert session.get(ChatSession, chat).user_name == ""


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
    save(engine, ACCOUNT, profile)
    assert [row["story_id"] for row in rows if matches(row, profile)] == ["kr-low", "kr-high"]
    app = native_layout(AppTest.from_function(dashboard_entrypoint, default_timeout=30))
    app.query_params["page"] = "Cập nhật của tôi"
    app.run()
    assert not app.exception
    assert app.segmented_control(key="update_mode").value == "Tất cả chủ đề"
    assert not app.exception
    assert app.multiselect(key="update_country").value == ["Hàn Quốc"]
    assert app.multiselect(key="update_kind").value == ["price"]
    assert "Phù hợp với bạn" in [item.value for item in app.subheader]
    import re

    cards = re.findall(
        r'<h3 class="upd-story-title">(Tin [^<]+)</h3>',
        "\n".join(item.value for item in app.get("html")),
    )
    assert cards[:2] == ["Tin kr-high", "Tin kr-low"]
    assert set(cards[2:]) == {"Tin kr-other", "Tin tw-price"}
    choose_page(app, "Số liệu thị trường")
    assert not app.exception and active_view(app) == "Số liệu thị trường"
    assert app.multiselect(key="market_country").value == ["Hàn Quốc"]
    assert app.multiselect(key="market_kind").value == ["Giá và chi phí"]
    app.multiselect(key="market_country").set_value(["Đài Loan"]).run()
    choose_page(app, "Hồ sơ")
    assert not app.exception
    assert not [item for item in app.selectbox if item.key == "profile-picker"]
    assert not [item for item in app.button if item.label == "Tạo hồ sơ"]
    choose_page(app, "Số liệu thị trường")
    assert app.multiselect(key="market_country").value == ["Đài Loan"]


def dashboard_entrypoint():
    from bc02.dashboard.app import main

    main()


def test_profile_edit_suggestions_and_delete_in_dashboard(engine, monkeypatch, tmp_path):
    config = configuration.load_config()
    config.pipeline.dashboard.personal_assistant = True
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    monkeypatch.setenv("BC02_FIXTURE_DEMO", "1")
    monkeypatch.setenv("TEST_DATABASE_URL", str(engine.url))
    app = native_app()
    app.query_params["page"] = "Hồ sơ"
    app.run()
    assert not app.exception and active_view(app) == "Hồ sơ"
    app.segmented_control(key="mine-section-Hồ sơ").set_value("Hồ sơ").run()
    next(button for button in app.button if button.label == "Chỉnh sửa").click().run()
    next(item for item in app.multiselect if item.label == "Quốc gia").set_value(["Hàn Quốc"])
    next(button for button in app.button if button.label == "Lưu thay đổi").click().run()
    assert load(engine, ACCOUNT) == Profile(countries=["Hàn Quốc"])
    for _ in range(5):
        log_event(engine, ACCOUNT, "open_story", "fixture", {"country": "Đài Loan"})
    app.run()
    assert load(engine, ACCOUNT).countries == ["Hàn Quốc"]
    next(
        button for button in app.button if button.label == "Thêm Đài Loan vào hồ sơ?"
    ).click().run()
    assert load(engine, ACCOUNT).countries == ["Hàn Quốc", "Đài Loan"]
    app.segmented_control(key="mine-section-Hồ sơ").set_value("Thông tin cá nhân").run()
    assert app.button(key="profile-delete").disabled
    app.checkbox(key="profile-delete-confirm").check().run()
    app.button(key="profile-delete").click().run()
    assert not app.exception and load(engine, ACCOUNT) == Profile()


def test_personal_information_is_scoped_and_switch_controls_are_removed(
    engine, monkeypatch, tmp_path
):
    config = configuration.load_config()
    config.pipeline.dashboard.personal_assistant = True
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    monkeypatch.delenv("BC02_FIXTURE_DEMO", raising=False)
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    save(engine, "admin", Profile(countries=["Hàn Quốc"]))
    save(engine, "demo", Profile(countries=["Đài Loan"]))

    app = native_app()
    app.query_params["page"] = "Hồ sơ"
    app.run()
    assert active_view(app) == "Hồ sơ"
    assert not [item for item in app.selectbox if item.key == "profile-picker"]
    assert not [item for item in app.button if item.label == "Tạo hồ sơ"]
    next(item for item in app.text_input if item.label == "Họ và tên").set_value("Admin User")
    next(item for item in app.text_input if item.label == "Tên hiển thị").set_value("Admin")
    next(button for button in app.button if button.label == "Lưu thông tin").click().run()
    assert load(engine, "admin").full_name == "Admin User"
    assert app.button(key="account-logout")
    assert load(engine, "admin").display_name == "Admin"
    assert load(engine, "demo").display_name == ""
    assert load(engine, "demo").countries == ["Đài Loan"]


def test_update_flow_html_states():
    from bc02.dashboard.topics import update_flow_html

    step1 = update_flow_html(1, 0, 0, 0)
    assert step1.count("upd-flow-step current") == 1
    assert "upd-flow-step done" not in step1
    assert '<li class="upd-flow-step current"><span class="upd-flow-num">1</span>' in step1

    step3 = update_flow_html(3, 2, 1, 4)
    assert step3.count("upd-flow-step done") == 2
    assert '<li class="upd-flow-step current"><span class="upd-flow-num">3</span>' in step3
    assert "2 chủ đề · 1 thực thể" in step3


def test_updates_entity_mode_and_inline_chronology(engine, monkeypatch, tmp_path):
    import bc02.dashboard.app as dashboard

    config = configuration.load_config()
    config.pipeline.dashboard.personal_assistant = True
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    monkeypatch.setenv("BC02_FIXTURE_DEMO", "1")
    monkeypatch.setenv("TEST_DATABASE_URL", str(engine.url))
    rows = [
        story("kr-entity", "r1", PERIOD, facts=[PRICE]),
        story("kr-other", "r1", PERIOD, facts=[]),
    ]
    monkeypatch.setattr(dashboard, "reader_data", lambda *args: (rows, []))
    save(
        engine,
        ACCOUNT,
        Profile(
            countries=["Hàn Quốc"],
            watched_entities=[WatchedEntity(name=PRICE["entity"], country="Hàn Quốc")],
        ),
    )
    app = native_layout(AppTest.from_function(dashboard_entrypoint, default_timeout=30))
    app.query_params["page"] = "Hồ sơ"
    app.run()
    choose_page(app, "Cập nhật của tôi")
    app.segmented_control(key="update_mode").set_value("Thực thể theo dõi").run()
    assert not app.exception
    assert any(
        '<h3 class="upd-story-title">Tin kr-entity</h3>' in item.value for item in app.get("html")
    )
    next(button for button in app.button if button.label == "Xem diễn biến").click().run()
    assert not app.exception and active_view(app) == "Cập nhật của tôi"
    assert any(item.value == f"Diễn biến · {PRICE['entity']}" for item in app.subheader)
    next(
        button for button in app.button if button.label == "Quay lại danh sách cập nhật"
    ).click().run()
    assert "update_detail" not in app.session_state
    next(button for button in app.button if button.label == "Chọn thực thể theo dõi").click().run()
    assert app.session_state["mine-section-Cập nhật của tôi"] == "Hồ sơ"
    assert app.session_state["profile-tabs"] == "Thực thể"


def test_key_figure_and_story_row_html():
    from bc02.dashboard.topics import key_figure, story_row_html

    row = story(
        "s1",
        "r1",
        PERIOD,
        summary="Tóm tắt <script>alert(1)</script>",
        facts=[PRICE],
        score=0.84,
    )
    assert key_figure(row) == ("3.500.000 KRW", "Gói 14 ngày")
    full = story_row_html(row=row, scope_name="Ở cữ", compact=False)
    assert "upd-story-sum" in full
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in full
    assert 'href="https://a.example/1"' in full
    compact = story_row_html(row=row, scope_name="Ở cữ", compact=True)
    assert "upd-story-sum" not in compact
    assert '<h3 class="upd-story-title">Tin s1</h3>' in compact
