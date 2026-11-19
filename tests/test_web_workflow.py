"""Exercise the web workflow through real collection, processing and report code offline."""

from datetime import UTC, date, datetime, time, timedelta
from email import policy
from email.parser import BytesParser
from io import BytesIO
from pathlib import Path

import httpx
import pytest
from dashboard_helpers import choose_page, page_actions, select_news_row
from openpyxl import load_workbook
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from streamlit.testing.v1 import AppTest
from test_collect import ARTICLE, feed, setup
from test_process import SCOPES, VerifiedLLM, process, seed

from bc02.adapters.clients import FakeEmbeddingClient, FakeLLMClient
from bc02.config import load_config
from bc02.dashboard.collection import collection_lock, run_dashboard_workflow
from bc02.dashboard.reports import published_report
from bc02.db.models import (
    Article,
    CrawlRun,
    Feedback,
    RawDocument,
    ReportDelivery,
    StoryDomain,
    utcnow,
)
from bc02.pipeline.collect import run_collection
from bc02.pipeline.trends import week_range, week_start

pytestmark = pytest.mark.usefixtures("legacy_dashboard")


def configure_ai(monkeypatch):
    values = {
        "LLM_PROVIDER": "openai",
        "OPENAI_API_KEY": "offline-secret",
        "OPENAI_MODEL": "offline-model",
        "OPENAI_INPUT_USD_PER_MILLION": "1",
        "OPENAI_OUTPUT_USD_PER_MILLION": "2",
        "EMBEDDING_PROVIDER": "bge_m3",
        "BGE_M3_URL": "http://127.0.0.1:8080",
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)


def offline_workflow(tmp_path, monkeypatch, streams=4):
    import bc02.config as configuration
    import bc02.dashboard.collection as controls
    import bc02.pipeline.process as processing

    configure_ai(monkeypatch)
    root = setup(tmp_path)
    config = load_config(root)
    config.pipeline.dashboard.topic_workspace = False
    template = next(source for source in config.sources.sources if source.enabled)
    config.sources.sources = [
        template.model_copy(
            update={
                "id": f"offline-{index}",
                "name": f"Nguồn {index}",
                "stream": stream,
                "url": f"https://source{index}.example.invalid/rss",
            }
        )
        for index, stream in enumerate(
            ["newsletter_website", "web_crawl", "search_engine", "social_community"][:streams]
        )
    ]
    config.sources.review_status = "approved"
    # One sentence covers all four scopes so every scope can pass the gate.
    body = (
        "Trung tâm ở cữ ra mắt gói dịch vụ chăm sóc sau sinh tại nhà cho gia đình, "
        "cùng gói dịch vụ thai sản và hỗ trợ sinh sản mới. "
    ) * 8

    def handle(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.path == "/rss":
            return httpx.Response(
                200,
                text=feed(f"https://{request.url.host}/story"),
                headers={"content-type": "application/xml"},
            )
        if request.url.path == "/story":
            return httpx.Response(
                200, text=ARTICLE.format(body), headers={"content-type": "text/html"}
            )
        pytest.fail(f"Unexpected HTTP request: {request.url}")

    client_type = httpx.Client

    class OfflineHTTP(client_type):
        def __init__(self, **kwargs):
            super().__init__(transport=httpx.MockTransport(handle))

    monkeypatch.setattr(httpx, "Client", OfflineHTTP)

    def collect(*args, **kwargs):
        kwargs["root"] = root
        return run_collection(*args, **kwargs, output_dir=tmp_path / "crawl", sleep=lambda _: None)

    monkeypatch.setattr(controls, "run_collection", collect)
    monkeypatch.setattr(controls, "check_connection", lambda config: {"ok": True})
    monkeypatch.setattr(processing, "live_clients", lambda: (VerifiedLLM(), FakeEmbeddingClient()))
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    return root, config


def test_web_button_runs_collection_ai_gate_download_and_feedback(engine, tmp_path, monkeypatch):
    offline_workflow(tmp_path, monkeypatch, streams=3)
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    choose_page(app, "Vận hành")
    assert not app.button(key="start_workflow").disabled
    app.button(key="start_workflow").click().run()
    assert not app.exception
    assert app.status[0].state == "complete"
    assert sum(item.value == "Qua publish gate ở lượt gần nhất" for item in app.caption) == SCOPES
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(RawDocument)) == 3
        assert session.scalar(select(func.count()).select_from(Article)) == 3
        result = session.get(CrawlRun, app.session_state["processing_run_id"])
        assert result.status == "published" and all(result.metrics["publication"].values())
    choose_page(app, "Báo cáo")
    assert not app.exception and len(app.get("download_button")) == 2
    choose_page(app, "Danh sách tin")
    app.text_input(key="reviewer_name").set_value("test-reviewer").run()
    select_news_row(app)
    next(button for button in app.button if (button.key or "").startswith("card-")).click().run()
    assert not app.exception
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Feedback)) == 1
        assert session.scalar(select(func.count()).select_from(ReportDelivery)) == 0


def test_workflow_with_two_streams_is_held_and_has_no_report(engine, tmp_path, monkeypatch):
    root, config = offline_workflow(tmp_path, monkeypatch, streams=2)
    events = []
    lock = collection_lock(engine.url.render_as_string(hide_password=False))

    def stage(name, run_id):
        assert lock.locked()
        events.append(name)

    result = run_dashboard_workflow(engine, config, on_stage=stage, root=root)
    assert events == ["collected", "processed"] and not lock.locked()
    assert result.report is None
    with Session(engine) as session:
        run = session.get(CrawlRun, result.processing_id)
        assert run.status == "held"
        assert not any(run.metrics["publication"].values())
    with pytest.raises(ValueError, match="publish gate"):
        published_report(engine, config)
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    choose_page(app, "Vận hành")
    assert not app.exception
    assert sum("Bị giữ" in item.value for item in app.caption) == SCOPES
    assert sum("Chưa có kỳ thật để hiển thị" in item.value for item in app.markdown) == SCOPES
    choose_page(app, "Báo cáo")
    assert not app.exception and not app.get("download_button")


def test_workflow_prechecks_ai_before_collection_and_releases_lock(engine, monkeypatch):
    import bc02.dashboard.collection as controls

    configure_ai(monkeypatch)
    monkeypatch.delenv("BGE_M3_URL")

    def forbidden(*args, **kwargs):
        pytest.fail("Must check processing configuration before starting collection")

    monkeypatch.setattr(controls, "run_collection", forbidden)
    with pytest.raises(PermissionError, match="BGE_M3"):
        run_dashboard_workflow(engine, load_config())
    lock = collection_lock(engine.url.render_as_string(hide_password=False))
    assert not lock.locked()
    with lock, pytest.raises(PermissionError, match="lượt thu thập hoặc xử lý khác"):
        run_dashboard_workflow(engine, load_config())


def test_workflow_blocks_collection_when_embedding_is_unreachable(engine, monkeypatch):
    import bc02.dashboard.collection as controls

    configure_ai(monkeypatch)

    def unreachable(config):
        raise httpx.ConnectError("Offline embedding service")

    def forbidden(*args, **kwargs):
        pytest.fail("Must check the embedding connection before collecting")

    monkeypatch.setattr(controls, "check_connection", unreachable)
    monkeypatch.setattr(controls, "run_collection", forbidden)
    with pytest.raises(PermissionError, match="BGE-M3 chưa sẵn sàng"):
        run_dashboard_workflow(engine, load_config())
    assert not collection_lock(engine.url.render_as_string(hide_password=False)).locked()


def test_workflow_processing_failure_keeps_collection_and_allows_retry(
    engine, tmp_path, monkeypatch
):
    import bc02.dashboard.collection as controls

    root, config = offline_workflow(tmp_path, monkeypatch)
    original = controls.run_processing

    def fail(*args, **kwargs):
        raise RuntimeError("provider-unavailable")

    monkeypatch.setattr(controls, "run_processing", fail)
    with pytest.raises(RuntimeError, match="provider-unavailable"):
        run_dashboard_workflow(engine, config, root=root)
    assert not collection_lock(engine.url.render_as_string(hide_password=False)).locked()
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(RawDocument)) == 4
        assert session.scalar(select(func.count()).select_from(Article)) == 0
    monkeypatch.setattr(controls, "run_processing", original)
    result = run_dashboard_workflow(engine, config, root=root)
    assert result.report is not None and result.report.stories > 0
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(RawDocument)) == 4


def test_report_keeps_published_period_when_latest_is_held_and_does_not_send(engine, monkeypatch):
    seed(engine)
    published = process(engine)
    first = published_report(engine, load_config())
    with Session(engine) as session:
        session.delete(session.query(Article).first())
        session.commit()
    process(engine, llm=FakeLLMClient())
    monkeypatch.setenv("EMAIL_PROVIDER", "smtp")
    bundle = published_report(engine, load_config())
    assert bundle.periods == first.periods and set(bundle.periods.values()) == {published}
    book = load_workbook(BytesIO(bundle.workbook))
    assert book.sheetnames == ["Danh sách tin", "Tổng hợp kỳ", "Số liệu thị trường", "Thực thể"]
    assert book.worksheets[0].max_row == bundle.stories + 2
    message = BytesParser(policy=policy.default).parsebytes(bundle.email)
    assert not message.get("To")
    attachment = next(message.iter_attachments())
    assert attachment.get_payload(decode=True) == bundle.workbook
    assert "không phải tư vấn y khoa" in message.get_body().get_content()
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(ReportDelivery)) == 0


def test_report_selects_published_week_and_previews_same_email(engine, monkeypatch):
    seed(engine, age_days=28)
    current = process(engine)
    week = week_start(utcnow().date() - timedelta(days=14))
    # Monday 01:00 in Vietnam is still Sunday in the database timezone.
    reference = datetime.combine(date.fromisoformat(week), time(18), UTC) - timedelta(days=1)
    previous = "previous-week-first-publication"
    latest = "previous-week-second-publication"
    summary = "Bản tóm tắt của kỳ đã chọn <b>kiểm thử</b>."
    config = load_config()
    with Session(engine) as session:
        streams = {"collected": 4, "rejected": 1, "kept": 3, "rejected_rate": 25.0}
        session.add_all(
            [
                CrawlRun(
                    id=previous,
                    started_at=reference,
                    fixture=False,
                    status="published",
                    metrics={"publication": {pack.domain_id: True for pack in config.domains}},
                ),
                CrawlRun(
                    id=latest,
                    started_at=reference,
                    fixture=False,
                    status="held",
                    metrics={
                        "publication": {"o_cu": True},
                        "executed_at": (reference + timedelta(minutes=1)).isoformat(),
                    },
                ),
                CrawlRun(
                    id="historical-collection",
                    started_at=reference,
                    fixture=False,
                    status="collected",
                    metrics={"streams": {"web_crawl": streams}},
                ),
                CrawlRun(
                    id="current-collection",
                    started_at=utcnow(),
                    fixture=False,
                    status="collected",
                    metrics={"streams": {"search_engine": streams}},
                ),
            ]
        )
        for story in session.scalars(select(StoryDomain).where(StoryDomain.run_id == current)):
            fields = {
                column.name: getattr(story, column.name) for column in StoryDomain.__table__.columns
            }
            session.add(StoryDomain(**{**fields, "run_id": previous}))
            session.add(
                StoryDomain(**{**fields, "run_id": latest, "summary": summary, "score": 1.0})
            )
        session.commit()

    assert set(published_report(engine, config).periods.values()) == {current}
    bundle = published_report(engine, config, week=week)
    assert bundle.periods["o_cu"] == latest
    assert {run for scope, run in bundle.periods.items() if scope != "o_cu"} == {previous}
    book = load_workbook(BytesIO(bundle.workbook))
    assert book["Tổng hợp kỳ"]["A1"].value == f"Tuần {week_range(week)}"
    assert [row[0] for row in book["Tổng hợp kỳ"].values].count("web_crawl") == 1
    assert "search_engine" not in [row[0] for row in book["Tổng hợp kỳ"].values]
    assert book["Danh sách tin"].max_row == bundle.stories + 2
    assert summary in [
        row[2] for row in book["Danh sách tin"].iter_rows(min_row=3, values_only=True)
    ]
    message = BytesParser(policy=policy.default).parsebytes(bundle.email)
    assert not message.get("To") and message["Subject"] == bundle.subject
    assert message.get_body().get_content() == bundle.email_body
    assert (
        summary in bundle.email_body
        and next(message.iter_attachments()).get_payload(decode=True) == bundle.workbook
    )

    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    choose_page(app, "Báo cáo")
    selector = app.selectbox(key="report_week")
    assert f"Tuần {week_range(week)}" in selector.options
    selector.set_value(week).run()
    assert not app.exception and len(app.get("download_button")) == 2
    assert any("Chưa có bản ghi giao báo cáo" in item.value for item in app.caption)
    assert any("&lt;b&gt;kiểm thử&lt;/b&gt;" in item.value for item in app.get("html"))
    label = f"Kỳ {date.fromisoformat(week):%d/%m/%Y} 01:00:00"
    assert app.dataframe[0].value["Kỳ xuất bản (giờ Việt Nam)"].unique().tolist() == [label]
    choose_page(app, "Danh sách tin")
    period_filter = app.multiselect(key="filter-Danh sách tin-run_id")
    assert period_filter.options[1:] == [f"{label} · Bản 2", f"{label} · Bản 1"]
    period_filter.set_value([latest]).run()
    select_news_row(app)
    assert not app.exception
    assert any(item.value == f"Xuất bản trong {label}" for item in app.caption)
    assert any(item.value == summary for item in app.text)
    period_filter = app.multiselect(key="filter-Danh sách tin-run_id")
    period_filter.set_value([previous]).run()
    assert all(item.value != summary for item in app.text)
    choose_page(app, "Báo cáo")
    assert app.selectbox(key="report_week").value == week
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(ReportDelivery)) == 0
        session.add(
            ReportDelivery(
                id=f"live-{week}",
                week=week,
                fixture=False,
                kind="file",
                run_ids=bundle.periods,
                file_name=bundle.filename,
                transport="outbox",
                status="sent",
            )
        )
        session.commit()
    app.run()
    assert any("Đã ghi outbox cục bộ" in item.value for item in app.get("html"))
    assert any("Cùng snapshot" in item.value for item in app.caption)


def test_reader_search_and_pagination_reset_after_filter(engine, monkeypatch):
    import bc02.config as configuration

    seed(engine)
    process(engine)
    config = load_config()
    config.pipeline.dashboard.stories_per_page = 1
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    choose_page(app, "Danh sách tin")
    app.selectbox[1].select(2).run()
    assert app.dataframe[0].value["Hạng"].tolist() == [2]
    select_news_row(app)
    cards = [item.value for item in app.get("html") if 'class="story-card-title"' in item.value]
    assert len(cards) == 1 and "#2 ·" in cards[0]
    app.multiselect(key="filter-Danh sách tin-domain_id").set_value(["o_cu"]).run()
    assert app.selectbox[1].value == 1
    assert app.dataframe[0].value["Hạng"].tolist() == [1]
    select_news_row(app)
    assert any('class="story-kicker">#1 ·' in item.value for item in app.get("html"))
    app.text_input(key="story_search").set_value("CHAM SOC").run()
    assert not app.exception and app.button
    app.text_input(key="story_search").set_value("no-matching-story").run()
    assert not app.exception and not page_actions(app)
    app.text_input(key="story_search").set_value("").run()
    original_date = (utcnow() - timedelta(days=1)).date()
    app.date_input(key="reader_date_range").set_value(
        (original_date - timedelta(days=1), original_date + timedelta(days=1))
    ).run()
    assert not app.exception and app.button
    app.date_input(key="reader_date_range").set_value(
        (original_date - timedelta(days=7), original_date - timedelta(days=2))
    ).run()
    assert not app.exception and not page_actions(app)
