"""Tavily search metadata, with a query budget shared by one collection run."""

import logging
import threading
from collections.abc import Iterable

from bc02.config import WebSearchSettings
from bc02.connectors.base import Candidate, FixtureConnector, QueryPlan, SourceError
from bc02.connectors.implementations import iso_date
from bc02.policy.gate import PolicyClient

TAVILY_ENDPOINT = "https://api.tavily.com/search"
logger = logging.getLogger(__name__)


class SearchBudgetReached(SourceError):
    pass


class TavilySearch(FixtureConnector):
    def __init__(
        self, client: PolicyClient, api_key: str, settings: WebSearchSettings, warning_rate: float
    ) -> None:
        super().__init__(client)
        self.api_key = api_key
        self.settings = settings
        self.warning_rate = warning_rate
        self.queries = 0
        self.lock = threading.Lock()

    def reserve_query(self) -> bool:
        with self.lock:
            limit = self.settings.max_queries_per_run
            if self.queries >= limit:
                return False
            self.queries += 1
            if self.queries - 1 <= limit * self.warning_rate < self.queries:
                logger.warning("Tavily query budget: %d/%d reserved", self.queries, limit)
            return True

    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        if not self.reserve_query():
            raise SearchBudgetReached("Tavily query budget exhausted")
        payload: dict[str, str | int | bool] = {
            "query": plan.term,
            "topic": "news",
            "search_depth": "basic",
            "max_results": self.settings.max_results,
            "include_published_date": True,
            "include_answer": False,
            "include_raw_content": False,
            "include_images": False,
            "auto_parameters": False,
        }
        if plan.since is not None:
            payload["start_date"] = plan.since.date().isoformat()
        response = self.client.post_json(
            TAVILY_ENDPOINT, plan.source_id, payload, f"Bearer {self.api_key}"
        )
        try:
            result = response.json()
        except ValueError as exc:
            raise SourceError("Invalid Tavily search response") from exc
        if not isinstance(result, dict) or not isinstance(result.get("results"), list):
            raise SourceError("Invalid Tavily search response")
        for item in result["results"][: self.settings.max_results]:
            if not isinstance(item, dict) or not isinstance(item.get("url"), str):
                continue
            published = item.get("published_date")
            when = iso_date(published) if isinstance(published, str) else None
            title = item.get("title")
            snippet = item.get("content")
            yield Candidate(
                plan.source_id,
                item["url"],
                title[:500] if isinstance(title, str) else "",
                when,
                snippet[:1000] if isinstance(snippet, str) else "",
                "search_published" if when else "",
            )
