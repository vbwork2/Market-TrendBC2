"""Parse feeds, sitemaps, list pages and search results through the shared policy client."""

import html
import json
import time
from collections.abc import Iterable
from datetime import UTC, datetime
from html.parser import HTMLParser
from typing import Any
from urllib.parse import parse_qs, urljoin, urlsplit

import feedparser
from lxml import etree

from bc02.connectors.base import (
    Candidate,
    FetchedDocument,
    FixtureConnector,
    QueryPlan,
    SourceError,
)
from bc02.pipeline.topics import contains_term
from bc02.policy.gate import PolicyClient, check_url


def unwrap(link: str, param: str | None) -> str:
    """Target of a search engine's click-tracking link, or the link itself."""
    if not param:
        return link
    values = parse_qs(urlsplit(link).query).get(param)
    if values and values[0].startswith(("http://", "https://")):
        return values[0]
    return link


class RssConnector(FixtureConnector):
    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        response = self.client.get(plan.entry_url, plan.source_id)
        parsed = feedparser.parse(response.text)
        # An HTML "Access denied" page parses to zero entries; it is not an empty feed.
        if not parsed.get("version") and not parsed.entries:
            raise SourceError("Response is not an RSS or Atom feed")
        for entry in parsed.entries:
            if not entry.get("link"):
                continue
            # FeedParserDict.get may alias updated_parsed to published_parsed.
            published = entry_date(dict(entry).get("published_parsed"))
            updated = entry_date(dict(entry).get("updated_parsed"))
            yield Candidate(
                plan.source_id,
                unwrap(str(entry.link), plan.unwrap_param),
                # Some feeds escape entities twice, leaving "&oacute;" in the parsed title.
                html.unescape(str(entry.get("title", ""))),
                published or updated,
                str(entry.get("summary", "")),
                "feed_published" if published else "feed_updated" if updated else "",
            )


def entry_date(value: time.struct_time | None) -> datetime | None:
    try:
        return datetime(*value[:6], tzinfo=UTC) if value else None
    except (ValueError, TypeError, OverflowError):
        return None


def iso_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.strip())
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


# Untrusted XML: no entity expansion, no network, no oversized trees.
XML_PARSER = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False)


def local(tag: Any) -> str:
    return str(tag).rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def child_text(node: Any, name: str, parent: str | None = None) -> str | None:
    """First text of `name` directly under `node`, or under a nested `parent` element."""
    items = node if parent is None else node.iter()
    for item in items:
        if local(item.tag) != name or not item.text:
            continue
        if parent is None or local(item.getparent().tag) == parent:
            return str(item.text).strip()
    return None


class SitemapConnector(FixtureConnector):
    """Article URLs from a sitemap or sitemap index, newest child sitemaps first."""

    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        pending, read = [plan.entry_url], 0
        while pending and read <= plan.max_sitemaps:
            url = pending.pop(0)
            response = self.client.get(url, plan.source_id)
            read += 1
            try:
                root = etree.fromstring(response.content, XML_PARSER)
            except etree.XMLSyntaxError as exc:
                raise SourceError("Response is not a sitemap") from exc
            kind = local(root.tag)
            if kind == "sitemapindex":
                children = [
                    (child_text(node, "lastmod") or "", child_text(node, "loc") or "")
                    for node in root
                    if local(node.tag) == "sitemap"
                ]
                if plan.child_paths:
                    children = [
                        child
                        for child in children
                        if any(part in child[1] for part in plan.child_paths)
                    ]
                children.sort(reverse=True)
                pending.extend(loc for _, loc in children[: plan.max_sitemaps] if loc)
                continue
            if kind != "urlset":
                raise SourceError("Response is not a sitemap")
            yield from self.entries(plan, root)

    def entries(self, plan: QueryPlan, root: Any) -> Iterable[Candidate]:
        for node in root:
            loc = child_text(node, "loc")
            if not loc or (
                plan.include_paths
                and not any(part in urlsplit(loc).path for part in plan.include_paths)
            ):
                continue
            news = iso_date(child_text(node, "publication_date", "news"))
            modified = iso_date(child_text(node, "lastmod"))
            yield Candidate(
                plan.source_id,
                loc,
                child_text(node, "title", "news") or "",
                news or modified,
                "",
                "sitemap_news" if news else "sitemap_lastmod" if modified else "",
            )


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


def list_candidates(plan: QueryPlan, base_url: str, html: str) -> Iterable[Candidate]:
    """Links on a list page that stay on the source hosts and match a discovery keyword."""
    parser = LinkParser()
    parser.feed(html)
    seen: set[str] = set()
    hosts = plan.allowed_hosts or (urlsplit(plan.entry_url).hostname or "",)
    for link, title in parser.links:
        url = urljoin(base_url, link)
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"} or parsed.hostname not in hosts:
            continue
        if url in seen or (
            plan.keywords and not any(contains_term(title, term) for term in plan.keywords)
        ):
            continue
        seen.add(url)
        yield Candidate(plan.source_id, url, title or "[Chưa có thông tin]")


class WebListConnector(FixtureConnector):
    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        response = self.client.get(plan.entry_url, plan.source_id)
        yield from list_candidates(plan, str(response.url), response.text)


class NaverConnector(FixtureConnector):
    def __init__(self, client: PolicyClient) -> None:
        super().__init__(client)
        self.snippets: dict[str, str] = {}

    def discover(self, plan: QueryPlan) -> Iterable[Candidate]:
        response = self.client.get(plan.entry_url, plan.source_id)
        for item in json.loads(response.text)["items"]:
            check_url(item["link"])
            self.snippets[item["link"]] = item["description"]
            yield Candidate(plan.source_id, item["link"], item["title"])

    def fetch(self, candidate: Candidate) -> FetchedDocument:
        # Snippets are synthetic API responses; never fetch Naver Cafe full text.
        check_url(candidate.url)
        return FetchedDocument(candidate, candidate.url, self.snippets[candidate.url], "text/plain")


class WebSearchConnector(NaverConnector):
    def fetch(self, candidate: Candidate) -> FetchedDocument:
        return FixtureConnector.fetch(self, candidate)
