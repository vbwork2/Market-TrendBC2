"""Fail closed on policy errors, including every redirect and robots request.

The client is shared by concurrent source workers: the 2-second spacing is enforced per host
across threads, and robots.txt is read once per origin.
"""

import ipaddress
import logging
import socket
import threading
import time
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx

from bc02.config import Crawler

logger = logging.getLogger(__name__)


# Text only: never images, audio or video. Scripts are allowed only for rendering pages.
TEXT_TYPES = ("text/", "application/json", "application/xml", "+json", "+xml")
SCRIPT_TYPES = (
    *TEXT_TYPES,
    "application/javascript",
    "application/ecmascript",
    "application/x-javascript",
    "application/x-ecmascript",
)


class PolicyDenied(RuntimeError):
    pass


def literal_address(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    """Parse every spelling a resolver accepts as an IP, such as 127.1 or 2130706433."""
    try:
        return ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        pass
    try:
        # inet_aton parses shorthand, octal and hex forms without any DNS lookup.
        return ipaddress.IPv4Address(socket.inet_aton(host))
    except OSError:
        return None


def is_public_host(host: str) -> bool:
    # Links come from untrusted pages, so never reach loopback, LAN or container hosts.
    address = literal_address(host)
    if address is not None:
        return address.is_global
    return "." in host and not host.endswith((".localhost", ".local", ".internal"))


def check_url(url: str) -> None:
    parsed = urlsplit(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme not in {"http", "https"} or not host or parsed.username:
        raise PolicyDenied("Invalid public HTTP URL")
    if not is_public_host(host):
        raise PolicyDenied(f"Non-public host: {host}")


class PublicOnlyTransport(httpx.HTTPTransport):
    """Refuse hostnames that resolve to private addresses before the socket opens."""

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        host = request.url.host
        try:
            infos = socket.getaddrinfo(host, request.url.port or 443, type=socket.SOCK_STREAM)
        except OSError as exc:
            raise httpx.ConnectError(f"DNS lookup failed for {host}", request=request) from exc
        for info in infos:
            if not ipaddress.ip_address(str(info[4][0]).split("%")[0]).is_global:
                raise PolicyDenied(f"Non-public address for {host}")
        return super().handle_request(request)


def live_http_client(settings: Crawler) -> httpx.Client:
    workers = settings.max_workers
    return httpx.Client(
        timeout=settings.request_timeout_seconds,
        transport=PublicOnlyTransport(
            limits=httpx.Limits(max_connections=workers * 2, max_keepalive_connections=workers)
        ),
    )


def invalid_robots(response: httpx.Response) -> bool:
    # Error pages served with 200 must not be read as an empty, permissive robots.txt.
    kind = response.headers.get("content-type", "").lower()
    text = response.text.lstrip()
    return not text or "html" in kind or "json" in kind or text.startswith(("<", "{", "["))


class PolicyClient:
    def __init__(
        self,
        client: httpx.Client,
        settings: Crawler,
        contact: str = "",
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        contact = contact.strip()
        if contact and "@" not in contact:
            raise ValueError("CONTACT_EMAIL must be an email address when provided")
        self.client = client
        self.settings = settings
        self.user_agent = f"BC02/0.1 (contact: {contact})" if contact else "BC02/0.1"
        self.sleep = sleep
        self.clock = clock
        self.last_request: dict[str, float] = {}
        self.stopped_sources: set[str] = set()
        self.robots: dict[str, RobotFileParser] = {}
        self.locks: dict[str, threading.Lock] = {}
        self.guard = threading.Lock()

    def lock_for(self, key: str) -> threading.Lock:
        with self.guard:
            return self.locks.setdefault(key, threading.Lock())

    def wait_turn(self, host: str) -> None:
        # Holding the host lock while sleeping spaces request starts across all workers.
        with self.lock_for("host:" + host):
            previous = self.last_request.get(host)
            if previous is not None:
                self.sleep(
                    max(
                        0,
                        self.settings.min_seconds_between_requests_per_domain
                        - (self.clock() - previous),
                    )
                )
            self.last_request[host] = self.clock()

    def request(
        self,
        url: str,
        source_id: str,
        *,
        payload: Mapping[str, Any] | None = None,
        authorization: str = "",
    ) -> httpx.Response:
        check_url(url)
        if source_id in self.stopped_sources:
            raise PolicyDenied("Source stopped")
        host = urlsplit(url).hostname or ""
        for retry in range(self.settings.max_429_retries + 1):
            self.wait_turn(host)
            try:
                headers = {"User-Agent": self.user_agent}
                if payload is None:
                    response = self.client.get(url, headers=headers, follow_redirects=False)
                else:
                    headers["Authorization"] = authorization
                    response = self.client.post(
                        url, json=payload, headers=headers, follow_redirects=False
                    )
            except httpx.HTTPError as exc:
                raise PolicyDenied("Source unreachable") from exc
            if response.status_code == 403:
                self.stopped_sources.add(source_id)
                raise PolicyDenied("HTTP 403: source stopped")
            if response.status_code != 429:
                return response
            if retry == self.settings.max_429_retries:
                self.stopped_sources.add(source_id)
                raise PolicyDenied("HTTP 429 retries exhausted")
            retry_after = response.headers.get("Retry-After", "2")
            try:
                seconds = float(retry_after)
            except ValueError:
                try:
                    seconds = (
                        parsedate_to_datetime(retry_after) - datetime.now(UTC)
                    ).total_seconds()
                except (ValueError, TypeError):
                    seconds = self.settings.min_seconds_between_requests_per_domain
            self.sleep(max(0, seconds))
        raise PolicyDenied("Retry limit")

    def post_json(
        self, url: str, source_id: str, payload: Mapping[str, Any], authorization: str
    ) -> httpx.Response:
        check_url(url)
        self.check_robots(url, source_id)
        response = self.request(url, source_id, payload=payload, authorization=authorization)
        # Never forward a credential or payload to a redirect target.
        if response.is_redirect:
            raise PolicyDenied("Authenticated API redirect denied")
        response.raise_for_status()
        media_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        if media_type != "application/json":
            raise PolicyDenied("Expected a JSON API response")
        return response

    def check_robots(self, url: str, source_id: str) -> None:
        parsed = urlsplit(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        with self.lock_for("robots:" + origin):
            if origin not in self.robots:
                self.load_robots(origin, source_id)
        if not self.robots[origin].can_fetch(self.user_agent, url):
            raise PolicyDenied("Robots disallows URL")

    def load_robots(self, origin: str, source_id: str) -> None:
        robots_url = origin + "/robots.txt"
        try:
            for _ in range(10):
                response = self.request(robots_url, source_id)
                if response.is_redirect:
                    robots_url = urljoin(robots_url, response.headers["location"])
                    check_url(robots_url)
                    continue
                response.raise_for_status()
                if invalid_robots(response):
                    raise PolicyDenied("Invalid robots.txt")
                parser = RobotFileParser()
                parser.parse(response.text.splitlines())
                self.robots[origin] = parser
                return
            raise PolicyDenied("Robots redirect limit")
        except (httpx.HTTPError, PolicyDenied, KeyError) as exc:
            self.stopped_sources.add(source_id)
            logger.warning("Skipping source %s: robots unreadable", source_id)
            raise PolicyDenied("Robots unreadable: source skipped") from exc

    def get(
        self, url: str, source_id: str, allowed_types: tuple[str, ...] = TEXT_TYPES
    ) -> httpx.Response:
        for _ in range(10):
            check_url(url)
            self.check_robots(url, source_id)
            response = self.request(url, source_id)
            if response.is_redirect:
                url = urljoin(url, response.headers["location"])
                check_url(url)
                continue
            response.raise_for_status()
            content_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
            # Structured suffixes allow Atom and RSS but never images or Office documents.
            allowed = (
                content_type in allowed_types
                or ("text/" in allowed_types and content_type.startswith("text/"))
                or (
                    content_type.startswith("application/")
                    and any(
                        content_type.endswith(kind)
                        for kind in allowed_types
                        if kind.startswith("+")
                    )
                )
            )
            if not allowed:
                raise PolicyDenied("Only text content is allowed")
            return response
        raise PolicyDenied("Redirect limit")
