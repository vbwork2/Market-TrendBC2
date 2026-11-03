from pathlib import Path

import httpx
import pytest

from bc02.config import load_config
from bc02.policy.gate import Blocklist, PolicyClient, PolicyDenied


def client(tmp_path: Path, handler, sleep=lambda _: None, clock=lambda: 100):
    path = tmp_path / "blocklist.txt"
    path.write_text("blocked.invalid\n", encoding="utf-8")
    return PolicyClient(
        httpx.Client(transport=httpx.MockTransport(handler)),
        Blocklist(path),
        load_config().pipeline.crawler,
        "test@example.invalid",
        sleep,
        clock,
    )


def test_blocked_url_and_subdomain(tmp_path: Path) -> None:
    policy = client(tmp_path, lambda req: pytest.fail("Must not request blocked domain"))
    for url in ["https://blocked.invalid/a", "https://child.blocked.invalid/a"]:
        with pytest.raises(PolicyDenied, match="Blocked"):
            policy.get(url, "source")


@pytest.mark.parametrize("robots_redirect", [False, True])
def test_redirect_is_rechecked(tmp_path: Path, robots_redirect: bool) -> None:
    requested = []

    def handler(request):
        requested.append(str(request.url))
        if request.url.path == "/robots.txt" and not robots_redirect:
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(302, headers={"location": "https://blocked.invalid/private"})

    policy = client(tmp_path, handler)
    with pytest.raises(PolicyDenied):
        policy.get("https://allowed.invalid/article", "source")
    assert all("blocked.invalid" not in url for url in requested)


def test_missing_blocklist(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        Blocklist(tmp_path / "missing.txt")


@pytest.mark.parametrize("contact", ["", "   "])
def test_collection_without_contact_keeps_system_user_agent(tmp_path: Path, contact: str) -> None:
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(200, text="Article", headers={"content-type": "text/plain"})

    path = tmp_path / "blocklist.txt"
    path.write_text("blocked.invalid\n", encoding="utf-8")
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        policy = PolicyClient(
            http, Blocklist(path), load_config().pipeline.crawler, contact, sleep=lambda _: None
        )
        assert policy.get("https://allowed.invalid/article", "source").status_code == 200
        assert all(request.headers["User-Agent"] == "BC02/0.1" for request in requests)
        with pytest.raises(PolicyDenied, match="Blocked"):
            policy.get("https://blocked.invalid/article", "source")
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


def test_non_text_blocked(tmp_path: Path) -> None:
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(200, content=b"image", headers={"content-type": "image/png"})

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
