"""All tests are offline, even if a client accidentally opens a real socket."""

import socket
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import Engine, create_engine

from bc02.db.session import migrate


@pytest.fixture(autouse=True)
def dashboard_identity(monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest) -> None:
    if request.module.__name__ != "test_dashboard_auth":
        from bc02.dashboard import auth

        monkeypatch.setattr(auth, "authenticated_user", lambda: "admin")


@pytest.fixture
def legacy_dashboard(monkeypatch: pytest.MonkeyPatch) -> None:
    from bc02 import config

    original = config.load_config

    def legacy(*args: Any, **kwargs: Any) -> config.Configuration:
        result = original(*args, **kwargs)
        result.pipeline.dashboard.topic_workspace = False
        return result

    monkeypatch.setattr(config, "load_config", legacy)


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANGFUSE_TRACING_ENABLED", "false")
    original_connect = socket.socket.connect
    original_socketpair = socket.socketpair
    internal = threading.local()

    def deny(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("Real network is forbidden in tests")

    def guarded_connect(sock: socket.socket, address: Any) -> None:
        # Windows implements asyncio's internal socketpair using loopback TCP.
        if getattr(internal, "socketpair", False) and address[0] == "127.0.0.1":
            original_connect(sock, address)
            return
        deny()

    def internal_pair(*args: Any, **kwargs: Any) -> Any:
        internal.socketpair = True
        try:
            return original_socketpair(*args, **kwargs)
        finally:
            internal.socketpair = False

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket, "socketpair", internal_pair)
    monkeypatch.setattr(socket, "create_connection", deny)


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    url = f"sqlite:///{tmp_path / 'test.db'}"
    migrate(url)
    db = create_engine(url)
    yield db
    db.dispose()
