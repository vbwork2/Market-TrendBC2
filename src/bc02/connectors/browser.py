"""Render JavaScript list and article pages with Playwright for sources with render_js: true.

The browser never reaches the network itself: every request is intercepted and either
aborted or fetched through the shared policy client, so the public-host check, robots.txt,
rate limit, 403 and 429 rules apply to the page and to each script or XHR it loads.
"""

import importlib.util
import logging
from collections.abc import Iterable
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx

from bc02.config import BrowserSettings
from bc02.connectors.base import Candidate, FetchedDocument, QueryPlan
from bc02.connectors.implementations import list_candidates
from bc02.policy.gate import SCRIPT_TYPES, TEXT_TYPES, PolicyClient, PolicyDenied

logger = logging.getLogger(__name__)

# Text only: images, media, fonts and CSS are never requested.
SUBRESOURCES = {"script", "xhr", "fetch"}


class RoutePolicy:
    """Decide each browser request for one page; holds no Playwright objects."""

    def __init__(
        self, client: PolicyClient, source_id: str, hosts: tuple[str, ...], max_requests: int
    ) -> None:
        self.client = client
        self.source_id = source_id
        self.hosts = hosts
        self.max_requests = max_requests
        self.requests = 0
        self.document_url: str | None = None
        self.error: PolicyDenied | httpx.HTTPError | None = None

    def handle(self, url: str, resource_type: str, main_document: bool) -> httpx.Response | None:
        """Return the policy-checked response to serve, or None to abort the request."""
        if self.source_id in self.client.stopped_sources:
            return None
        if not main_document and (
            resource_type not in SUBRESOURCES
            or urlsplit(url).hostname not in self.hosts
            or self.requests >= self.max_requests
        ):
            return None
        self.requests += 1
        try:
            if main_document:
                response = self.client.get(url, self.source_id)
                self.document_url = str(response.url)
                return response
            kinds = SCRIPT_TYPES if resource_type == "script" else TEXT_TYPES
            return self.client.get(url, self.source_id, kinds)
        except (PolicyDenied, httpx.HTTPError) as exc:
            if main_document:
                self.error = exc
            else:
                logger.info("Browser request %s of %s aborted: %s", url, self.source_id, exc)
            return None


class Renderer(Protocol):
    def render(self, url: str, policy: RoutePolicy) -> str: ...
    def close(self) -> None: ...


def playwright_available() -> bool:
    try:
        return importlib.util.find_spec("playwright.sync_api") is not None
    except ModuleNotFoundError:
        return False


class PlaywrightRenderer:
    """One headless Chromium per run, one fresh context per page; started on first use."""

    def __init__(self, settings: BrowserSettings) -> None:
        self.settings = settings
        self.playwright: Any = None
        self.browser: Any = None

    def start(self) -> Any:
        if self.browser is None:
            from playwright.sync_api import sync_playwright

            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(
                headless=True,
                args=["--disable-background-networking", "--disable-component-update"],
            )
        return self.browser

    def render(self, url: str, policy: RoutePolicy) -> str:
        from playwright.sync_api import Error, TimeoutError

        context = self.start().new_context(
            user_agent=policy.client.user_agent, accept_downloads=False, service_workers="block"
        )
        try:
            page = context.new_page()
            # A route with no server connection: sockets would bypass the policy client.
            page.route_web_socket("**/*", lambda _: None)
            page.route("**/*", lambda route: serve(route, page, policy))
            try:
                page.goto(
                    url, wait_until="load", timeout=self.settings.navigation_timeout_seconds * 1000
                )
            except Error:
                if policy.document_url is None or policy.error is not None:
                    return ""
            try:
                page.wait_for_load_state(
                    "networkidle", timeout=self.settings.settle_timeout_seconds * 1000
                )
            except TimeoutError:
                pass
            return str(page.content())
        finally:
            context.close()

    def close(self) -> None:
        if self.browser is not None:
            self.browser.close()
            self.playwright.stop()
        self.browser = self.playwright = None


def serve(route: Any, page: Any, policy: RoutePolicy) -> None:
    request = route.request
    try:
        main_document = request.is_navigation_request() and request.frame == page.main_frame
    except Exception:  # Playwright has no frame for some requests; treat them as subresources.
        main_document = False
    response = policy.handle(request.url, request.resource_type, main_document)
    if response is None:
        route.abort("blockedbyclient")
        return
    route.fulfill(
        status=response.status_code, content_type=served_type(response), body=response.content
    )


def served_type(response: httpx.Response) -> str:
    # Without a declared charset Chromium falls back to windows-1252 and garbles Vietnamese.
    kind = str(response.headers.get("content-type", "text/html"))
    if "charset=" in kind.lower() or b"charset" in response.content[:2048].lower():
        return kind
    return f"{kind}; charset=utf-8"


class RenderedWebListConnector:
    """Same discovery and fetch contract as WebListConnector, after JavaScript has run."""

    def __init__(self, client: PolicyClient, renderer: Renderer, settings: BrowserSettings) -> None:
        self.client = client
        self.renderer = renderer
        self.settings = settings

    def render(self, url: str, source_id: str, hosts: tuple[str, ...]) -> tuple[str, str]:
        policy = RoutePolicy(self.client, source_id, hosts, self.settings.max_requests_per_page)
        html = self.renderer.render(url, policy)
        if policy.error is not None:
            raise policy.error
        if source_id in self.client.stopped_sources:
            raise PolicyDenied("Source stopped")
        if policy.document_url is None:
            raise PolicyDenied("Page not rendered")
        return policy.document_url, html

    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        hosts = plan.allowed_hosts or (urlsplit(plan.entry_url).hostname or "",)
        url, html = self.render(plan.entry_url, plan.source_id, hosts)
        yield from list_candidates(plan, url, html)

    def fetch(self, candidate: Candidate) -> FetchedDocument:
        hosts = (urlsplit(candidate.url).hostname or "",)
        url, html = self.render(candidate.url, candidate.source_id, hosts)
        return FetchedDocument(candidate, url, html, "text/html")
