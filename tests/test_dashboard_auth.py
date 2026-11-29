"""Authentication checks for the two fixed dashboard accounts."""

import json
import sys
from contextlib import nullcontext
from pathlib import Path

import pytest
from sqlalchemy import insert
from sqlalchemy.exc import IntegrityError
from streamlit.components.v2.bidi_component.main import _make_trigger_id
from streamlit.proto.WidgetStates_pb2 import WidgetStates
from streamlit.testing.v1 import AppTest

from bc02.assistant.profile import Profile, load, save
from bc02.chat.commands import Action, apply, propose_report_subscription
from bc02.config import load_config
from bc02.dashboard import auth
from bc02.dashboard.auth import HASH_ITERATIONS, hash_password, verify_password
from bc02.dashboard.profile import workspace_follows
from bc02.db.models import DashboardAccount

REAL_REQUIRE_LOGIN = auth.require_login
REAL_LOGOUT = auth.logout
REAL_AUTHENTICATED_USER = auth.authenticated_user


class FakeStreamlit:
    def __init__(self, account: str | None = None, password: str = "", submitted: bool = False):
        self.account = account
        self.password = password
        self.submitted = submitted
        self.session_state: dict[str, str | None] = {}
        self.query_params: dict[str, str] = {}
        self.errors: list[str] = []

    def container(self, **_kwargs):
        return nullcontext()

    def form(self, *_args, **_kwargs):
        return nullcontext()

    def html(self, *_args, **_kwargs):
        return None

    def title(self, *_args, **_kwargs):
        return None

    def caption(self, *_args, **_kwargs):
        return None

    def error(self, message: str):
        self.errors.append(message)

    def selectbox(self, *_args, **_kwargs):
        return self.account

    def text_input(self, *_args, **_kwargs):
        return self.password

    def form_submit_button(self, *_args, on_click, args, **_kwargs):
        if self.submitted:
            self.session_state["login-account"] = self.account
            self.session_state["login-password"] = self.password
            on_click(*args)


def test_password_hash_is_salted_and_rejects_invalid_values() -> None:
    assert auth.ACCOUNTS == ("admin", "demo")
    first = hash_password("correct horse", salt=b"a" * 16)
    second = hash_password("correct horse", salt=b"b" * 16)
    assert first != second
    assert first.startswith(f"pbkdf2_sha256:{HASH_ITERATIONS}:")
    assert verify_password("correct horse", first)
    assert not verify_password("wrong", first)
    assert not verify_password("correct horse", "invalid")


def test_login_accepts_database_credentials_only(engine, monkeypatch) -> None:
    auth.save_password_hashes(engine, {"admin": hash_password("admin-secret")})
    monkeypatch.setenv("BC02_ADMIN_PASSWORD_HASH", hash_password("legacy-secret"))
    fake = FakeStreamlit("admin", "wrong", True)
    monkeypatch.setattr(auth, "st", fake)
    monkeypatch.setattr(auth, "authenticated_user", REAL_AUTHENTICATED_USER)
    assert REAL_REQUIRE_LOGIN(lambda: engine) == ""
    assert fake.errors == ["Tài khoản hoặc mật khẩu không đúng."]
    fake.password = "legacy-secret"
    assert REAL_REQUIRE_LOGIN(lambda: engine) == ""
    fake.password = "admin-secret"
    REAL_REQUIRE_LOGIN(lambda: engine)
    assert REAL_REQUIRE_LOGIN(lambda: engine) == "admin"
    assert fake.session_state["login-password"] == ""


def test_login_fails_closed_when_a_password_hash_is_missing(engine, monkeypatch) -> None:
    monkeypatch.setenv("BC02_DEMO_PASSWORD_HASH", hash_password("demo-secret"))
    fake = FakeStreamlit("demo", "demo-secret", True)
    monkeypatch.setattr(auth, "st", fake)
    monkeypatch.setattr(auth, "authenticated_user", REAL_AUTHENTICATED_USER)
    assert REAL_REQUIRE_LOGIN(lambda: engine) == ""
    assert fake.errors == ["Tài khoản hoặc mật khẩu không đúng."]


def test_import_is_atomic_and_does_not_overwrite_existing_credentials(engine, monkeypatch) -> None:
    admin_hash = hash_password("admin-secret")
    demo_hash = hash_password("demo-secret")
    monkeypatch.setenv("DATABASE_URL", engine.url.render_as_string(hide_password=False))
    monkeypatch.setattr(auth, "load_environment", lambda: None)
    monkeypatch.setattr(sys, "argv", ["auth", "import-env"])
    monkeypatch.setenv("BC02_ADMIN_PASSWORD_HASH", admin_hash)
    monkeypatch.setenv("BC02_DEMO_PASSWORD_HASH", "invalid")
    with pytest.raises(SystemExit, match="invalid dashboard credential for demo"):
        auth.main()
    assert auth.read_password_hash(engine, "admin") == ""
    monkeypatch.setenv("BC02_DEMO_PASSWORD_HASH", demo_hash)
    auth.main()
    monkeypatch.setattr(sys, "argv", ["auth", "set-password", "admin"])
    monkeypatch.setattr(auth.getpass, "getpass", lambda _: "new-admin-secret")
    auth.main()
    monkeypatch.setattr(sys, "argv", ["auth", "import-env"])
    auth.main()
    assert verify_password("new-admin-secret", auth.read_password_hash(engine, "admin"))
    assert auth.read_password_hash(engine, "demo") == demo_hash

    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(
            insert(DashboardAccount).values(user_name="guest", password_hash=admin_hash)
        )


def test_logout_clears_account_state(monkeypatch) -> None:
    fake = FakeStreamlit()
    fake.session_state.update(authenticated_user="demo", chat_user="demo", account_name="Demo")
    fake.query_params["page"] = "Hồ sơ"
    monkeypatch.setattr(auth, "st", fake)
    REAL_LOGOUT()
    assert fake.session_state == {}
    assert fake.query_params == {}


def test_demo_cannot_confirm_shared_changes_from_chat(engine) -> None:
    config = load_config()
    save(engine, "demo", Profile())
    assert propose_report_subscription(engine, config, "demo", "Đăng ký báo cáo")[0] == []
    for action in (
        Action("subscribe_report", "report", "operations", "Operations"),
        Action("unsubscribe_report", "report", "", "Operations"),
        Action("register", "entity", "Test brand", "Test brand", "Việt Nam", category="brand"),
    ):
        saved, message = apply(engine, config, "demo", action)
        assert not saved and "quản trị" in message
    assert load(engine, "demo") == Profile()


def test_dashboard_logout_switch_and_delete_only_signed_in_profile(engine, monkeypatch, tmp_path):
    from bc02 import config as configuration

    config = load_config()
    config.pipeline.dashboard.topic_workspace = True
    config.pipeline.dashboard.personal_assistant = True
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.sqlite"
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    monkeypatch.delenv("BC02_FIXTURE_DEMO", raising=False)
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    auth.save_password_hashes(
        engine, {"admin": hash_password("admin-secret"), "demo": hash_password("demo-secret")}
    )
    admin = Profile(display_name="Admin fixture")
    save(engine, "admin", admin)
    save(engine, "demo", Profile(display_name="Demo fixture"))
    follows = workspace_follows(config, str(engine.url))
    follows.for_profile("admin").toggle("admin-topic", True)
    follows.for_profile("demo").toggle("demo-topic", True)
    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    app.run()
    assert not app.exception and not app.get("bidi_component")
    assert not app.selectbox and any(
        'class="entry-page"' in element.proto.body for element in app.get("html")
    )

    app.query_params["layout"] = "native"
    app.run()
    assert not app.exception and app.title[0].value == "Đăng nhập"
    app.query_params.clear()

    app.query_params["page"] = "Hồ sơ"
    app.run()
    assert not app.exception and app.title[0].value == "Đăng nhập"
    assert not app.get("bidi_component")
    assert app.selectbox(key="login-account").options == ["admin", "demo"]

    app.selectbox(key="login-account").select("admin")
    app.text_input(key="login-password").set_value("wrong")
    app.button(key="login-submit").click().run()
    assert app.error[0].value == "Tài khoản hoặc mật khẩu không đúng."
    assert app.selectbox(key="login-account").value == "admin"
    assert not app.text_input(key="login-password").value
    assert "authenticated_user" not in app.session_state

    app.text_input(key="login-password").set_value("admin-secret")
    app.button(key="login-submit").click().run()
    assert not app.exception and app.session_state["authenticated_user"] == "admin"
    assert not any(button.label in {"Tạo hồ sơ", "Chuyển hồ sơ"} for button in app.button)
    assert json.loads(app.get("bidi_component")[0].proto.json)["admin"]
    app.session_state["brief_note"] = "Admin-only draft"
    app.button(key="account-logout").click().run()
    assert not app.exception and not app.selectbox
    assert any('class="entry-page"' in element.proto.body for element in app.get("html"))
    assert "brief_note" not in app.session_state
    assert "authenticated_user" not in app.session_state
    assert not app.query_params

    app.query_params["page"] = "Vận hành"
    app.query_params["view"] = "login"
    app.run()
    app.selectbox(key="login-account").select("demo")
    app.text_input(key="login-password").set_value("demo-secret")
    app.button(key="login-submit").click().run()
    assert not app.exception and app.session_state["authenticated_user"] == "demo"
    assert "view" not in app.query_params
    assert app.session_state["sidebar_page"] != "Vận hành"
    component = app.get("bidi_component")[0]
    payload = json.loads(component.proto.json)
    assert payload["accountName"] == "Demo fixture"
    assert payload["admin"] == [] and payload["streams"] == {}
    assert "quan-tri" not in payload["nativeRoutes"]

    widgets = WidgetStates()
    widgets.widgets.add(
        id=_make_trigger_id(component.proto.id, "events"),
        json_trigger_value=json.dumps([{"event": "open_view", "value": {"page": "Xử lý AI"}}]),
    )
    app._run(widgets)
    assert not app.exception and app.session_state["sidebar_page"] != "Xử lý AI"

    app.query_params["page"] = "Hồ sơ"
    app.run()
    assert json.loads(app.get("bidi_component")[0].proto.json)["theme"] == "light"
    assert app.segmented_control(key="workspace-theme-picker").value == "light"
    for mode in ("dark", "light", "auto"):
        app.segmented_control(key="workspace-theme-picker").set_value(mode).run()
        assert not app.exception and app.session_state["authenticated_user"] == "demo"
        assert json.loads(app.get("bidi_component")[0].proto.json)["theme"] == mode
    app.segmented_control(key="mine-section-Hồ sơ").set_value("Cập nhật").run()
    assert "workspace-theme-picker" not in {widget.key for widget in app.segmented_control}
    app.segmented_control(key="mine-section-Hồ sơ").set_value("Thông tin cá nhân").run()
    assert app.segmented_control(key="workspace-theme-picker").value == "auto"
    assert app.button(key="profile-delete").disabled
    app.checkbox(key="profile-delete-confirm").check().run()
    app.button(key="profile-delete").click().run()
    assert not app.exception and app.session_state["authenticated_user"] == "demo"
    assert load(engine, "demo") == Profile() and load(engine, "admin") == admin
    assert follows.for_profile("demo").read() == (set(), set())
    assert follows.for_profile("admin").read()[0] == {"admin-topic"}
    app.button(key="account-logout").click().run()
    app.query_params["view"] = "login"
    app.run()
    app.selectbox(key="login-account").select("demo")
    app.text_input(key="login-password").set_value("demo-secret")
    app.button(key="login-submit").click().run()
    assert not app.exception and app.session_state["authenticated_user"] == "demo"
