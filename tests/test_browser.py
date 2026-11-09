"""Playwright sources: every browser request must pass the same policy gate as HTTP sources."""

import re
import shutil
from pathlib import Path
from urllib.parse import urljoin

import httpx
import pytest
import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from bc02.config import load_config
from bc02.connectors import browser
from bc02.connectors.base import QueryPlan
from bc02.connectors.browser import RenderedWebListConnector, RoutePolicy
from bc02.db.models import CrawlRun, RawDocument
from bc02.pipeline.collect import run_collection
from bc02.policy.gate import SCRIPT_TYPES, PolicyClient, PolicyDenied

HOST = "https://shop.example.invalid"
BODY = "Trung tâm ở cữ mới khai trương gói dịch vụ chăm sóc mẹ và bé sau sinh tại nhà. " * 6
SHELL = '<html><body><div id="app"></div><script src="/app.js"></script>{}</body></html>'
LIST_SCRIPT = '<a href="/tin/o-cu-moi">Trung tâm ở cữ khai trương</a><a href="/gioi-thieu">Về</a>'
ARTICLE_SCRIPT = f"<article><h1>Trung tâm ở cữ</h1><p>{BODY}</p></article>"


class FakeBrowser:
    """Acts like Playwright: asks the route policy for each request, then runs the scripts."""

    def __init__(self) -> None:
        self.requests: list[tuple[str, str]] = []
        self.closed = False

    def render(self, url: str, policy: RoutePolicy) -> str:
        self.requests.append((url, "document"))
        page = policy.handle(url, "document", True)
        if page is None:
            return ""
        html = page.text
        rendered = []
        for kind, src in re.findall(r'<(script|img) src="([^"]+)"', html):
            resource = urljoin(url, src)
            self.requests.append((resource, "image" if kind == "img" else "script"))
            response = policy.handle(resource, "image" if kind == "img" else "script", False)
            if response is not None:
                rendered.append(response.text)
        return html.replace('<div id="app"></div>', "".join(rendered))

    def close(self) -> None:
        self.closed = True


def site(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/robots.txt":
        return httpx.Response(200, text="User-agent: *\nDisallow: /private")
    if path in {"/tin", "/tin/o-cu-moi", "/private/tin"}:
        extra = '<img src="/banner.png"><script src="https://cdn.other.invalid/x.js"></script>'
        return httpx.Response(200, text=SHELL.format(extra), headers={"content-type": "text/html"})
    if path == "/app.js":
        return httpx.Response(
            200, text=LIST_SCRIPT, headers={"content-type": "application/javascript"}
        )
    raise AssertionError(f"Unexpected request: {request.url}")


def policy_client(tmp_path: Path, handler) -> PolicyClient:
    return PolicyClient(
        httpx.Client(transport=httpx.MockTransport(handler)),
        load_config().pipeline.crawler,
        sleep=lambda _: None,
    )


def test_script_type_is_only_allowed_when_asked(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        kind = "image/png" if request.url.path.endswith(".png") else "application/javascript"
        return httpx.Response(200, content=b"x", headers={"content-type": kind})

    client = policy_client(tmp_path, handler)
    with pytest.raises(PolicyDenied, match="text"):
        client.get(f"{HOST}/app.js", "s")
    assert client.get(f"{HOST}/app.js", "s", SCRIPT_TYPES).content == b"x"
    with pytest.raises(PolicyDenied, match="text"):
        client.get(f"{HOST}/banner.png", "s", SCRIPT_TYPES)


def test_route_policy_blocks_media_third_party_and_extra_requests(tmp_path: Path) -> None:
    policy = RoutePolicy(policy_client(tmp_path, site), "s", ("shop.example.invalid",), 2)
    assert policy.handle(f"{HOST}/tin", "document", True) is not None
    assert policy.document_url == f"{HOST}/tin"
    assert policy.handle(f"{HOST}/banner.png", "image", False) is None
    assert policy.handle(f"{HOST}/style.css", "stylesheet", False) is None
    assert policy.handle("https://cdn.other.invalid/x.js", "script", False) is None
    assert policy.handle(f"{HOST}/app.js", "script", False) is not None
    # The page and one script used the budget of two requests.
    assert policy.handle(f"{HOST}/app.js", "script", False) is None


@pytest.mark.parametrize(
    ("url", "message"),
    [
        (f"{HOST}/private/tin", "Robots"),
        ("http://127.0.0.1/tin", "Non-public"),
        ("http://127.1/tin", "Non-public"),
    ],
)
def test_denied_page_is_never_rendered(tmp_path: Path, url: str, message: str) -> None:
    fake = FakeBrowser()
    connector = RenderedWebListConnector(
        policy_client(tmp_path, site), fake, load_config().pipeline.browser
    )
    with pytest.raises(PolicyDenied, match=message):
        list(connector.discover(QueryPlan("s", url)))
    assert fake.requests == [(url, "document")]


def test_403_on_script_stops_source(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/app.js":
            return httpx.Response(403)
        return site(request)

    client = policy_client(tmp_path, handler)
    connector = RenderedWebListConnector(client, FakeBrowser(), load_config().pipeline.browser)
    with pytest.raises(PolicyDenied, match="stopped"):
        list(connector.discover(QueryPlan("s", f"{HOST}/tin")))
    assert "s" in client.stopped_sources
    # Once stopped, the browser gets no further responses for that source.
    policy = RoutePolicy(client, "s", ("shop.example.invalid",), 5)
    assert policy.handle(f"{HOST}/tin", "document", True) is None and policy.requests == 0


def setup(tmp_path: Path) -> Path:
    root = tmp_path / "config"
    shutil.copytree("config", root)
    path = root / "sources.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    for source in value["sources"]:
        source["enabled"] = False
    value["sources"].append(
        {
            "id": "js_vendor",
            "name": "JS vendor",
            "connector": "web_list",
            "group": "o_cu_vendors",
            "stream": "web_crawl",
            "url": f"{HOST}/tin",
            "languages": ["vi"],
            "tier": "C",
            "render_js": True,
            "enabled": True,
        }
    )
    path.write_text(yaml.safe_dump(value, allow_unicode=True), encoding="utf-8")
    return root


def test_render_js_source_is_collected(engine, tmp_path: Path) -> None:
    root = setup(tmp_path)
    fake = FakeBrowser()
    # The same app script renders the list or the article, depending on the page loaded.
    pages: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path in {"/tin", "/tin/o-cu-moi"}:
            pages.append(request.url.path)
        if request.url.path == "/app.js":
            script = ARTICLE_SCRIPT if pages[-1] == "/tin/o-cu-moi" else LIST_SCRIPT
            return httpx.Response(
                200, text=script, headers={"content-type": "application/javascript"}
            )
        return site(request)

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        run_id = run_collection(
            engine, load_config(root), http, root, tmp_path / "out", lambda _: None, None, fake
        )
    assert fake.closed
    assert ("https://cdn.other.invalid/x.js", "script") in fake.requests
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None
        stats = run.metrics["sources"]["js_vendor"]
        assert (stats["discovered"], stats["new"]) == (1, 1)
        raw = session.scalars(select(RawDocument)).one()
        assert raw.canonical_url == f"{HOST}/tin/o-cu-moi" and "ở cữ" in raw.text
        assert "web_crawl" in run.metrics["streams"]


def test_render_js_source_is_skipped_without_playwright(
    engine, tmp_path: Path, monkeypatch
) -> None:
    root = setup(tmp_path)
    monkeypatch.setattr(browser, "playwright_available", lambda: False)
    monkeypatch.setattr("bc02.pipeline.collect.playwright_available", lambda: False)
    with httpx.Client(transport=httpx.MockTransport(site)) as http:
        run_id = run_collection(engine, load_config(root), http, root, tmp_path / "out")
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None
        assert run.metrics["sources"]["js_vendor"]["error"] == "Playwright not installed"


def test_render_js_needs_web_list(tmp_path: Path) -> None:
    root = setup(tmp_path)
    path = root / "sources.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    value["sources"][-1]["connector"] = "rss"
    path.write_text(yaml.safe_dump(value, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="render_js"):
        load_config(root)


class FakeRequest:
    def __init__(self, url: str, resource_type: str, frame: object) -> None:
        self.url = url
        self.resource_type = resource_type
        self.frame = frame

    def is_navigation_request(self) -> bool:
        return self.resource_type == "document"


class FakeRoute:
    def __init__(self, request: FakeRequest) -> None:
        self.request = request
        self.result: tuple[str, object] | None = None

    def abort(self, reason: str) -> None:
        self.result = ("abort", reason)

    def fulfill(self, **kwargs: object) -> None:
        self.result = ("fulfill", kwargs)


def test_serve_fulfills_allowed_and_aborts_denied(tmp_path: Path) -> None:
    page = type("Page", (), {"main_frame": object()})()
    policy = RoutePolicy(policy_client(tmp_path, site), "s", ("shop.example.invalid",), 5)
    document = FakeRoute(FakeRequest(f"{HOST}/tin", "document", page.main_frame))
    browser.serve(document, page, policy)
    assert document.result is not None and document.result[0] == "fulfill"
    served = document.result[1]
    assert isinstance(served, dict) and served["content_type"] == "text/html; charset=utf-8"
    # A navigation inside an iframe is not the page itself.
    frame = FakeRoute(FakeRequest(f"{HOST}/tin", "document", object()))
    image = FakeRoute(FakeRequest(f"{HOST}/banner.png", "image", page.main_frame))
    for route in (frame, image):
        browser.serve(route, page, policy)
        assert route.result == ("abort", "blockedbyclient")
