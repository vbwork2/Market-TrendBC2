from pathlib import Path

from streamlit.testing.v1 import AppTest
from test_process import process, seed

from bc02.db.session import engine_for, migrate


def test_nine_pages_filters_and_feedback(tmp_path, monkeypatch) -> None:
    url = f"sqlite:///{tmp_path / 'dashboard_test.db'}"
    migrate(url)
    seed(engine_for(url))
    process(engine_for(url))
    monkeypatch.setenv("BLOCKLIST_APPROVED", "true")
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("DEMO_MODE", "true")
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    assert not app.exception
    assert "đối chiếu nguồn gốc" in app.info[0].value
    assert app.header[0].value == "Luồng E2E"
    for page in [
        "Thu thập dữ liệu",
        "Xử lý AI",
        "Kiểm tra xuất bản",
        "Danh sách tin",
        "Xu hướng",
        "Báo cáo",
        "Vận hành",
        "Tổng quan kỳ",
    ]:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception
    assert len(app.sidebar.multiselect) == 6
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
    monkeypatch.setenv("BLOCKLIST_APPROVED", "true")
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("DEMO_MODE", "true")
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    app.run()
    app.sidebar.radio[0].set_value("Tổng quan kỳ").run()
    assert not app.exception
    assert any("chưa đạt publish gate" in item.value for item in app.warning)


def test_unapproved_dashboard_is_closed(monkeypatch) -> None:
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("BLOCKLIST_APPROVED", "false")
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve()).run()
    assert not app.exception
    assert "chưa được duyệt" in app.error[0].value
