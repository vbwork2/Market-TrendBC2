from pathlib import Path

from streamlit.testing.v1 import AppTest
from test_process import process, seed

from bc02.config import load_config
from bc02.dashboard.app import field_counts, filter_options
from bc02.db.session import engine_for, migrate


def test_nine_pages_filters_and_feedback(tmp_path, monkeypatch) -> None:
    url = f"sqlite:///{tmp_path / 'dashboard_test.db'}"
    migrate(url)
    seed(engine_for(url))
    process(engine_for(url))
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("DEMO_MODE", "true")
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    assert not app.exception
    assert app.header[0].value == "Giới thiệu"
    for page in [
        "Thu thập dữ liệu",
        "Xử lý AI",
        "Kiểm tra xuất bản",
        "Danh sách tin",
        "Báo cáo",
        "Vận hành",
        "Tổng quan kỳ",
    ]:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception
    # Filters live on the page; the sidebar holds navigation only.
    assert len(app.multiselect) == 6
    assert not app.sidebar.multiselect and not app.sidebar.text_input
    assert [tab.label for tab in app.tabs] == ["Kỳ hiện tại", "Xu hướng"]
    # Highlighted stories are compact cards with one-click rating that needs a reviewer name.
    rating = next(button for button in app.button if button.key.startswith("card-"))
    rating.click().run()
    assert any("Nhập tên ở ô Người phản hồi" in item.value for item in app.caption)
    app.text_input(key="overview_reviewer").set_value("reviewer").run()
    rating = next(button for button in app.button if button.key == rating.key)
    rating.click().run()
    assert not app.exception
    assert any(item.value.startswith("Đã ghi nhận:") for item in app.caption)
    app.sidebar.radio[0].set_value("Danh sách tin").run()
    app.text_input(key="reviewer_name").set_value("reviewer").run()
    app.button[0].click().run()
    assert app.success[0].value == "Đã ghi nhận phản hồi."
    app.sidebar.radio[0].set_value("Danh sách tin").run()
    text = " ".join(item.value for item in app.markdown)
    assert "Ngày thu thập" in text and "Số nguồn độc lập" in text
    assert any("Cần kiểm tra:" in item.value for item in app.warning)
    app.sidebar.radio[0].set_value("Vận hành").run()
    assert "Tổng hợp theo luồng thu thập" in [item.value for item in app.subheader]


def test_held_period_shows_notice(tmp_path, monkeypatch) -> None:
    class InvalidLLM:
        def complete(self, *args):
            return '{"summary": "invalid"}'

    url = f"sqlite:///{tmp_path / 'dashboard_held.db'}"
    migrate(url)
    from sqlalchemy.orm import Session

    from bc02.db.models import Article

    seed(engine_for(url))
    process(engine_for(url))
    # A second batch needs a fresh document to exercise a held outcome.
    with Session(engine_for(url)) as session:
        article = session.query(Article).first()
        session.delete(article)
        session.commit()
    process(engine_for(url), llm=InvalidLLM())
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("DEMO_MODE", "true")
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    app.run()
    app.sidebar.radio[0].set_value("Tổng quan kỳ").run()
    assert not app.exception
    assert any("chưa đạt publish gate" in item.value for item in app.warning)


def test_dashboard_opens_without_approval_flag(engine, monkeypatch) -> None:
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    assert not app.exception
    assert not any("chưa được duyệt" in item.value for item in app.error)
    assert app.sidebar.radio


def test_operations_shows_uncertain_delivery_without_calling_transport(engine, monkeypatch):
    from sqlalchemy.orm import Session

    from bc02.db.models import ReportDelivery

    with Session(engine) as session:
        session.add(
            ReportDelivery(
                id="live-2026-11-02",
                week="2026-11-02",
                fixture=False,
                kind="notice",
                stories=0,
                file_name=None,
                transport="outbox",
                status="uncertain",
            )
        )
        session.commit()
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    app.sidebar.radio[0].set_value("Vận hành").run()
    assert not app.exception
    assert any("Cần đối soát giao báo cáo tuần 2026-11-02" in item.value for item in app.warning)
    ledger = next(
        frame.value for frame in app.dataframe if "Trạng thái giao" in frame.value.columns
    )
    assert ledger.iloc[0]["Trạng thái giao"] == "Chưa rõ kết quả, cần đối soát"


def test_every_information_dimension_is_listed_even_without_stories() -> None:
    config = load_config()
    rows = [{"dimension": "dich_vu_moi"}, {"dimension": "dich_vu_moi"}]
    assert filter_options(rows, config, "dimension") == list(config.pipeline.dimension_labels)
    counts = field_counts(rows, config, "dimension")
    labels = config.pipeline.dimension_labels
    assert counts[labels["dich_vu_moi"]] == 2
    assert counts[labels["san_pham_cong_nghe"]] == 0
    assert set(counts) == set(labels.values())
    # Other fields still list only the values that exist.
    assert filter_options([{"country": "KR"}], config, "country") == ["KR"]
