"""Synthetic reserved-domain responses for demos and network-free tests."""

import json
import re
from collections.abc import Callable
from html import unescape
from typing import Any

import httpx

from bc02.config import CommunitySettings, StrictModel
from bc02.connectors.base import QueryPlan, SourceConnector
from bc02.connectors.community import CommunityConnector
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
    "Đơn vị cũng công bố gói dịch vụ thai sản và gói hỗ trợ sinh sản mới. "
    "Không có dữ liệu cá nhân, khuyến nghị y khoa hoặc đề xuất chiến lược."
)
FIXTURE_SOURCES = [
    ("fixture_rss", "rss", "newsletter_website", "a.example.invalid"),
    ("fixture_web", "web_list", "web_crawl", "b.example.invalid"),
    ("fixture_naver", "naver", "search_engine", "c.example.invalid"),
    ("fixture_search", "web_search", "search_engine", "d.example.invalid"),
    ("fixture_community", "community", "social_community", "e.example.invalid"),
]


class FixtureSummaryModel:
    """Exercise summary generation in the offline dry run with synthetic headlines."""

    chat_model = "fixture-summary"
    cost = 0.0

    def request(
        self,
        prompt: str,
        schema: type[StrictModel],
        stage: str,
        max_output_tokens: int | None = None,
    ) -> dict[str, Any]:
        if stage == "chat_verification":
            indexes = {int(index) for index in re.findall(r'"index": (\d+)', prompt)}
            return {
                "checks": [
                    {"index": index, "supported": True, "problem": "none"}
                    for index in sorted(indexes)
                ]
            }
        stories = re.findall(
            r"\[([^\]]+)\](?:\n\[[^\]]+\])? Tin đã xuất bản[^\n]*\nTiêu đề: ([^\n]+)",
            prompt,
        )
        sentences = [
            {"text": unescape(title), "story_ids": [story], "flags": []}
            for story, title in stories[:3]
        ]
        if stage == "chat_market_summary":
            insights = [
                {
                    "claim": item["text"],
                    "reason": item["text"],
                    "story_ids": item["story_ids"],
                    "confidence": "Vừa",
                    "watch": "Diễn biến tuần sau.",
                    "flags": [],
                }
                for item in sentences
            ]
            thesis = sentences[0] if sentences else {"text": "", "story_ids": [], "flags": []}
            return {"thesis": thesis, "insights": insights, "summary": list(sentences)}
        return {"sentences": sentences}


# Public-post selectors for the synthetic community page; commenter rows are never selected.
COMMUNITY = CommunitySettings(
    mode="html",
    article_path_pattern=r"/question/[0-9]+",
    links_xpath='//a[@class="question-link"]',
    title_xpath='//h1[@class="question-title"]',
    body_xpath='//p[@class="question-body"]',
    date_xpath='//div[@class="question"]//time/@datetime',
)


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
    elif request.url.path == "/community":
        body = '<a class="question-link" href="/question/1">Fixture</a>'
        kind = "text/html"
    elif request.url.path == "/question/1":
        body = (
            '<div class="question"><h1 class="question-title">Fixture</h1>'
            f'<p class="question-body">{TEXT}</p><time datetime=""></time></div>'
        )
        kind = "text/html"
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
        "community": CommunityConnector,
    }
    return [
        (
            classes[kind](client),
            QueryPlan(
                sid,
                f"https://{host}/{kind}",
                community=COMMUNITY if kind == "community" else None,
            ),
            stream,
            host,
        )
        for sid, kind, stream, host in FIXTURE_SOURCES
    ]
