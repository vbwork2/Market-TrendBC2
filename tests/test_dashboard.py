from pathlib import Path

from streamlit.testing.v1 import AppTest

from bc02.config import load_config
from bc02.db.session import engine_for, migrate
from bc02.pipeline.runner import run_fixture


def test_four_pages_filters_and_feedback(tmp_path, monkeypatch) -> None:
    url = f"sqlite:///{tmp_path / 'dashboard_test.db'}"
    migrate(url)
    run_fixture(engine_for(url), load_config())
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("DEMO_MODE", "true")
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30).run()
    assert not app.exception
    assert "đối chiếu nguồn gốc" in app.info[0].value
    assert app.header[0].value == "Luồng E2E"
    for page in ["Danh sách tin", "Xu hướng", "Vận hành", "Tổng quan kỳ"]:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception
    assert len(app.sidebar.multiselect) == 6
    app.button[0].click().run()
    assert app.success[0].value == "Đã ghi nhận phản hồi."


def test_unapproved_dashboard_is_closed(monkeypatch) -> None:
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("BLOCKLIST_APPROVED", "false")
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve()).run()
    assert not app.exception
    assert "chưa được duyệt" in app.error[0].value
