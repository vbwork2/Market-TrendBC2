"""Fixture-only connector contracts; no production network access is exposed."""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from bc02.policy.gate import PolicyClient


@dataclass(frozen=True)
class QueryPlan:
    source_id: str
    entry_url: str
    keywords: tuple[str, ...] = ()


@dataclass(frozen=True)
class Candidate:
    source_id: str
    url: str
    title: str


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
