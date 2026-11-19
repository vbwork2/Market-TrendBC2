"""The input hub filters the complete live inventory without exposing raw articles."""

from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dashboard_helpers import active_view
from sqlalchemy import event, select
from sqlalchemy.orm import Session
from streamlit.dataframe_util import convert_arrow_bytes_to_pandas_df
from streamlit.testing.v1 import AppTest
from test_process import TEXT, seed

from bc02.config import load_config
from bc02.dashboard.data import CollectedDocument, DatabaseFlowData
from bc02.dashboard.hub import HubFilters, filter_documents
from bc02.dashboard.time_display import display_time
from bc02.db.models import CrawlRun, RawDocument
from bc02.pipeline.runner import run_fixture


def test_display_time_preserves_date_only_and_missing_values():
    timezone = "Asia/Ho_Chi_Minh"
    assert display_time("2026-11-08T17:00:23+09:00", timezone) == "08/11/2026 15:00:23"
    assert display_time("2026-11-09", timezone) == "09/11/2026"
    assert display_time("[Chưa có thông tin]", timezone) == "[Chưa có thông tin]"


def test_hub_reads_beyond_preview_and_excludes_fixture_text(engine):
    run_fixture(engine, load_config())
    seed(engine)
    config = load_config()
    config.pipeline.dashboard.collected_preview_rows = 1
    statements = []
    event.listen(engine, "before_cursor_execute", lambda *args: statements.append(args[2]))
    data = DatabaseFlowData(engine, config)
    assert len(data.collected_documents()) == 1
    docs = data.collected_documents(preview=False)
    assert len(docs) == 4
    assert {doc.source_id for doc in docs} == {
        "live_news",
        "live_web",
        "live_search",
        "live_community",
    }
    assert not any("raw_documents.text" in sql for sql in statements)


def test_hub_combines_filters_and_uses_local_dates():
    moment = datetime(2026, 11, 4, 18, tzinfo=UTC)
    doc = CollectedDocument(
        "Dịch vụ mới",
        "https://example.invalid/news",
        "Nguồn Việt",
        "2026-11-04",
        moment,
        moment,
        "vi",
        ("o_cu",),
        False,
        "review",
        source_id="s1",
        stream="web_crawl",
        region="VN",
        relevant_scopes=("o_cu",),
    )
    filters = HubFilters(
        query="DỊCH nguồn",
        sources=("s1",),
        languages=("vi",),
        streams=("web_crawl",),
        regions=("VN",),
        scopes=("o_cu",),
        statuses=("review",),
        processing="pending",
        dates=(date(2026, 11, 5), date(2026, 11, 5)),
    )
    assert filter_documents([doc], filters, "Asia/Bangkok") == [doc]
    for field, value in [
        ("query", "missing"),
        ("sources", ("s2",)),
        ("languages", ("en",)),
        ("streams", ("search_engine",)),
        ("regions", ("KR",)),
        ("scopes", ("cham_soc_sau_sinh",)),
        ("statuses", ("candidate",)),
        ("processing", "processed"),
        ("dates", (date(2026, 11, 6),)),
        ("dates", (date(2026, 11, 3), date(2026, 11, 4))),
    ]:
        assert filter_documents([doc], replace(filters, **{field: value}), "Asia/Bangkok") == []
    # Outdated assessments use only discovery hints and remain visibly unassessed.
    unassessed = replace(doc, filter_status="unassessed", relevant_scopes=())
    assert filter_documents([unassessed], HubFilters(scopes=("o_cu",)), "Asia/Bangkok")


def open_hub(engine, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    app.query_params["page"] = "Kho bài đã cào"
    return app.run()


def test_hub_pagination_filters_reset_and_never_runs_jobs(engine, monkeypatch):
    import bc02.config as configuration

    config = load_config()
    seed(engine)
    # Date-only values are interpreted in the dashboard timezone.
    today = datetime.now(ZoneInfo(config.pipeline.timezone)).date()
    with Session(engine) as session:
        newest = session.scalar(select(RawDocument).order_by(RawDocument.id.desc()))
        assert newest is not None
        newest.details = {**newest.details, "published": today.isoformat()}
        session.commit()
    config.pipeline.dashboard.stories_per_page = 1
    config.pipeline.dashboard.collected_preview_rows = 2
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    app = open_hub(engine, monkeypatch)
    assert not app.exception
    assert active_view(app) == "Kho bài đã cào"
    assert app.metric[0].value == "4"
    assert app.multiselect(key="hub_statuses").value == []
    assert any(
        "Hello Bacsi" in option and "0 bài" in option
        for option in app.multiselect(key="hub_sources").options
    )
    assert len(app.get("link_button")) == 1
    app.selectbox(key="hub_page").set_value(3).run()
    app.multiselect(key="hub_sources").set_value(["live_news"]).run()
    assert not app.exception and app.selectbox(key="hub_page").value == 1
    assert app.subheader[-1].value == "1 bài khớp / 4 bài trong kho"
    app.text_input(key="hub_query").set_value("no matches").run()
    assert not app.exception and not app.get("link_button")
    app.button(key="reset_hub_filters").click().run()
    assert not app.exception and app.text_input(key="hub_query").value == ""
    assert app.multiselect(key="hub_sources").value == []
    app.radio(key="hub_view").set_value("Bảng dữ liệu").run()
    assert not app.exception and len(app.dataframe[0].value) == 1
    app.selectbox(key="hub_sort").set_value("published").run()
    assert not app.exception and app.selectbox(key="hub_page").value == 1
    labels = convert_arrow_bytes_to_pandas_df(
        app.dataframe[0].proto.arrow_data.styler.display_values
    )
    assert labels["Ngày đăng"].tolist() == [today.strftime("%d/%m/%Y")]
    rendered = "\n".join(table.value.to_string() for table in app.dataframe)
    assert TEXT.split("\n")[0] not in rendered
    with Session(engine) as session:
        assert len(list(session.scalars(select(CrawlRun)))) == 1


def test_hub_escapes_titles_and_handles_empty_inventory(engine, monkeypatch):
    app = open_hub(engine, monkeypatch)
    assert not app.exception and app.metric[0].value == "0"
    seed(engine)
    with Session(engine) as session:
        doc = session.scalar(select(RawDocument))
        doc.details = {**doc.details, "title": '<script>alert("title")</script>'}
        session.commit()
    app.run().text_input(key="hub_query").set_value("alert").run()
    assert not app.exception
    html = "\n".join(item.proto.body for item in app.get("html"))
    assert "&lt;script&gt;" in html and '<script>alert("title")</script>' not in html
