"""Publication dates, extraction fixtures and policy-denied source diagnostics."""

import json
from datetime import UTC, datetime

import httpx
import pytest

from bc02.config import load_config
from bc02.connectors.base import QueryPlan
from bc02.connectors.implementations import RssConnector, entry_date
from bc02.pipeline.processing import extract, page_metadata
from bc02.pipeline.source_audit import audit_sources
from bc02.policy.gate import PolicyClient


def test_atom_updated_is_not_mislabeled_publication():
    config = load_config()

    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(
            200,
            text=(
                '<feed xmlns="http://www.w3.org/2005/Atom"><title>News</title><entry>'
                '<id>a</id><title>Postpartum care</title><link href="https://news.invalid/a"/>'
                "<updated>2026-11-01T12:00:00Z</updated></entry></feed>"
            ),
            headers={"content-type": "application/atom+xml"},
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = PolicyClient(http, config.pipeline.crawler, sleep=lambda _: None)
        item = list(RssConnector(client).discover(QueryPlan("rss", "https://news.invalid/feed")))[0]
    assert item.date_source == "feed_updated"
    assert entry_date((2026, 13, 1, 0, 0, 0)) is None


def test_feed_title_escaped_twice_is_decoded():
    config = load_config()

    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(
            200,
            text=(
                '<rss version="2.0"><channel><title>News</title><item>'
                "<title>Chăm s&amp;oacute;c sau sinh</title>"
                "<link>https://news.invalid/a</link></item></channel></rss>"
            ),
            headers={"content-type": "application/rss+xml"},
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = PolicyClient(http, config.pipeline.crawler, sleep=lambda _: None)
        item = list(RssConnector(client).discover(QueryPlan("rss", "https://news.invalid/feed")))[0]
    assert item.title == "Chăm sóc sau sinh"


def test_html_dates_ignore_modified_and_comment_dates():
    html = """<html><head><title>Article title</title>
    <meta property="article:modified_time" content="2026-11-05T08:00:00Z">
    <script type="application/ld+json">{"@graph":[
      {"@type":"Comment","datePublished":"2026-11-06T00:00:00Z"},
      {"@type":"NewsArticle","datePublished":"2026-11-01T07:00:00+07:00",
       "comment":{"datePublished":"2026-11-04T00:00:00Z"}}]}</script></head></html>"""
    metadata = page_metadata(html)
    assert metadata["published"] == datetime(2026, 11, 1, tzinfo=UTC)
    assert metadata["title"] == "Article title"
    assert metadata["modified"] == datetime(2026, 11, 5, 8, tzinfo=UTC)
    only_modified = page_metadata('<meta property="article:modified_time" content="2026-11-05">')
    assert only_modified["published"] is None
    assert page_metadata('<meta name="date" content="bad">')["published"] is None


@pytest.mark.parametrize(
    "language,phrase",
    [
        ("vi", "Trung tâm ở cữ khai trương dịch vụ chăm sóc sau sinh cho các gia đình."),
        ("en", "A new postpartum care center opens for local families and their children."),
        ("ja", "産後ケア施設の新しいサービスが地域の家族に提供されます。"),
        ("ko", "산후조리원의 새로운 서비스가 지역 가족에게 제공됩니다."),
        ("zh", "月子中心推出新的产后护理服务，为当地家庭提供专业支持。"),
    ],
)
def test_extraction_fixture_preserves_each_language_without_comments(language, phrase):
    body = f"<html><body><article><p>{phrase * 8}</p></article></body></html>"
    text = extract(body, "text/html", language, load_config())
    assert phrase in text and "<" not in text


def test_source_audit_respects_robots_and_records_missing_dates_without_text(tmp_path):
    config = load_config()
    config.pipeline.evaluation.output_dir = tmp_path
    config.pipeline.evaluation.audit_source_ids = ["cdc_newsroom", "nhk_society"]
    requested = []

    def handler(request):
        requested.append(str(request.url))
        if request.url.path == "/robots.txt":
            return httpx.Response(
                200,
                text="User-agent: *\nDisallow: /"
                if request.url.host == "www3.nhk.or.jp"
                else "User-agent: *\nAllow: /",
            )
        return httpx.Response(
            200,
            text='<rss version="2.0"><channel><title>F</title></channel></rss>',
            headers={"content-type": "text/xml"},
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        output = audit_sources(
            config, PolicyClient(http, config.pipeline.crawler, sleep=lambda _: None)
        )
    report = json.loads((output / "summary.json").read_text(encoding="utf-8"))
    assert report["sources"][0]["entries"] == 0
    assert report["sources"][1]["state"] == "blocked_or_failed"
    assert not any("cat1.xml" in url for url in requested)


def test_audit_cannot_be_used_to_add_sources_or_collect_communities(tmp_path):
    config = load_config()
    config.pipeline.evaluation.output_dir = tmp_path
    config.pipeline.evaluation.audit_source_ids = ["unapproved-source"]
    with httpx.Client(
        transport=httpx.MockTransport(lambda _: pytest.fail("No network expected"))
    ) as http:
        with pytest.raises(ValueError, match="existing, enabled RSS"):
            audit_sources(config, PolicyClient(http, config.pipeline.crawler))
