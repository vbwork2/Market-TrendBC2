"""Fail closed on policy errors, including every redirect and robots request."""

import ipaddress
import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx

from bc02.config import Crawler

logger = logging.getLogger(__name__)


class PolicyDenied(RuntimeError):
    pass


def is_public_host(host: str) -> bool:
    # Links come from untrusted pages, so never reach loopback, LAN or container hosts.
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        return "." in host and not host.endswith((".localhost", ".local", ".internal"))


class Blocklist:
    def __init__(self, path: Path) -> None:
        self.domains = {
            line.strip().lower().rstrip(".")
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }

    def check(self, url: str) -> None:
        parsed = urlsplit(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if parsed.scheme not in {"http", "https"} or not host or parsed.username:
            raise PolicyDenied("Invalid public HTTP URL")
        if not is_public_host(host):
            raise PolicyDenied(f"Non-public host: {host}")
        if any(host == item or host.endswith("." + item) for item in self.domains):
            raise PolicyDenied(f"Blocked domain: {host}")


class PolicyClient:
    def __init__(
        self,
        client: httpx.Client,
        blocklist: Blocklist,
        settings: Crawler,
        contact: str = "",
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        contact = contact.strip()
        if contact and "@" not in contact:
            raise ValueError("CONTACT_EMAIL must be an email address when provided")
        self.client = client
        self.blocklist = blocklist
        self.settings = settings
        self.user_agent = f"BC02/0.1 (contact: {contact})" if contact else "BC02/0.1"
        self.sleep = sleep
        self.clock = clock
        self.last_request: dict[str, float] = {}
        self.stopped_sources: set[str] = set()
        self.robots: dict[str, RobotFileParser] = {}

    def request(self, url: str, source_id: str) -> httpx.Response:
        self.blocklist.check(url)
        if source_id in self.stopped_sources:
            raise PolicyDenied("Source stopped")
        host = urlsplit(url).hostname or ""
        for retry in range(self.settings.max_429_retries + 1):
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
            try:
                response = self.client.get(
                    url, headers={"User-Agent": self.user_agent}, follow_redirects=False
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

    def check_robots(self, url: str, source_id: str) -> None:
        parsed = urlsplit(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self.robots:
            robots_url = origin + "/robots.txt"
            try:
                for _ in range(10):
                    response = self.request(robots_url, source_id)
                    if response.is_redirect:
                        robots_url = urljoin(robots_url, response.headers["location"])
                        self.blocklist.check(robots_url)
                        continue
                    response.raise_for_status()
                    if not response.text.strip() or "<html" in response.text.lower():
                        raise PolicyDenied("Invalid robots.txt")
                    parser = RobotFileParser()
                    parser.parse(response.text.splitlines())
                    self.robots[origin] = parser
                    break
                else:
                    raise PolicyDenied("Robots redirect limit")
            except (httpx.HTTPError, PolicyDenied, KeyError) as exc:
                self.stopped_sources.add(source_id)
                logger.warning("Skipping source %s: robots unreadable", source_id)
                raise PolicyDenied("Robots unreadable: source skipped") from exc
        if not self.robots[origin].can_fetch(self.user_agent, url):
            raise PolicyDenied("Robots disallows URL")

    def get(self, url: str, source_id: str) -> httpx.Response:
        for _ in range(10):
            self.blocklist.check(url)
            self.check_robots(url, source_id)
            response = self.request(url, source_id)
            if response.is_redirect:
                url = urljoin(url, response.headers["location"])
                self.blocklist.check(url)
                continue
            response.raise_for_status()
            content_type = response.headers.get("content-type", "").lower()
            if not any(kind in content_type for kind in ("text/", "json", "xml")):
                raise PolicyDenied("Only text content is allowed")
            return response
        raise PolicyDenied("Redirect limit")
