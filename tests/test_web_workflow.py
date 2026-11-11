"""Exercise the web workflow through real collection, processing and report code offline."""

from email import policy
from email.parser import BytesParser
from io import BytesIO
from pathlib import Path

import httpx
import pytest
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
from bc02.db.models import Article, CrawlRun, Feedback, RawDocument, ReportDelivery
from bc02.pipeline.collect import run_collection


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
    offline_workflow(tmp_path, monkeypatch)
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    app.sidebar.radio[0].set_value("Vận hành").run()
    assert not app.button(key="start_workflow").disabled
    app.button(key="start_workflow").click().run()
    assert not app.exception
    assert app.status[0].state == "complete"
    assert sum(item.value == "Qua publish gate ở lượt gần nhất" for item in app.caption) == SCOPES
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(RawDocument)) == 4
        assert session.scalar(select(func.count()).select_from(Article)) == 4
        result = session.get(CrawlRun, app.session_state["processing_run_id"])
        assert result.status == "published" and all(result.metrics["publication"].values())
    app.sidebar.radio[0].set_value("Báo cáo").run()
    assert not app.exception and len(app.get("download_button")) == 2
    app.sidebar.radio[0].set_value("Danh sách tin").run()
    app.text_input(key="reviewer_name").set_value("test-reviewer").run()
    app.button[0].click().run()
    assert not app.exception
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Feedback)) == 1
        assert session.scalar(select(func.count()).select_from(ReportDelivery)) == 0


def test_workflow_with_one_stream_is_held_and_has_no_report(engine, tmp_path, monkeypatch):
    root, config = offline_workflow(tmp_path, monkeypatch, streams=1)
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
    app.sidebar.radio[0].set_value("Vận hành").run()
    assert not app.exception
    assert sum("Bị giữ" in item.value for item in app.caption) == SCOPES
    assert sum("Chưa có kỳ thật để hiển thị" in item.value for item in app.markdown) == SCOPES
    app.sidebar.radio[0].set_value("Báo cáo").run()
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
    assert book.sheetnames == ["Danh sách tin", "Tổng hợp kỳ"]
    assert book.worksheets[0].max_row == bundle.stories + 2
    message = BytesParser(policy=policy.default).parsebytes(bundle.email)
    assert not message.get("To")
    attachment = next(message.iter_attachments())
    assert attachment.get_payload(decode=True) == bundle.workbook
    assert "không phải tư vấn y khoa" in message.get_body().get_content()
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(ReportDelivery)) == 0


def test_reader_search_and_pagination_reset_after_filter(engine, monkeypatch):
    import bc02.config as configuration

    seed(engine)
    process(engine)
    config = load_config()
    config.pipeline.dashboard.stories_per_page = 1
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    app.sidebar.radio[0].set_value("Danh sách tin").run()
    app.selectbox[1].select(2).run()
    app.text_input(key="story_search").set_value("CHAM SOC").run()
    assert not app.exception and app.button
    app.text_input(key="story_search").set_value("no-matching-story").run()
    assert not app.exception and not app.button
