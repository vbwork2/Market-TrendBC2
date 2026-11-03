from pathlib import Path

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from streamlit.testing.v1 import AppTest
from test_collect import handler, setup

from bc02.config import load_config
from bc02.dashboard.collection import (
    collection_blocker,
    collection_lock,
    processing_blocker,
    run_dashboard_collection,
    run_dashboard_processing,
)
from bc02.db.models import CrawlRun, RawDocument
from bc02.pipeline.collect import run_collection


def test_demo_flag_cannot_enable_fixtures_or_bypass_approval(engine, monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("BLOCKLIST_APPROVED", "false")
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    app.run()
    assert not app.exception
    assert "chưa được duyệt" in app.error[0].value
    assert not app.button
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(CrawlRun)) == 0


@pytest.mark.parametrize("case", ["blocklist", "sources", "missing_file", "disabled"])
def test_live_controls_fail_closed_before_network(engine, monkeypatch, tmp_path, case) -> None:
    config = load_config()
    config.sources.review_status = "approved"
    monkeypatch.setenv("BLOCKLIST_APPROVED", "true")
    monkeypatch.setenv("CONTACT_EMAIL", "operator@unit.invalid")
    root = Path("config")
    if case == "blocklist":
        monkeypatch.setenv("BLOCKLIST_APPROVED", "false")
    elif case == "sources":
        config.sources.review_status = "pending"
    elif case == "disabled":
        for source in config.sources.sources:
            source.enabled = False
    else:
        root = tmp_path

    def forbidden(*args, **kwargs):
        pytest.fail("A blocked action must not create an HTTP client")

    monkeypatch.setattr(httpx, "Client", forbidden)
    assert collection_blocker(config, root)
    with pytest.raises(PermissionError):
        run_dashboard_collection(engine, config, root=root)
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(CrawlRun)) == 0


def test_missing_blocklist_disables_live_button(engine, monkeypatch) -> None:
    import bc02.dashboard.collection as controls

    def missing(*args, **kwargs):
        raise FileNotFoundError("missing blocklist")

    monkeypatch.setattr(controls, "Blocklist", missing)
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    monkeypatch.setenv("BLOCKLIST_APPROVED", "true")
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    app.sidebar.radio[0].set_value("Thu thập dữ liệu").run()
    assert not app.exception
    assert app.button(key="start_collection").disabled
    assert any("Không đọc được blocklist" in warning.value for warning in app.warning)
    with pytest.raises(PermissionError):
        run_dashboard_collection(engine, load_config())


def test_parallel_collection_is_rejected_and_lock_recovers_after_error(engine, monkeypatch) -> None:
    import bc02.dashboard.collection as controls

    monkeypatch.setenv("BLOCKLIST_APPROVED", "true")
    monkeypatch.setenv("CONTACT_EMAIL", "operator@unit.invalid")
    lock = collection_lock(engine.url.render_as_string(hide_password=False))
    with lock, pytest.raises(PermissionError, match="lượt thu thập khác"):
        run_dashboard_collection(engine, load_config())

    def fail(*args, **kwargs):
        raise RuntimeError("failed callback")

    monkeypatch.setattr(controls, "run_collection", fail)
    with pytest.raises(RuntimeError, match="failed callback"):
        run_dashboard_collection(engine, load_config())
    assert not lock.locked()


def test_progress_reports_live_events_and_source_errors(engine, tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("CONTACT_EMAIL", "operator@unit.invalid")
    root = setup(tmp_path)
    events = []
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        run_id = run_collection(
            engine,
            load_config(root),
            http,
            root,
            tmp_path / "out",
            sleep=lambda _: None,
            on_progress=events.append,
        )
    assert {event.phase for event in events} == {
        "discovering",
        "fetching",
        "source_complete",
        "complete",
    }
    completed = next(event for event in events if event.phase == "source_complete")
    assert (completed.total, completed.completed, completed.discovered) == (1, 1, 4)
    assert (completed.fetched, completed.saved, completed.failed) == (1, 1, 3)
    assert events[-1].phase == "complete"
    assert (tmp_path / "out" / f"{run_id}.jsonl").exists()


def test_live_button_service_collects_without_processing(engine, tmp_path, monkeypatch) -> None:
    import bc02.dashboard.collection as controls

    monkeypatch.setenv("BLOCKLIST_APPROVED", "true")
    monkeypatch.delenv("CONTACT_EMAIL", raising=False)
    root = setup(tmp_path)
    config = load_config(root)
    config.sources.review_status = "approved"
    client = httpx.Client(transport=httpx.MockTransport(handler))
    monkeypatch.setattr(controls.httpx, "Client", lambda **kwargs: client)
    original = run_collection

    def offline(*args, **kwargs):
        return original(*args, **kwargs, output_dir=tmp_path / "out", sleep=lambda _: None)

    monkeypatch.setattr(controls, "run_collection", offline)
    events = []
    run_id = run_dashboard_collection(engine, config, events.append, root)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert not run.fixture and run.status == "collected"
        assert "publication" not in run.metrics
    assert events[-1].phase == "complete"


def test_button_error_is_visible_without_exposing_exception(engine, monkeypatch) -> None:
    import bc02.dashboard.collection as controls

    def fail(*args, **kwargs):
        raise RuntimeError("private-document-text-and-api-key")

    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    monkeypatch.setenv("BLOCKLIST_APPROVED", "true")
    monkeypatch.setenv("CONTACT_EMAIL", "operator@unit.invalid")
    monkeypatch.setattr(controls, "run_dashboard_collection", fail)
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    app.run().sidebar.radio[0].set_value("Thu thập dữ liệu").run()
    app.button(key="start_collection").click().run()
    assert not app.exception and app.status[0].state == "error"
    assert "Kiểm tra nhật ký" in app.error[0].value
    assert "private-document" not in app.error[0].value


def test_live_button_keeps_result_and_displays_collected_metadata(engine, tmp_path, monkeypatch):
    import bc02.config as configuration
    import bc02.dashboard.collection as controls

    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    monkeypatch.setenv("BLOCKLIST_APPROVED", "true")
    monkeypatch.setenv("CONTACT_EMAIL", "operator@unit.invalid")
    monkeypatch.setenv("DEMO_MODE", "true")
    root = setup(tmp_path)
    config = load_config(root)
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    http = httpx.Client(transport=httpx.MockTransport(handler))
    monkeypatch.setattr(controls.httpx, "Client", lambda **kwargs: http)
    original = run_collection

    def offline(*args, **kwargs):
        kwargs["root"] = root
        return original(*args, **kwargs, output_dir=tmp_path / "out", sleep=lambda _: None)

    monkeypatch.setattr(controls, "run_collection", offline)
    # Only the HTTP transport is replaced; the dashboard uses the real collection pipeline.
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    app.run().sidebar.radio[0].set_value("Thu thập dữ liệu").run()
    app.button(key="start_collection").click().run()
    assert not app.exception and app.status[0].state == "complete"
    assert app.get("progress")[0].value == 100
    tables = "\n".join(table.value.to_string() for table in app.dataframe)
    assert "Chăm sóc sau sinh" in tables and "https://news.example.invalid/ok" in tables
    assert "Chờ xử lý AI" in tables
    app.run()
    assert not app.exception and app.success
    with Session(engine) as session:
        runs = list(session.scalars(select(CrawlRun)))
        assert len(runs) == 1 and not runs[0].fixture
        assert session.scalar(select(func.count()).select_from(RawDocument)) == 1


@pytest.mark.parametrize("case", ["blocklist", "llm", "key", "embedding", "price", "file"])
def test_processing_rejects_missing_real_configuration(engine, monkeypatch, tmp_path, case):
    monkeypatch.setenv("BLOCKLIST_APPROVED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "private-key")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    monkeypatch.setenv("OPENAI_INPUT_USD_PER_MILLION", "1")
    monkeypatch.setenv("OPENAI_OUTPUT_USD_PER_MILLION", "2")
    monkeypatch.setenv("EMBEDDING_PROVIDER", "bge_m3")
    monkeypatch.setenv("BGE_M3_URL", "http://127.0.0.1:8080")
    root = Path("config")
    if case == "blocklist":
        monkeypatch.setenv("BLOCKLIST_APPROVED", "false")
    elif case == "llm":
        monkeypatch.setenv("LLM_PROVIDER", "fake")
    elif case == "key":
        monkeypatch.delenv("OPENAI_API_KEY")
    elif case == "embedding":
        monkeypatch.setenv("EMBEDDING_PROVIDER", "fake")
    elif case == "price":
        monkeypatch.setenv("OPENAI_INPUT_USD_PER_MILLION", "0")
    else:
        root = tmp_path
    reason = processing_blocker(load_config(), root)
    assert reason and "private-key" not in reason
    with pytest.raises(PermissionError):
        run_dashboard_processing(engine, load_config(), root)
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(CrawlRun)) == 0
