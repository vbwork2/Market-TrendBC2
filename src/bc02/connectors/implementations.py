"""Parse local feed, list and search fixtures through the shared policy client."""

import json
from collections.abc import Iterable
from html.parser import HTMLParser
from urllib.parse import urljoin

import feedparser

from bc02.connectors.base import Candidate, FetchedDocument, FixtureConnector, QueryPlan
from bc02.policy.gate import PolicyClient


class RssConnector(FixtureConnector):
    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        response = self.client.get(plan.entry_url, plan.source_id)
        for entry in feedparser.parse(response.text).entries:
            yield Candidate(plan.source_id, str(entry.link), str(entry.title))


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.links.extend(value for key, value in attrs if key == "href" and value)


class WebListConnector(FixtureConnector):
    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        response = self.client.get(plan.entry_url, plan.source_id)
        parser = LinkParser()
        parser.feed(response.text)
        for link in parser.links:
            yield Candidate(plan.source_id, urljoin(str(response.url), link), "Fixture article")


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
