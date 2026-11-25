"""The approved workspace never serializes raw or held stories to the browser."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from bc02.config import load_config
from bc02.dashboard.artifact_workspace import published_links, workspace_data
from bc02.dashboard.repository import period_status, published_rows, with_trails
from bc02.fixtures import FixtureSummaryModel
from bc02.pipeline.runner import run_fixture


def test_workspace_omits_readings_for_weeks_with_no_verified_summary(engine, tmp_path):
    config = load_config()
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    run_fixture(engine, config)
    rows = published_rows(engine, True, include_history=True, evidence=True)
    payload, _, _ = workspace_data(rows, period_status(engine, True), engine, config, True)

    assert payload["weeks"]
    assert payload["readings"] == {}


def test_workspace_uses_published_evidence_and_saved_reading(engine, tmp_path):
    from bc02.assistant.market_summary import summarize_market

    config = load_config()
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    run_id = run_fixture(engine, config)
    stored = summarize_market(engine, config, FixtureSummaryModel(), run_id)
    assert stored is not None
    rows = published_rows(engine, True, include_history=True, evidence=True)
    rows = with_trails(engine, rows)
    for row in rows:
        row["raw_text"] = "Full article text must stay on the server"
    payload, _, _ = workspace_data(rows, period_status(engine, True), engine, config, True)
    stories = payload["catalogue"]["stories"]
    assert len(stories) == 8
    assert "Full article text" not in str(payload)
    assert payload["admin"] == []
    reading = payload["readings"][stories[0]["w"]]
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
    assert app.selectbox(key="chat-profile-picker")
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
