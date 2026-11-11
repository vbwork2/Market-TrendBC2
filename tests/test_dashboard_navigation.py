"""Dedicated pages expose only the actions belonging to their function."""

from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from streamlit.testing.v1 import AppTest
from test_process import SCOPES, process, seed
from test_web_workflow import offline_workflow

from bc02.dashboard.app import PAGES
from bc02.db.models import Article, CrawlRun, RawDocument


def open_app(engine, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    return AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()


def test_each_page_has_one_title_and_the_sidebar_only_navigates(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    for page in ("Giới thiệu", "Xử lý AI"):
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception
        assert all("Nội dung do AI tóm tắt" not in item.value for item in app.info)
        assert [item.value for item in app.header] == [page]
        assert app.caption[0].value == PAGES[page]
        assert not any('class="workspace-hero"' in item.proto.body for item in app.get("html"))
        sidebar = app.sidebar
        assert len(sidebar.radio) == 1
        assert not (sidebar.button or sidebar.text_input or sidebar.multiselect or sidebar.caption)


def test_ai_notice_only_on_pages_with_ai_summaries(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    for page, expected in (
        ("Tổng quan kỳ", True),
        ("Danh sách tin", True),
        ("Kho bài đã cào", False),
        ("Kiểm tra xuất bản", False),
        ("Vận hành", False),
    ):
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception
        shown = any("Nội dung do AI tóm tắt" in item.value for item in app.info)
        assert shown is expected, page


def test_pipeline_controls_progress_and_publications_have_separate_sections(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    app.sidebar.radio[0].set_value("Vận hành").run()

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
    assert not app.button
    app.sidebar.radio[0].set_value("Vận hành").run()
    assert not app.exception and app.header[0].value == "Vận hành"
    assert [tab.label for tab in app.tabs] == ["Chạy pipeline", "Nhật ký"]
    assert app.button(key="start_workflow")
    assert not {"start_collection", "start_processing", "check_embedding"} & {
        button.key for button in app.button
    }
    assert not {key for key in (button.key for button in app.button) if key.startswith("go-")}
    app.sidebar.radio[0].set_value("Thu thập dữ liệu").run()
    assert not app.exception and app.header[0].value == "Thu thập dữ liệu"
    assert "start_collection" in {button.key for button in app.button}
    assert "start_processing" not in {button.key for button in app.button}
    app.button(key="go-Xử lý AI").click().run()
    assert not app.exception and app.header[0].value == "Xử lý AI"
    assert "start_processing" in {button.key for button in app.button}
    assert "start_collection" not in {button.key for button in app.button}
    app.button(key="go-Kiểm tra xuất bản").click().run()
    assert not app.exception and app.header[0].value == "Kiểm tra xuất bản"
    assert {button.key for button in app.button} == {"go-Báo cáo"}
    app.button(key="go-Báo cáo").click().run()
    assert not app.exception and app.header[0].value == "Báo cáo"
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
    assert not legacy.exception and legacy.header[0].value == "Vận hành"
    assert legacy.button(key="start_workflow")
    for old, merged in (("Xu hướng", "Tổng quan kỳ"), ("Cài đặt", "Giới thiệu")):
        legacy = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
        legacy.query_params["page"] = old
        legacy.run()
        assert not legacy.exception and legacy.header[0].value == merged


def test_about_page_holds_configuration_and_documents_without_a_database(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    monkeypatch.setenv("DATABASE_URL", "invalid")
    app.sidebar.radio[0].set_value("Giới thiệu").run()
    assert not app.exception and app.header[0].value == "Giới thiệu"
    assert {item.label for item in app.metric} == {
        "Phạm vi theo dõi",
        "Luồng nguồn yêu cầu",
        "Cửa sổ kiểm tra nguồn",
        "Chu kỳ thu thập",
    }
    assert {"Cấu hình đang áp dụng", "Tài liệu và slide"} <= {item.value for item in app.subheader}
    assert not app.button


def test_processing_page_continues_collected_data_without_collecting_again(
    engine, tmp_path, monkeypatch
):
    import bc02.dashboard.collection as controls

    offline_workflow(tmp_path, monkeypatch)
    app = open_app(engine, monkeypatch)
    app.sidebar.radio[0].set_value("Thu thập dữ liệu").run()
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
    app.sidebar.radio[0].set_value("Kiểm tra xuất bản").run()
    assert not app.exception
    assert any("giữ kỳ cũ" in item.value for item in app.markdown)
    assert any("Số luồng nguồn" in table.value.to_string() for table in app.dataframe)
    assert not app.get("download_button")
    assert {button.key for button in app.button} == {"go-Báo cáo"}
