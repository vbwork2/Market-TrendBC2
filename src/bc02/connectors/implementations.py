"""Parse feeds, list pages and search results through the shared policy client."""

import json
import time
from collections.abc import Iterable
from datetime import UTC, datetime
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

import feedparser

from bc02.connectors.base import Candidate, FetchedDocument, FixtureConnector, QueryPlan
from bc02.pipeline.topics import contains_term
from bc02.policy.gate import PolicyClient


class RssConnector(FixtureConnector):
    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        response = self.client.get(plan.entry_url, plan.source_id)
        for entry in feedparser.parse(response.text).entries:
            if not entry.get("link"):
                continue
            yield Candidate(
                plan.source_id,
                str(entry.link),
                str(entry.get("title", "")),
                entry_date(entry.get("published_parsed") or entry.get("updated_parsed")),
                str(entry.get("summary", "")),
            )


def entry_date(value: time.struct_time | None) -> datetime | None:
    return datetime(*value[:6], tzinfo=UTC) if value else None


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self.href: str | None = None
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = next((value for key, value in attrs if key == "href"), None)
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.href is not None:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href is not None:
            self.links.append((self.href, " ".join(self.parts).strip()))
            self.href = None


class WebListConnector(FixtureConnector):
    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        response = self.client.get(plan.entry_url, plan.source_id)
        parser = LinkParser()
        parser.feed(response.text)
        seen: set[str] = set()
        hosts = plan.allowed_hosts or (urlsplit(plan.entry_url).hostname or "",)
        for link, title in parser.links:
            url = urljoin(str(response.url), link)
            parsed = urlsplit(url)
            if parsed.scheme not in {"http", "https"} or parsed.hostname not in hosts:
                continue
            if url in seen or (
                plan.keywords and not any(contains_term(title, term) for term in plan.keywords)
            ):
                continue
            seen.add(url)
            yield Candidate(plan.source_id, url, title or "[Chưa có thông tin]")


class NaverConnector(FixtureConnector):
    def __init__(self, client: PolicyClient) -> None:
        super().__init__(client)
        self.snippets: dict[str, str] = {}

    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        response = self.client.get(plan.entry_url, plan.source_id)
        for item in json.loads(response.text)["items"]:
            self.client.blocklist.check(item["link"])
            self.snippets[item["link"]] = item["description"]
            yield Candidate(plan.source_id, item["link"], item["title"])

    def fetch(self, candidate: Candidate) -> FetchedDocument:
        # Snippets are synthetic API responses; never fetch Naver Cafe full text.
        self.client.blocklist.check(candidate.url)
        return FetchedDocument(candidate, candidate.url, self.snippets[candidate.url], "text/plain")


class WebSearchConnector(NaverConnector):
    def fetch(self, candidate: Candidate) -> FetchedDocument:
        return FixtureConnector.fetch(self, candidate)
