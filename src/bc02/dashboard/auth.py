"""Password authentication for the two fixed dashboard accounts."""

import argparse
import base64
import binascii
import getpass
import hashlib
import hmac
import os
import secrets
from collections.abc import Callable, Mapping

import streamlit as st
from sqlalchemy import Engine, create_engine, select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import SQLAlchemyError

from bc02.dashboard.entry import entry_image_url
from bc02.db.models import DashboardAccount
from bc02.db.session import database_url, fixture_database_url, migrate
from bc02.environment import load_environment

ACCOUNTS = ("admin", "demo")
PASSWORD_ENV = {
    "admin": "BC02_ADMIN_PASSWORD_HASH",
    "demo": "BC02_DEMO_PASSWORD_HASH",
}
HASH_NAME = "pbkdf2_sha256"
HASH_ITERATIONS = 600_000
MAX_PASSWORD_LENGTH = 256


def hash_password(password: str, *, salt: bytes | None = None) -> str:
    """Return a salted PBKDF2-SHA256 password hash."""
    if not 1 <= len(password) <= MAX_PASSWORD_LENGTH:
        raise ValueError(f"Password must contain 1 to {MAX_PASSWORD_LENGTH} characters")
    salt = secrets.token_bytes(16) if salt is None else salt
    if len(salt) != 16:
        raise ValueError("Salt must be 16 bytes")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, HASH_ITERATIONS)
    encoded_salt = base64.urlsafe_b64encode(salt).decode().rstrip("=")
    encoded_digest = base64.urlsafe_b64encode(digest).decode().rstrip("=")
    return f"{HASH_NAME}:{HASH_ITERATIONS}:{encoded_salt}:{encoded_digest}"


def decode_hash(encoded: str) -> tuple[bytes, bytes] | None:
    try:
        algorithm, rounds, encoded_salt, encoded_digest = encoded.split(":", 3)
        if algorithm != HASH_NAME or rounds != str(HASH_ITERATIONS):
            return None
        salt = base64.b64decode(encoded_salt + "==", altchars=b"-_", validate=True)
        expected = base64.b64decode(encoded_digest + "=", altchars=b"-_", validate=True)
    except (ValueError, binascii.Error):
        return None
    if len(salt) != 16 or len(expected) != 32:
        return None
    return salt, expected


def verify_password(password: str, encoded: str) -> bool:
    """Check a password without leaking the comparison through normal string timing."""
    if not 1 <= len(password) <= MAX_PASSWORD_LENGTH or (decoded := decode_hash(encoded)) is None:
        return False
    salt, expected = decoded
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, HASH_ITERATIONS)
    return hmac.compare_digest(actual, expected)


def read_password_hash(engine: Engine, account: str) -> str:
    query = select(DashboardAccount.password_hash).where(DashboardAccount.user_name == account)
    with engine.connect() as connection:
        return connection.scalar(query) or ""


def save_password_hashes(
    engine: Engine, hashes: Mapping[str, str], *, replace: bool = False
) -> int:
    """Import both hashes atomically or replace a single account through the CLI."""
    for account, value in hashes.items():
        if account not in ACCOUNTS or decode_hash(value) is None:
            raise ValueError(f"Missing or invalid dashboard credential for {account}")
    insert = postgres_insert if engine.dialect.name == "postgresql" else sqlite_insert
    statement = insert(DashboardAccount).values(
        [{"user_name": account, "password_hash": value} for account, value in hashes.items()]
    )
    if replace:
        statement = statement.on_conflict_do_update(
            index_elements=[DashboardAccount.user_name],
            set_={"password_hash": statement.excluded.password_hash},
        )
    else:
        statement = statement.on_conflict_do_nothing(index_elements=[DashboardAccount.user_name])
    with engine.begin() as connection:
        return len(connection.execute(statement.returning(DashboardAccount.user_name)).all())


def authenticated_user() -> str:
    user = str(st.session_state.get("authenticated_user") or "").strip().lower()
    return user if user in ACCOUNTS else ""


def submit_login(engine: Callable[[], Engine]) -> None:
    account = st.session_state.get("login-account")
    password = st.session_state.get("login-password", "")
    # Clear the password before rendering again, while keeping the selected account.
    st.session_state["login-password"] = ""
    if account not in ACCOUNTS or not password:
        st.session_state["login-error"] = "Chọn tài khoản và nhập mật khẩu."
        return
    try:
        encoded = read_password_hash(engine(), account)
    except (OSError, ValueError, SQLAlchemyError):
        st.session_state["login-error"] = (
            "Hiện chưa thể kết nối dữ liệu đăng nhập. Vui lòng thử lại sau."
        )
        return
    if not verify_password(password, encoded):
        st.session_state["login-error"] = "Tài khoản hoặc mật khẩu không đúng."
        return
    st.session_state["authenticated_user"] = account
    if st.query_params.get("view") == "login":
        del st.query_params["view"]


def require_login(engine: Callable[[], Engine]) -> str:
    """Render the login page and stop normal dashboard rendering until authentication succeeds."""
    if user := authenticated_user():
        return user
    with st.container(key="login-shell"):
        with st.container(key="login-intro"):
            st.html(
                f"""
                <div class="login-story" lang="vi">
                    <a class="entry-wordmark" href="?" target="_self">
                        <strong>BC02</strong><span>Market Trends</span>
                    </a>
                    <div class="login-story-art" aria-hidden="true">
                        <img class="login-art-folder"
                             src="{entry_image_url("evidence.webp")}" alt="">
                        <img class="login-art-lens" src="{entry_image_url("lens.webp")}" alt="">
                        <img class="login-art-note" src="{entry_image_url("notes.webp")}" alt="">
                    </div>
                    <p class="login-headline">Theo dõi thị trường<br>mẹ và bé theo tuần.</p>
                </div>
                """
            )
        with st.container(key="login-panel"):
            st.html('<a class="login-back" href="?" target="_self">Về trang giới thiệu</a>')
            st.title("Đăng nhập", anchor=False)
            st.html("<p>Dùng tài khoản nội bộ được cấp để truy cập workspace BC02.</p>")
            with st.form("login-form", border=False):
                st.selectbox(
                    "Tài khoản",
                    ACCOUNTS,
                    index=None,
                    placeholder="Chọn tài khoản",
                    key="login-account",
                )
                st.text_input(
                    "Mật khẩu",
                    type="password",
                    autocomplete="current-password",
                    max_chars=MAX_PASSWORD_LENGTH,
                    key="login-password",
                )
                st.form_submit_button(
                    "Đăng nhập",
                    type="primary",
                    width="stretch",
                    key="login-submit",
                    on_click=submit_login,
                    args=(engine,),
                )
            if error := st.session_state.pop("login-error", None):
                st.error(error)
    return ""


def logout() -> None:
    """End the current account session and remove all account-specific UI state."""
    st.session_state.clear()
    st.query_params.clear()


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage database-backed dashboard credentials")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("import-env", help="Import the two legacy hashes without overwriting")
    set_password = commands.add_parser("set-password", help="Set or reset one account password")
    set_password.add_argument("account", choices=ACCOUNTS)
    parser.add_argument("--fixture", action="store_true", help="Use the dedicated test database")
    args = parser.parse_args()
    try:
        load_environment()
        replace = args.command == "set-password"
        if replace:
            first = getpass.getpass("Password: ")
            if first != getpass.getpass("Confirm password: "):
                raise ValueError("Passwords do not match")
            hashes = {args.account: hash_password(first)}
        else:
            if args.fixture:
                raise ValueError("Use set-password to create separate fixture credentials")
            hashes = {account: os.getenv(key, "").strip() for account, key in PASSWORD_ENV.items()}
        url = fixture_database_url() if args.fixture else database_url()
        migrate(url)
        engine = create_engine(url, hide_parameters=True)
        try:
            changed = save_password_hashes(engine, hashes, replace=replace)
        finally:
            engine.dispose()
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    except (OSError, SQLAlchemyError):
        raise SystemExit(
            "Unable to store dashboard credentials. Check the database connection."
        ) from None
    print(f"Dashboard credentials written: {changed}")


if __name__ == "__main__":
    main()
