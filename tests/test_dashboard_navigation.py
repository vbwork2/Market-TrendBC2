"""Dedicated pages expose only the actions belonging to their function."""

from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from streamlit.testing.v1 import AppTest
from test_process import process, seed
from test_web_workflow import offline_workflow

from bc02.db.models import Article, CrawlRun, RawDocument


def open_app(engine, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    return AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()


def test_page_headers_show_the_title_without_the_banner_or_overline(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    for page, title in (
        ("Giới thiệu", "BC02 Market Trends"),
        ("Xử lý AI", "Gộp tin và kiểm chứng nội dung"),
    ):
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception
        assert all("Nội dung do AI tóm tắt" not in item.value for item in app.info)
        hero = next(
            item.proto.body
            for item in app.get("html")
            if 'class="workspace-hero"' in item.proto.body
        )
        assert f'<h1 class="hero-title">{title}</h1>' in hero
        assert "KHÔNG GIAN NGHIÊN CỨU / BC02" not in hero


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
    app.button(key="go-Vận hành").click().run()

    sections = {block.key: block for block in app.get("flex_container")}
    controls = sections["e2e-run"]
    progress = sections["section-pipeline-progress"]
    publication = sections["section-pipeline-publication"]
    assert all(section.proto.flex_container.border for section in (controls, progress, publication))
    assert controls.button(key="start_workflow")
    assert {"Tiến độ theo bước", "Kết quả xuất bản theo scope"} <= {
        item.value for item in app.subheader
    }
    assert not progress.subheader and not publication.subheader


def test_pages_separate_actions_and_navigation_never_starts_jobs(engine, monkeypatch):
    app = open_app(engine, monkeypatch)
    assert app.header[0].value == "Giới thiệu"
    assert "Các chức năng của BC02" in [item.value for item in app.subheader]
    assert {button.key for button in app.button} == {"go-Vận hành", "go-Tổng quan kỳ"}
    app.button(key="go-Vận hành").click().run()
    assert not app.exception and app.header[0].value == "Vận hành"
    assert [tab.label for tab in app.tabs] == ["Chạy pipeline", "Nhật ký"]
    assert app.button(key="start_workflow")
    assert not {"start_collection", "start_processing", "check_embedding"} & {
        button.key for button in app.button
    }
    app.button(key="go-Thu thập dữ liệu").click().run()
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
