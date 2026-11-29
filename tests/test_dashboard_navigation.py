"""Dedicated pages expose only the actions belonging to their function."""

from pathlib import Path

import pytest
from dashboard_helpers import active_view, choose_page, page_actions
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from streamlit.testing.v1 import AppTest
from test_process import SCOPES, process, seed
from test_web_workflow import offline_workflow

from bc02.dashboard.app import PAGE_SECTIONS, PAGES
from bc02.db.models import Article, CrawlRun, RawDocument

pytestmark = pytest.mark.usefixtures("legacy_dashboard")


def open_app(engine, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    # The default start page is Tổng quan nhanh since 19/11/2026; start these checks at Giới thiệu.
    app.query_params["page"] = "Giới thiệu"
    return app.run()


def test_each_page_has_one_title_and_sidebar_navigation_with_logout(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    for page in ("Giới thiệu", "Xử lý AI"):
        choose_page(app, page)
        assert not app.exception
        assert all("Nội dung do AI tóm tắt" not in item.value for item in app.info)
        assert [item.value for item in app.header] == [page]
        assert active_view(app) == page
        assert app.caption[0].value == PAGES[page]
        assert not any('class="workspace-hero"' in item.proto.body for item in app.get("html"))
        sidebar = app.sidebar
        assert len(sidebar.radio) == 1 and not sidebar.expander
        assert sidebar.radio(key="navigation").options == [
            name for pages in PAGE_SECTIONS.values() for name in pages if name in PAGES
        ]
        assert sidebar.radio(key="navigation").value == page
        assert not sidebar.segmented_control
        assert not app.segmented_control
        assert [button.label for button in sidebar.button] == ["Đăng xuất"]
        assert not (sidebar.text_input or sidebar.multiselect or sidebar.caption)


def test_ai_notice_only_on_pages_with_ai_summaries(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    for page, expected in (
        ("Tổng quan kỳ", True),
        ("Danh sách tin", True),
        ("Kho bài đã cào", False),
        ("Kiểm tra xuất bản", False),
        ("Vận hành", False),
    ):
        choose_page(app, page)
        assert not app.exception
        shown = any("Nội dung do AI tóm tắt" in item.value for item in app.info)
        assert shown is expected, page


def test_navigation_only_loads_and_refreshes_published_rows_when_needed(engine, monkeypatch):
    from bc02.dashboard import repository

    calls = []
    original = repository.published_rows

    def read_published(*args, **kwargs):
        if kwargs.get("translated", True):
            calls.append("published")
        return original(*args, **kwargs)

    monkeypatch.setattr(repository, "published_rows", read_published)
    app = open_app(engine, monkeypatch)
    choose_page(app, "Xử lý AI")
    assert not app.exception and not calls
    for page in ("Danh sách tin", "Tổng quan kỳ", "Báo cáo"):
        choose_page(app, page)
        assert not app.exception
    assert calls == ["published"]

    seed(engine)
    process(engine)
    app.run()
    assert not app.exception and len(app.get("download_button")) == 2
    assert calls == ["published", "published"]


def test_sidebar_keeps_navigation_and_active_page_in_compact_mode(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    choose_page(app, "Danh sách tin")
    app.button(key="sidebar-toggle").click().run()
    assert not app.exception and active_view(app) == "Danh sách tin"
    assert app.button(key="sidebar-toggle").label == "Mở rộng"
    assert not app.sidebar.radio
    rail = {button.label: button for button in app.sidebar.button}
    assert rail["Danh sách tin"].proto.type == "secondary"
    assert rail["Kiểm tra xuất bản"].proto.help == "Kiểm tra xuất bản"
    rail["Vận hành"].click().run()
    assert not app.exception and active_view(app) == "Vận hành"
    assert app.query_params["page"] == "Vận hành"
    assert app.sidebar.button(key=rail["Vận hành"].key).proto.type == "secondary"
    app.button(key="sidebar-toggle").click().run()
    assert not app.exception and app.sidebar.radio(key="navigation").value == "Vận hành"
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(CrawlRun)) == 0


def test_workspace_layout_can_change_and_reset_without_changing_page(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    choose_page(app, "Danh sách tin")
    app.button(key="workspace-settings").click().run()
    app.radio(key="sidebar-variant-inset").set_value("floating").run()
    assert app.session_state["workspace_sidebar_variant"] == "floating"
    app.radio(key="sidebar-layout-expanded").set_value("full").run()
    assert app.session_state["workspace_collapse_mode"] == "full"
    assert app.session_state["sidebar_compact"]
    app.button(key="reset-workspace-layout").click().run()
    assert not app.exception and active_view(app) == "Danh sách tin"
    assert app.session_state["workspace_sidebar_variant"] == "inset"
    assert not app.session_state["sidebar_compact"]


def test_pipeline_controls_progress_and_publications_have_separate_sections(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    choose_page(app, "Vận hành")

    sections = {block.key: block for block in app.get("flex_container")}
    controls = sections["e2e-run"]
    progress = sections["section-pipeline-progress"]
    scopes = [block for key, block in sections.items() if str(key).startswith("section-scope-")]
    assert len(scopes) == SCOPES
    assert all(section.proto.flex_container.border for section in (controls, progress, *scopes))
    assert controls.button(key="start_workflow")
    assert {"Tiến độ theo bước", "Kết quả xuất bản theo scope"} <= {
        item.value for item in app.subheader
    }
    assert not progress.subheader and not any(scope.subheader for scope in scopes)


def test_pages_separate_actions_and_navigation_never_starts_jobs(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    assert app.header[0].value == "Giới thiệu"
    assert "Các chức năng của BC02" in [item.value for item in app.subheader]
    assert not page_actions(app)
    choose_page(app, "Vận hành")
    assert not app.exception and active_view(app) == "Vận hành"
    assert [tab.label for tab in app.tabs] == ["Chạy pipeline", "Nhật ký"]
    assert app.button(key="start_workflow")
    assert not {"start_collection", "start_processing", "check_embedding"} & {
        button.key for button in app.button
    }
    assert not {key for key in (button.key for button in app.button) if key.startswith("go-")}
    choose_page(app, "Thu thập dữ liệu")
    assert not app.exception and active_view(app) == "Thu thập dữ liệu"
    assert "start_collection" in {button.key for button in app.button}
    assert "start_processing" not in {button.key for button in app.button}
    app.button(key="go-Xử lý AI").click().run()
    assert not app.exception and active_view(app) == "Xử lý AI"
    assert "start_processing" in {button.key for button in app.button}
    assert "start_collection" not in {button.key for button in app.button}
    app.button(key="go-Kiểm tra xuất bản").click().run()
    assert not app.exception and active_view(app) == "Kiểm tra xuất bản"
    assert {button.key for button in page_actions(app)} == {"go-Báo cáo"}
    app.button(key="go-Báo cáo").click().run()
    assert not app.exception and active_view(app) == "Báo cáo"
    assert app.sidebar.radio(key="navigation").value == "Báo cáo"
    app.sidebar.radio(key="navigation").set_value("Kiểm tra xuất bản").run()
    assert not app.exception and active_view(app) == "Kiểm tra xuất bản"
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(CrawlRun)) == 0


def test_about_does_not_open_db_and_legacy_link_opens_operations(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    monkeypatch.setenv("DATABASE_URL", "invalid")
    app.run()
    assert not app.exception and not app.error
    assert app.header[0].value == "Giới thiệu"

    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    legacy = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    legacy.query_params["page"] = "Luồng E2E"
    legacy.run()
    assert not legacy.exception and active_view(legacy) == "Vận hành"
    assert legacy.button(key="start_workflow")
    for old, merged in (("Xu hướng", "Tổng quan kỳ"), ("Cài đặt", "Giới thiệu")):
        legacy = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
        legacy.query_params["page"] = old
        legacy.run()
        assert not legacy.exception and active_view(legacy) == merged
        if old == "Xu hướng":
            assert legacy.session_state["overview_tab"] == "Xu hướng"


def test_about_page_holds_configuration_and_documents_without_a_database(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    monkeypatch.setenv("DATABASE_URL", "invalid")
    choose_page(app, "Giới thiệu")
    assert not app.exception and app.header[0].value == "Giới thiệu"
    assert {item.label for item in app.metric} == {
        "Phạm vi theo dõi",
        "Luồng nguồn yêu cầu",
        "Cửa sổ kiểm tra nguồn",
        "Chu kỳ thu thập",
    }
    assert {"Cấu hình đang áp dụng", "Tài liệu và slide"} <= {item.value for item in app.subheader}
    assert not page_actions(app)


def test_processing_page_continues_collected_data_without_collecting_again(
    engine, tmp_path, monkeypatch
):
    import bc02.dashboard.collection as controls

    offline_workflow(tmp_path, monkeypatch)
    app = open_app(engine, monkeypatch)
    choose_page(app, "Thu thập dữ liệu")
    app.button(key="start_collection").click().run()
    assert not app.exception
    collection_id = app.session_state["collection_run_id"]

    def forbidden(*args, **kwargs):
        raise AssertionError("The AI page must not collect sources")

    monkeypatch.setattr(controls, "run_dashboard_collection", forbidden)
    app.button(key="go-Xử lý AI").click().run()
    app.button(key="start_processing").click().run()
    assert not app.exception
    processing_id = app.session_state["processing_run_id"]
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(CrawlRun)) == 2
        assert session.scalar(select(func.count()).select_from(RawDocument)) == 4
        assert session.scalar(select(func.count()).select_from(Article)) == 4
        assert session.get(CrawlRun, collection_id).status == "collected"
        assert session.get(CrawlRun, processing_id).status == "published"
    app.button(key="go-Kiểm tra xuất bản").click().run()
    assert not app.exception
    app.button(key="go-Báo cáo").click().run()
    assert not app.exception and len(app.get("download_button")) == 2


def test_publication_page_shows_held_checks_without_publish_override(engine, monkeypatch):
    seed(engine, streams={"live_news": "newsletter_website"})
    process(engine)
    app = open_app(engine, monkeypatch)
    choose_page(app, "Kiểm tra xuất bản")
    assert not app.exception
    assert any("giữ kỳ cũ" in item.value for item in app.markdown)
    assert any("Số luồng nguồn" in table.value.to_string() for table in app.dataframe)
    assert not app.get("download_button")
    assert {button.key for button in page_actions(app)} == {"go-Báo cáo"}
