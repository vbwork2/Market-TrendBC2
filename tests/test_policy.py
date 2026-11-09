import socket
import threading
import time
from pathlib import Path

import httpx
import pytest

from bc02.config import load_config
from bc02.policy import gate
from bc02.policy.gate import PolicyClient, PolicyDenied, PublicOnlyTransport


def client(tmp_path: Path, handler, sleep=lambda _: None, clock=lambda: 100):
    return PolicyClient(
        httpx.Client(transport=httpx.MockTransport(handler)),
        load_config().pipeline.crawler,
        "test@example.invalid",
        sleep,
        clock,
    )


@pytest.mark.parametrize("robots_redirect", [False, True])
def test_redirect_is_rechecked(tmp_path: Path, robots_redirect: bool) -> None:
    requested = []

    def handler(request):
        requested.append(str(request.url))
        if request.url.path == "/robots.txt" and not robots_redirect:
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(302, headers={"location": "http://10.0.0.8/private"})

    policy = client(tmp_path, handler)
    with pytest.raises(PolicyDenied):
        policy.get("https://allowed.invalid/article", "source")
    assert all("10.0.0.8" not in url for url in requested)


@pytest.mark.parametrize("contact", ["", "   "])
def test_collection_without_contact_keeps_system_user_agent(tmp_path: Path, contact: str) -> None:
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(200, text="Article", headers={"content-type": "text/plain"})

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        policy = PolicyClient(http, load_config().pipeline.crawler, contact, sleep=lambda _: None)
        assert policy.get("https://allowed.invalid/article", "source").status_code == 200
        assert all(request.headers["User-Agent"] == "BC02/0.1" for request in requests)
    assert len(requests) == 2


def test_unreadable_robots_stops_source(tmp_path: Path, caplog) -> None:
    requested = []

    def handler(request):
        requested.append(request.url.path)
        return httpx.Response(500)

    policy = client(tmp_path, handler)
    with pytest.raises(PolicyDenied, match="Robots unreadable"):
        policy.get("https://allowed.invalid/article", "source")
    assert "source" in policy.stopped_sources
    assert requested == ["/robots.txt"]
    assert "Skipping source" in caplog.text


@pytest.mark.parametrize(
    ("body", "kind"),
    [
        ("<!DOCTYPE html><title>Temporarily unavailable</title>", "text/html"),
        ('{"error": "rate limited"}', "application/json"),
        ("<html><body>Access denied</body></html>", "text/plain"),
        ("   ", "text/plain"),
    ],
)
def test_error_page_as_robots_stops_source(tmp_path: Path, body: str, kind: str) -> None:
    requested = []

    def handler(request):
        requested.append(request.url.path)
        return httpx.Response(200, text=body, headers={"content-type": kind})

    policy = client(tmp_path, handler)
    with pytest.raises(PolicyDenied, match="Robots unreadable"):
        policy.get("https://allowed.invalid/article", "source")
    assert requested == ["/robots.txt"]
    assert "source" in policy.stopped_sources


def test_robots_disallow(tmp_path: Path) -> None:
    policy = client(
        tmp_path, lambda request: httpx.Response(200, text="User-agent: *\nDisallow: /")
    )
    with pytest.raises(PolicyDenied, match="disallows"):
        policy.get("https://allowed.invalid/article", "source")


def test_403_stops_source(tmp_path: Path) -> None:
    calls = []

    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(403)

    policy = client(tmp_path, handler)
    with pytest.raises(PolicyDenied, match="403"):
        policy.request("https://allowed.invalid/article", "source")
    with pytest.raises(PolicyDenied, match="stopped"):
        policy.request("https://allowed.invalid/next", "source")
    assert len(calls) == 1


def test_429_retry_after_and_limit(tmp_path: Path) -> None:
    calls, waits = [], []

    def handler(request):
        calls.append(request)
        return httpx.Response(429, headers={"Retry-After": "7"})

    policy = client(tmp_path, handler, waits.append)
    with pytest.raises(PolicyDenied, match="exhausted"):
        policy.request("https://allowed.invalid/article", "source")
    assert len(calls) == 4
    assert waits.count(7) == 3
    assert "BC02" in calls[0].headers["User-Agent"]
    assert "test@example.invalid" in calls[0].headers["User-Agent"]


def test_rate_limit_shared_by_domain(tmp_path: Path) -> None:
    waits = []
    policy = client(tmp_path, lambda req: httpx.Response(200), waits.append)
    policy.request("https://allowed.invalid/a", "source1")
    policy.request("https://allowed.invalid/b", "source2")
    assert waits == [2]


def test_rate_limit_holds_across_worker_threads(tmp_path: Path) -> None:
    starts: list[float] = []
    lock = threading.Lock()
    now = [0.0]

    def clock() -> float:
        with lock:
            return now[0]

    def sleep(seconds: float) -> None:
        with lock:
            now[0] += seconds

    def handler(request):
        starts.append(clock())
        return httpx.Response(200)

    policy = client(tmp_path, handler, sleep, clock)
    threads = [
        threading.Thread(
            target=policy.request, args=(f"https://allowed.invalid/{index}", f"s{index}")
        )
        for index in range(6)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    ordered = sorted(starts)
    assert len(ordered) == 6
    assert all(
        later - earlier >= 2 for earlier, later in zip(ordered[:-1], ordered[1:], strict=True)
    )


def test_robots_read_once_per_origin_by_parallel_sources(tmp_path: Path) -> None:
    robots = []

    def handler(request):
        if request.url.path == "/robots.txt":
            robots.append(request)
            time.sleep(0.01)
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(200, text="ok", headers={"content-type": "text/plain"})

    policy = client(tmp_path, handler)
    threads = [
        threading.Thread(target=policy.get, args=(f"https://allowed.invalid/{index}", f"s{index}"))
        for index in range(4)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(robots) == 1


@pytest.mark.parametrize(
    "content_type",
    [
        "image/png",
        "image/svg+xml",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ],
)
def test_non_text_blocked(tmp_path: Path, content_type: str) -> None:
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(200, content=b"sample\x00", headers={"content-type": content_type})

    with pytest.raises(PolicyDenied, match="text"):
        client(tmp_path, handler).get("https://allowed.invalid/image", "source")


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "http://10.0.0.5/a",
        "http://169.254.169.254/latest/meta-data",
        "http://[::1]/",
        "http://postgres:5432/",
        "http://localhost/",
        "http://api.internal/",
        "http://127.1/private",
        "http://2130706433/",
        "http://0x7f.0.0.1/",
        "http://017700000001/",
    ],
)
def test_non_public_host_blocked(tmp_path: Path, url: str) -> None:
    policy = client(tmp_path, lambda req: pytest.fail("Must not request internal host"))
    with pytest.raises(PolicyDenied, match="Non-public host"):
        policy.get(url, "source")


def test_redirect_to_internal_host_blocked(tmp_path: Path) -> None:
    requested = []

    def handler(request):
        requested.append(request.url.host)
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(302, headers={"location": "http://169.254.169.254/latest"})

    policy = client(tmp_path, handler)
    with pytest.raises(PolicyDenied, match="Non-public host"):
        policy.get("https://allowed.invalid/article", "source")
    assert "169.254.169.254" not in requested


@pytest.mark.parametrize("address", ["10.1.2.3", "127.0.0.1", "169.254.169.254", "::1"])
def test_hostname_resolving_to_private_address_is_refused(monkeypatch, address: str) -> None:
    def resolve(host, port, *args, **kwargs):
        family = socket.AF_INET6 if ":" in address else socket.AF_INET
        return [(family, socket.SOCK_STREAM, 6, "", (address, port))]

    monkeypatch.setattr(gate.socket, "getaddrinfo", resolve)
    with pytest.raises(PolicyDenied, match="Non-public address"):
        PublicOnlyTransport().handle_request(httpx.Request("GET", "https://rebind.example/"))
