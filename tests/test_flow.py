import json
from datetime import UTC, datetime
from pathlib import Path

from dashboard_helpers import choose_page
from sqlalchemy import event, select
from sqlalchemy.orm import Session
from streamlit.dataframe_util import convert_arrow_bytes_to_pandas_df
from streamlit.testing.v1 import AppTest
from test_process import TEXT, VerifiedLLM, process, seed

from bc02.adapters.clients import FakeLLMClient
from bc02.config import load_config
from bc02.dashboard.data import DatabaseFlowData
from bc02.db.models import CrawlRun, RawDocument
from bc02.pipeline.filtering import run_filtering
from bc02.pipeline.runner import run_fixture

FUNNEL = {
    "live_news": {
        "stream": "newsletter_website",
        "discovered": 10,
        "too_old": 3,
        "off_topic": 5,
        "fetched": 2,
        "new": 1,
        "duplicates": 1,
        "topical_rate": 0.2,
        "error": "",
    }
}


def seed_collection(engine, **kwargs) -> None:
    run_id = seed(engine, **kwargs)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None
        run.metrics = {"sources": FUNNEL}
        session.commit()


def test_flow_data_reports_each_stage(engine) -> None:
    seed_collection(engine)
    data = DatabaseFlowData(engine, load_config())
    collection = data.latest_collection()
    assert collection is not None
    assert (collection.total("discovered"), collection.total("saved")) == (10, 2)
    assert data.raw_inventory().eligible == 0
    run_filtering(engine, load_config())
    inventory = data.raw_inventory()
    assert (inventory.total, inventory.unprocessed, inventory.eligible) == (4, 4, 4)
    assert inventory.by_scope == {pack.domain_id: 4 for pack in load_config().domains}
    assert data.latest_processing() is None
    run_id = process(engine, llm=VerifiedLLM())
    processing = data.latest_processing()
    assert processing is not None and processing.run_id == run_id
    assert all(check.passed for checks in processing.gate.values() for check in checks)
    assert {check.id for check in processing.gate["o_cu"]} == {
        "stories",
        "llm_error_rate",
        "source_streams",
        "link_coverage",
    }
    assert data.raw_inventory().unprocessed == 0
    assert {item.published_run_id for item in data.publications()} == {run_id}


def test_held_scope_explains_failed_checks(engine) -> None:
    seed(engine, streams={"live_news": "newsletter_website"})
    process(engine, llm=VerifiedLLM())
    processing = DatabaseFlowData(engine, load_config()).latest_processing()
    assert processing is not None and processing.status == "held"
    streams = next(check for check in processing.gate["o_cu"] if check.id == "source_streams")
    assert (streams.value, streams.passed) == (1, False)


def test_publication_filter_shows_checks_and_effective_period_for_selected_run(
    engine, monkeypatch
) -> None:
    with Session(engine) as session:
        for run_id, day, streams, fixture, executed_hour in [
            ("earliest", 2, 3, False, 5),
            ("held", 3, 1, False, 5),
            ("latest-first", 4, 3, False, 5),
            ("latest", 4, 4, False, 6),
            ("fixture", 5, 4, True, 5),
        ]:
            passed = streams >= 3
            started = datetime(2026, 11, day, 5, tzinfo=UTC)
            check = {
                "id": "source_streams",
                "label": "Số luồng nguồn",
                "value": streams,
                "threshold": ">= 3",
                "passed": passed,
            }
            session.add(
                CrawlRun(
                    id=run_id,
                    started_at=started,
                    status="published" if passed else "held",
                    fixture=fixture,
                    metrics={
                        "executed_at": started.replace(hour=executed_hour).isoformat(),
                        "gate": {"o_cu": [check]},
                        "publication": {"o_cu": passed},
                    },
                )
            )
        session.commit()

    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    choose_page(app, "Kiểm tra xuất bản")
    picker = app.selectbox(key="publication_period")
    assert picker.options == [
        "Kỳ 04/11/2026 12:00:00 · Bản 2",
        "Kỳ 04/11/2026 12:00:00 · Bản 1",
        "Kỳ 03/11/2026 12:00:00",
        "Kỳ 02/11/2026 12:00:00",
    ]
    assert picker.value == "latest"
    assert app.dataframe[0].value["Giá trị"].tolist() == ["4"]
    assert any("Kỳ 04/11/2026 12:00:00 · Bản 2" in item.value for item in app.markdown)

    picker.set_value("held").run()
    assert not app.exception
    assert app.dataframe[0].value["Giá trị"].tolist() == ["1"]
    assert any("giữ kỳ cũ" in item.value for item in app.markdown)
    assert any("Kỳ 02/11/2026 12:00:00" in item.value for item in app.markdown)
    assert all("Kỳ 04/11/2026 12:00:00" not in item.value for item in app.markdown)

    app.selectbox(key="publication_period").set_value("earliest").run()
    assert not app.exception
    assert app.dataframe[0].value["Giá trị"].tolist() == ["3"]
    assert any("· xuất bản" in item.value for item in app.markdown)


def test_fixture_runs_do_not_count_as_live_publication(engine) -> None:
    run_fixture(engine, load_config())
    seed(engine)
    live = process(engine, llm=VerifiedLLM())
    data = DatabaseFlowData(engine, load_config())
    assert {item.published_run_id for item in data.publications()} == {live}
    processing = data.latest_processing()
    assert processing is not None and processing.run_id == live


def test_readiness_reports_secret_presence_only(engine, monkeypatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "secret-key-value")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    readiness = {item.id: item for item in DatabaseFlowData(engine, load_config()).readiness()}
    assert readiness["llm"].ready and "blocklist" not in readiness
    assert all("secret-key-value" not in item.detail for item in readiness.values())


def test_flow_page_shows_collected_metadata_without_raw_text(
    engine,
    monkeypatch,
    legacy_dashboard,
) -> None:
    seed_collection(engine)
    process(engine, llm=FakeLLMClient())
    with Session(engine) as session:
        session.get(CrawlRun, "collect-1").started_at = datetime(2026, 11, 9, 0, 22, 8, tzinfo=UTC)
        for raw, published in zip(
            session.scalars(select(RawDocument).order_by(RawDocument.id)),
            ["2026-10-31", "2026-11-08T19:46:00+00:00", "[Chưa có thông tin]", "2026-10-20"],
            strict=True,
        ):
            raw.details = {**raw.details, "published": published}
            raw.last_seen_at = datetime(2026, 11, 9, 0, 22, 56, tzinfo=UTC)
        session.commit()
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    monkeypatch.setenv("DEMO_MODE", "true")
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    app.query_params["page"] = "Giới thiệu"
    app.run()
    assert not app.exception
    assert app.header[0].value == "Giới thiệu"
    choose_page(app, "Kho bài đã cào")
    app.radio(key="hub_view").set_value("Bảng dữ liệu").run()
    app.selectbox(key="hub_sort").set_value("published").run()
    assert not app.exception
    texts = [
        str(element.value)
        for kind in ("markdown", "caption", "info", "warning", "success", "metric")
        for element in app.get(kind)
    ]
    texts += [element.value.to_string() for element in app.dataframe]
    rendered = "\n".join(texts)
    assert "Tin thật" in rendered and TEXT.split("\n")[0] not in rendered
    table = next(element for element in app.dataframe if "Gặp gần nhất" in element.value)
    row = table.value.iloc[0]
    assert row["Ngày đăng"].strftime("%d/%m/%Y %H:%M:%S") == "09/11/2026 02:46:00"
    labels = convert_arrow_bytes_to_pandas_df(table.proto.arrow_data.styler.display_values)
    assert labels["Ngày đăng"].tolist() == [
        "09/11/2026 02:46:00",
        "31/10/2026",
        "20/10/2026",
        "[Chưa có thông tin]",
    ]
    columns = json.loads(table.proto.columns)
    for column, expected in [
        ("Thu thập", "09/11/2026 07:22:08"),
        ("Gặp gần nhất", "09/11/2026 07:22:56"),
    ]:
        assert row[column].strftime("%d/%m/%Y %H:%M:%S") == expected
        assert columns[column]["type_config"]["format"] == "DD/MM/YYYY HH:mm:ss"
    choose_page(app, "Kiểm tra xuất bản")
    rendered = "\n".join(str(element.value) for element in app.markdown)
    assert "giữ kỳ cũ" in rendered


def test_collected_preview_excludes_fixtures_and_does_not_select_text(engine) -> None:
    run_fixture(engine, load_config())
    seed_collection(engine)
    config = load_config()
    config.pipeline.dashboard.collected_preview_rows = 2
    data = DatabaseFlowData(engine, config)
    with Session(engine) as session:
        newest_id = data.collected_documents(preview=False)[-1].id
        newest = session.get(RawDocument, newest_id)
        assert newest is not None
        newest.details = {**newest.details, "published": datetime.now(UTC).isoformat()}
        session.commit()
    statements = []

    def record(connection, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    docs = data.collected_documents()
    assert all(doc.id != newest_id for doc in docs)
    assert data.collected_documents(newest_published=True)[0].id == newest_id
    inventory = data.raw_inventory()
    assert len(docs) == 2 and inventory.total == 4
    assert all(doc.title == "Tin thật" and not doc.processed for doc in docs)
    assert not any("raw_documents.text" in statement for statement in statements)


def test_processing_page_lists_held_reasons_without_changing_gate(engine, monkeypatch) -> None:
    seed_collection(engine)
    process(engine, llm=FakeLLMClient())
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    monkeypatch.setenv("DEMO_MODE", "true")
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    choose_page(app, "Xử lý AI")
    assert not app.exception
    tables = [element.value.to_string() for element in app.dataframe]
    assert any("Kiểm tra cục bộ" in table for table in tables)
    assert any("Gate vẫn tính mọi tin bị giữ" in str(item.value) for item in app.caption)
