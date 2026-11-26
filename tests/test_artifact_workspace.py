"""The approved workspace never serializes raw or held stories to the browser."""

import json
from pathlib import Path

from streamlit.components.v2.bidi_component.main import _make_trigger_id
from streamlit.proto.WidgetStates_pb2 import WidgetStates
from streamlit.testing.v1 import AppTest

from bc02.config import load_config
from bc02.dashboard.artifact_workspace import content_key, published_links, workspace_data
from bc02.dashboard.repository import period_status, published_rows, with_trails
from bc02.fixtures import FixtureSummaryModel
from bc02.pipeline.runner import run_fixture


def test_workspace_omits_readings_for_weeks_with_no_verified_summary(engine, tmp_path):
    config = load_config()
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    run_fixture(engine, config)
    rows = published_rows(engine, True, include_history=True, evidence=True)
    payload, _, _ = workspace_data(rows, period_status(engine, True), engine, config, True)

    assert payload["snapshot"]["weeks"]
    assert payload["snapshot"]["readings"] == {}


def test_workspace_uses_published_evidence_and_saved_reading(engine, tmp_path):
    from bc02.assistant.market_summary import summarize_market

    config = load_config()
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    run_id = run_fixture(engine, config)
    rows = published_rows(engine, True, include_history=True, evidence=True)
    rows = with_trails(engine, rows)
    for row in rows:
        row["raw_text"] = "Full article text must stay on the server"
    periods = period_status(engine, True)
    assert workspace_data(rows, periods, engine, config, True)[0]["snapshot"]["readings"] == {}
    stored = summarize_market(engine, config, FixtureSummaryModel(), run_id)
    assert stored is not None
    payload, _, _ = workspace_data(rows, periods, engine, config, True)
    stories = payload["snapshot"]["catalogue"]["stories"]
    assert len(stories) == 8
    assert "Full article text" not in str(payload)
    assert payload["admin"] == []
    reading = payload["snapshot"]["readings"][stories[0]["w"]]
    assert reading["version"] == "market-reading-v2"
    displayed = {story["id"] for story in stories}
    assert all(set(card["ids"]) <= displayed for card in reading["cards"])
    assert published_links(["javascript:alert(1)", "https://example.invalid/link"]) == [
        "https://example.invalid/link"
    ]


def test_streamlit_starts_with_approved_visual_workspace(engine, monkeypatch):
    run_fixture(engine, load_config())
    monkeypatch.setenv("BC02_FIXTURE_DEMO", "1")
    monkeypatch.setenv("TEST_DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    assert not app.exception
    assert len(app.get("bidi_component")) == 1


def open_workspace(engine, monkeypatch, page: str | None = None) -> AppTest:
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=60)
    if page:
        app.query_params["page"] = page
    return app.run()


def test_approved_layout_never_draws_the_native_sidebar_or_header(engine, monkeypatch):
    run_fixture(engine, load_config())
    app = open_workspace(engine, monkeypatch)
    assert not app.exception
    assert len(app.get("bidi_component")) == 1
    # The marker comes first so dashboard.css hides native chrome from the first frame.
    assert "aw-mode" in app.get("html")[0].proto.body
    assert not app.sidebar.radio and not app.sidebar.button
    assert not app.header


def test_approved_workspace_uses_the_page_in_browser_history(engine, monkeypatch):
    run_fixture(engine, load_config())
    app = open_workspace(engine, monkeypatch, "Hỏi đáp")

    app.query_params["page"] = "Vận hành"
    app.run()

    assert not app.exception
    assert app.button(key="start_workflow")


def test_workspace_click_reads_publication_revision_once(engine, monkeypatch):
    from bc02.dashboard import repository

    run_fixture(engine, load_config())
    app = open_workspace(engine, monkeypatch)
    revision = repository.publication_revision
    reads = 0

    def count_revision(*args, **kwargs):
        nonlocal reads
        reads += 1
        return revision(*args, **kwargs)

    monkeypatch.setattr(repository, "publication_revision", count_revision)
    widget_id = app.get("bidi_component")[0].proto.id
    widgets = WidgetStates()
    widgets.widgets.add(
        id=_make_trigger_id(widget_id, "events"),
        json_trigger_value=json.dumps([{"event": "open_view", "value": {"page": "Báo cáo"}}]),
    )
    app._run(widgets)

    assert not app.exception
    assert app.query_params["page"] == "Báo cáo"
    assert reads == 1


def test_workspace_load_error_replaces_the_loading_message(engine, monkeypatch):
    from sqlalchemy.exc import SQLAlchemyError

    from bc02.dashboard import artifact_workspace

    def fail_to_load(*args, **kwargs):
        raise SQLAlchemyError("fixture error")

    monkeypatch.setattr(artifact_workspace, "workspace_data", fail_to_load)
    app = open_workspace(engine, monkeypatch)

    assert not app.exception
    assert app.error[0].value.startswith("Không thể mở dữ liệu.")
    assert not any('class="aw-mode"' in element.proto.body for element in app.get("html"))


def test_reader_reuses_rows_until_the_snapshot_changes(engine, monkeypatch):
    from unittest.mock import Mock

    from bc02.dashboard import app

    read = Mock(wraps=app.published_rows)
    monkeypatch.setattr(app, "published_rows", read)
    database = str(engine.url)
    revision = app.publication_revision(engine, demo=True)
    assert app.published_reader_rows(database, revision, True) == []
    assert app.published_reader_rows(database, revision, True) == []
    assert read.call_count == 1
    run_fixture(engine, load_config())
    revision = app.publication_revision(engine, demo=True)
    assert app.published_reader_rows(database, revision, True)
    assert read.call_count == 2


def test_workspace_sends_published_content_only_when_needed(engine, monkeypatch):
    from bc02.assistant.market_summary import summarize_market

    config = load_config()
    run_id = run_fixture(engine, config)
    monkeypatch.setenv("BC02_FIXTURE_DEMO", "1")
    monkeypatch.setenv("TEST_DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)

    def message():
        assert not app.exception
        return json.loads(app.get("bidi_component")[0].proto.json)

    app.run()
    initial = message()
    assert initial["snapshot"]["catalogue"]["stories"]
    app.run()
    assert "snapshot" not in message()
    assert message()["snapshotVersion"] == initial["snapshotVersion"]

    assert summarize_market(engine, config, FixtureSummaryModel(), run_id) is not None
    app.run()
    updated = message()
    assert updated["snapshotVersion"] != initial["snapshotVersion"]
    assert updated["snapshot"]["readings"]

    widgets = WidgetStates()
    widgets.widgets.add(
        id=_make_trigger_id(app.get("bidi_component")[0].proto.id, "events"),
        json_trigger_value=json.dumps(
            [{"event": "open_view", "value": {"page": "reload-snapshot"}}]
        ),
    )
    app._run(widgets)
    assert message()["snapshot"] == updated["snapshot"]


def test_chat_opens_inside_the_workspace_and_keeps_the_asked_question(engine, monkeypatch):
    from bc02.dashboard import chat

    run_fixture(engine, load_config())
    # Real AI settings are not available offline; only the page around the chat is checked.
    monkeypatch.setattr(chat, "processing_blocker", lambda config: None)
    app = open_workspace(engine, monkeypatch, "Hỏi đáp")
    assert not app.exception
    assert len(app.get("bidi_component")) == 1
    assert not app.sidebar.radio
    # The question waits beside the profile picker until a profile is selected.
    app.session_state["chat_suggestion"] = "Có gì mới?"
    app.run()
    assert any(button.label == "Tạo hoặc quản lý hồ sơ" for button in app.button)
    assert any("Có gì mới?" in caption.value for caption in app.caption)
    assert app.session_state["chat_suggestion"] == "Có gì mới?"


def test_every_admin_page_opens_one_operations_page_with_all_sections(engine, monkeypatch):
    run_fixture(engine, load_config())
    for page in ("Vận hành", "Kho bài đã cào", "Giới thiệu"):
        app = open_workspace(engine, monkeypatch, page)
        assert not app.exception, page
        assert not app.sidebar.radio
        # Controls of every former admin page are on the one page; opening it starts no job.
        for key in ("start_workflow", "start_collection", "start_processing", "filter_collected"):
            assert app.button(key=key).value is False, (page, key)
        # The last section (Giới thiệu) is drawn too.
        assert app.text_input(key="slide_embed_url")


def test_server_navigation_marks_the_route_once(monkeypatch):
    from bc02.dashboard import artifact_workspace

    state: dict[str, str] = {"aw_route": "xu-huong"}
    monkeypatch.setattr(artifact_workspace.st, "session_state", state)
    artifact_workspace.mark_navigation()
    assert len(state["aw_token"]) == 12 and "aw_route" not in state
    views = artifact_workspace.admin_views(load_config())
    header = artifact_workspace.native_header("Thu thập dữ liệu", views)
    assert header and header["route"] == "quan-tri" and header["section"] == "thu-thap"
    assert artifact_workspace.native_header("Danh sách tin", []) is None
    assert artifact_workspace.native_header("Báo cáo", [])["below"] is True
    personal_named = artifact_workspace.native_header("Cập nhật của tôi", [], "vinh")
    personal_default = artifact_workspace.native_header("Cập nhật của tôi", [])
    assert personal_named and personal_named["title"] == "vinh"
    assert personal_default and personal_default["title"] == "Tôi"


def test_signal_headline_split_and_evidence_meter() -> None:
    from bc02.dashboard.market import evidence_meter_level, split_signal_headline

    entity, before, after, week = split_signal_headline(
        "Trung tâm Taebaek: 1.500.000 KRW → 1.800.000 KRW, so với tuần 16/11 – 22/11/2026",
        "Giá",
    )
    assert entity == "Trung tâm Taebaek"
    assert before == "1.500.000 KRW"
    assert after == "1.800.000 KRW"
    assert week == "16/11 – 22/11/2026"
    assert evidence_meter_level("E3 (Chính thức)") == 3
    assert evidence_meter_level("E2 (Nhiều nguồn)") == 2
    assert evidence_meter_level("E1 (Đơn nguồn)") == 1


def test_workspace_cache_key_follows_row_content() -> None:
    """The cheap key replaces Streamlit's slow hashing of the rows and still sees edits."""
    rows = [{"title": "A", "facts": [{"value": "1"}]}]
    assert content_key((rows, [])) == content_key(([{"title": "A", "facts": [{"value": "1"}]}], []))
    rows[0]["facts"][0]["value"] = "2"
    assert content_key((rows, [])) != content_key(([{"title": "A", "facts": [{"value": "1"}]}], []))
