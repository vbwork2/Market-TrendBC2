"""Synthetic reserved-domain responses for demos and network-free tests."""

import json
from collections.abc import Callable

import httpx

from bc02.connectors.base import QueryPlan, SourceConnector
from bc02.connectors.implementations import (
    NaverConnector,
    RssConnector,
    WebListConnector,
    WebSearchConnector,
)
from bc02.policy.gate import PolicyClient

TEXT = (
    "Bản tin giả lập: một đơn vị giới thiệu gói lưu trú và chăm sóc mẹ sau sinh.\n"
    "Đây là dữ liệu tổng hợp để kiểm tra phần mềm, không mô tả một doanh nghiệp thật. "
    "Bài mẫu đề cập dịch vụ ở cữ, phục hồi sau sinh và mô hình hỗ trợ tại nhà. "
    "Không có dữ liệu cá nhân, khuyến nghị y khoa hoặc đề xuất chiến lược."
)
FIXTURE_SOURCES = [
    ("fixture_rss", "rss", "newsletter_website", "a.example.invalid"),
    ("fixture_web", "web_list", "web_crawl", "b.example.invalid"),
    ("fixture_naver", "naver", "search_engine", "c.example.invalid"),
    ("fixture_search", "web_search", "search_engine", "d.example.invalid"),
]


def handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/robots.txt":
        return httpx.Response(
            200, text="User-agent: *\nAllow: /", headers={"content-type": "text/plain"}
        )
    if request.url.path == "/article":
        return httpx.Response(200, text=TEXT, headers={"content-type": "text/plain"})
    url = f"https://{request.url.host}/article"
    if request.url.path == "/rss":
        body = (
            '<rss version="2.0"><channel><title>Fixture</title>'
            f"<item><title>Fixture</title><link>{url}</link></item></channel></rss>"
        )
        kind = "application/xml"
    elif request.url.path == "/web_list":
        body, kind = '<a href="/article">Fixture</a>', "text/html"
    elif request.url.path in {"/naver", "/web_search"}:
        body = json.dumps({"items": [{"link": url, "title": "Fixture", "description": TEXT}]})
        kind = "application/json"
    else:
        raise AssertionError(f"Unexpected fixture URL: {request.url}")
    return httpx.Response(200, text=body, headers={"content-type": kind})


def connectors(client: PolicyClient) -> list[tuple[SourceConnector, QueryPlan, str, str]]:
    classes: dict[str, Callable[[PolicyClient], SourceConnector]] = {
        "rss": RssConnector,
        "web_list": WebListConnector,
        "naver": NaverConnector,
        "web_search": WebSearchConnector,
    }
    return [
        (classes[kind](client), QueryPlan(sid, f"https://{host}/{kind}"), stream, host)
        for sid, kind, stream, host in FIXTURE_SOURCES
    ]
