"""Connector contracts; every request goes through the shared policy client."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from bc02.config import CommunitySettings
from bc02.policy.gate import PolicyClient


class SourceError(RuntimeError):
    """The source answered, but not with the document its connector expects."""


@dataclass(frozen=True)
class QueryPlan:
    source_id: str
    entry_url: str
    keywords: tuple[str, ...] = ()
    allowed_hosts: tuple[str, ...] = ()
    unwrap_param: str | None = None
    include_paths: tuple[str, ...] = ()
    max_sitemaps: int = 1
    child_paths: tuple[str, ...] = ()
    community: CommunitySettings | None = None
    term: str = ""
    since: datetime | None = None


@dataclass(frozen=True)
class Candidate:
    source_id: str
    url: str
    title: str
    published: datetime | None = None
    summary: str = ""
    # Where `published` came from: feed_published, feed_updated, sitemap_news, sitemap_lastmod.
    date_source: str = ""


@dataclass(frozen=True)
class FetchedDocument:
    candidate: Candidate
    url: str
    content: str
    content_type: str


class SourceConnector(Protocol):
    def discover(self, plan: QueryPlan) -> Iterable[Candidate]: ...
    def fetch(self, candidate: Candidate) -> FetchedDocument: ...


class FixtureConnector:
    def __init__(self, client: PolicyClient) -> None:
        self.client = client

    def fetch(self, candidate: Candidate) -> FetchedDocument:
        response = self.client.get(candidate.url, candidate.source_id)
        return FetchedDocument(
            candidate, str(response.url), response.text, response.headers["content-type"]
        )
