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
    run_dashboard_collection,
)
from bc02.db.models import CrawlRun, RawDocument
from bc02.pipeline.collect import run_collection


def test_demo_button_runs_offline_and_preserves_result_on_rerun(engine, monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("BLOCKLIST_APPROVED", "false")
    # Even a host configured for paid providers must run this button with fake clients.
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("EMBEDDING_PROVIDER", "bge_m3")
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    app.run()
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(CrawlRun)) == 0
    app.button(key="start_collection").click().run()
    assert not app.exception
    assert app.status[0].state == "complete"
    assert app.get("progress")[0].value == 100
    assert "4/4" in app.get("progress")[0].proto.text
    assert "Đã hoàn tất lượt thu thập" in app.success[0].value
    with Session(engine) as session:
        run = session.scalars(select(CrawlRun)).one()
        assert run.fixture and run.status == "published"
        assert run.config["runtime"]["llm_client"] == "FakeLLMClient"
        assert session.scalar(select(func.count()).select_from(RawDocument)) == 4
    app.run()
    assert not app.exception and app.success
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(CrawlRun)) == 1
    app.button(key="start_collection").click().run()
    assert not app.exception
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(RawDocument)) == 4
        latest = session.scalars(select(CrawlRun).order_by(CrawlRun.started_at.desc())).first()
        assert latest.metrics["duplicates"] == 4


@pytest.mark.parametrize("case", ["blocklist", "sources", "contact", "missing_file"])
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
    elif case == "contact":
        monkeypatch.setenv("CONTACT_EMAIL", "developer@example.invalid")
    else:
        root = tmp_path

    def forbidden(*args, **kwargs):
        pytest.fail("A blocked action must not create an HTTP client")

    monkeypatch.setattr(httpx, "Client", forbidden)
    assert collection_blocker(config, False, root)
    with pytest.raises(PermissionError):
        run_dashboard_collection(engine, config, False, root=root)
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(CrawlRun)) == 0


def test_missing_blocklist_disables_demo_button(engine, monkeypatch) -> None:
    import bc02.dashboard.collection as controls

    def missing(*args, **kwargs):
        raise FileNotFoundError("missing blocklist")

    monkeypatch.setattr(controls, "Blocklist", missing)
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    monkeypatch.setenv("DEMO_MODE", "true")
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    assert not app.exception
    assert app.button(key="start_collection").disabled
    assert any("Không đọc được blocklist" in warning.value for warning in app.warning)
    with pytest.raises(PermissionError):
        run_dashboard_collection(engine, load_config(), True)


def test_parallel_collection_is_rejected_and_lock_recovers_after_error(engine, monkeypatch) -> None:
    lock = collection_lock(engine.url.render_as_string(hide_password=False))
    with lock, pytest.raises(PermissionError, match="lượt thu thập khác"):
        run_dashboard_collection(engine, load_config(), True)

    def fail(event):
        raise RuntimeError("failed callback")

    with pytest.raises(RuntimeError, match="failed callback"):
        run_dashboard_collection(engine, load_config(), True, on_progress=fail)
    assert not lock.locked()
    run_dashboard_collection(engine, load_config(), True)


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
    monkeypatch.setenv("CONTACT_EMAIL", "operator@unit.invalid")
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
    run_id = run_dashboard_collection(engine, config, False, events.append, root)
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
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setattr(controls, "run_dashboard_collection", fail)
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    app.run().button(key="start_collection").click().run()
    assert not app.exception and app.status[0].state == "error"
    assert "Kiểm tra nhật ký" in app.error[0].value
    assert "private-document" not in app.error[0].value
