"""Public community posts, extracted from explicit fields without commenter identities."""

import json
import re
from collections.abc import Iterable
from dataclasses import replace
from datetime import datetime
from typing import Any
from urllib.parse import parse_qsl, quote, urlencode, urljoin, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

from lxml import etree, html

from bc02.config import CommunitySettings
from bc02.connectors.base import (
    Candidate,
    FetchedDocument,
    FixtureConnector,
    QueryPlan,
    SourceError,
)
from bc02.connectors.implementations import iso_date
from bc02.pipeline.topics import contains_term
from bc02.policy.gate import PolicyClient, check_url


def text_only(value: str) -> str:
    """Drop markup and identity widgets before any content enters persistent storage."""
    tree = html.fragment_fromstring(value, create_parent="div")
    for element in tree.xpath(
        ".//script | .//style | .//img | .//video | .//audio | .//iframe | "
        ".//*[@data-mention or @data-user-id] | "
        ".//a[contains(@href, '/users/') or contains(@href, '/members/') or "
        "contains(@href, '/profile/')]"
    ):
        element.drop_tree()
    return " ".join(tree.text_content().split())


def field(value: Any, path: str) -> Any:
    for key in path.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def selected_text(tree: Any, xpath: str) -> str:
    values = tree.xpath(xpath)
    if isinstance(values, str):
        return values.strip()
    if not isinstance(values, list) or len(values) != 1:
        raise SourceError("Community content selector must match exactly one field")
    value = values[0]
    return (
        text_only(etree.tostring(value, encoding="unicode"))
        if isinstance(value, etree._Element)
        else str(value).strip()
    )


def parse_post_date(value: str, settings: CommunitySettings) -> datetime | None:
    if not settings.date_format:
        return iso_date(value)
    try:
        parsed = datetime.strptime(" ".join(value.split()), settings.date_format)
    except ValueError:
        return None
    return parsed.replace(tzinfo=ZoneInfo(settings.date_timezone))


class CommunityConnector(FixtureConnector):
    def __init__(self, client: PolicyClient) -> None:
        super().__init__(client)
        self.settings: CommunitySettings | None = None
        self.hosts: tuple[str, ...] = ()
        self.posts: dict[str, FetchedDocument] = {}

    def allowed(self, url: str) -> bool:
        assert self.settings is not None
        parsed = urlsplit(url)
        query_ok = (
            bool(re.fullmatch(self.settings.article_query_pattern, parsed.query))
            if self.settings.article_query_keys
            else not parsed.query
        )
        allowed = (
            parsed.hostname in self.hosts
            and bool(re.fullmatch(self.settings.article_path_pattern, parsed.path))
            and query_ok
            and not parsed.fragment
        )
        if allowed:
            check_url(url)
        return allowed

    def article_url(self, url: str) -> str:
        """Drop list state such as page or search terms; keep only the post's own keys."""
        assert self.settings is not None
        keys = self.settings.article_query_keys
        parsed = urlsplit(url)
        params = dict(parse_qsl(parsed.query))
        if not keys or any(key not in params for key in keys):
            return url
        query = urlencode([(key, params[key]) for key in keys])
        return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, query, ""))

    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        if plan.community is None:
            raise SourceError("Community extraction settings missing")
        self.settings = plan.community
        self.hosts = plan.allowed_hosts or (urlsplit(plan.entry_url).hostname or "",)
        response = self.client.get(plan.entry_url, plan.source_id)
        tree = html.fromstring(response.text)
        if self.settings.mode == "embedded_json":
            yield from self.embedded_posts(plan, tree, str(response.url))
            return
        for node in tree.xpath(self.settings.links_xpath):
            if not isinstance(node, etree._Element):
                raise SourceError("Community link selector must return elements")
            url = self.article_url(urljoin(str(response.url), node.get("href", "")))
            if not self.allowed(url):
                continue
            # List anchors contain only the question excerpt, never the surrounding user row.
            title = text_only(etree.tostring(node, encoding="unicode"))
            if plan.keywords and not any(contains_term(title, term) for term in plan.keywords):
                continue
            yield Candidate(plan.source_id, url, title or "[Chưa có thông tin]")

    def embedded_posts(self, plan: QueryPlan, tree: Any, base_url: str) -> Iterable[Candidate]:
        assert self.settings is not None
        try:
            payload = json.loads(selected_text(tree, self.settings.script_xpath))
        except (json.JSONDecodeError, TypeError) as exc:
            raise SourceError("Community page has invalid embedded JSON") from exc
        items = field(payload, self.settings.items_path)
        if not isinstance(items, list):
            raise SourceError("Community post list missing")
        parsed = urlsplit(base_url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        for item in items:
            if not isinstance(item, dict):
                continue
            values = [
                field(item, key)
                for key in (
                    self.settings.title_field,
                    self.settings.body_field,
                    self.settings.slug_field,
                    self.settings.community_field,
                    self.settings.date_field,
                )
            ]
            if not all(isinstance(value, str) for value in values):
                continue
            title, body, slug, community, date = (str(value) for value in values)
            title, body = text_only(title), text_only(body)
            url = self.settings.url_template.format(
                origin=origin, community=quote(community, safe=""), slug=quote(slug, safe="")
            )
            if not self.allowed(url):
                continue
            # Copy only approved scalar fields; author, user, photos and replies are never kept.
            published = iso_date(date)
            candidate = Candidate(
                plan.source_id,
                url,
                title or "[Chưa có thông tin]",
                published,
                body,
                "community_published" if published else "missing",
            )
            self.posts[url] = FetchedDocument(candidate, url, body, "text/plain")
            yield candidate

    def fetch(self, candidate: Candidate) -> FetchedDocument:
        if self.settings is None or not self.allowed(candidate.url):
            raise SourceError("Community article is outside the configured paths")
        if self.settings.mode == "embedded_json":
            # Content came from a public list response; the article path must also permit access.
            self.client.check_robots(candidate.url, candidate.source_id)
            if candidate.url not in self.posts:
                raise SourceError("Community post no longer present in the public listing")
            return self.posts[candidate.url]
        response = self.client.get(candidate.url, candidate.source_id)
        if not self.allowed(str(response.url)):
            raise SourceError("Community redirect is outside the configured article paths")
        tree = html.fromstring(response.text)
        # Read the date and title first: on some boards they sit in the author line, which is
        # removed below together with replies so no identity reaches the stored text.
        raw_date = selected_text(tree, self.settings.date_xpath)
        title = selected_text(tree, self.settings.title_xpath)
        for xpath in self.settings.exclude_xpaths:
            for element in tree.xpath(xpath):
                if isinstance(element, etree._Element):
                    element.drop_tree()
        body = selected_text(tree, self.settings.body_xpath)
        published = parse_post_date(raw_date, self.settings)
        updated = replace(
            candidate,
            title=title or "[Chưa có thông tin]",
            published=published,
            date_source="community_published" if published else "missing",
        )
        return FetchedDocument(updated, str(response.url), body, "text/plain")
