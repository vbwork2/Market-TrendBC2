"""Public community adapters store approved post fields and fail closed on layout changes."""

import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_collect import collect, setup, source

from bc02.config import load_config
from bc02.db.models import CrawlRun, CrawlUrl, RawDocument

ORIGIN = "https://community.example.invalid"
BODY = "Dịch vụ chăm sóc sau sinh tại nhà có gói mới cho mẹ sau sinh. " * 8
HTML_SETTINGS = {
    "mode": "html",
    "article_path_pattern": r"/question/[0-9]+",
    "links_xpath": '//a[@class="question-link"]',
    "title_xpath": '//h1[@class="question-title"]',
    "body_xpath": '//p[@class="question-body"]',
    "date_xpath": '//div[@class="question"]//time/@datetime',
}
JSON_SETTINGS = {
    "mode": "embedded_json",
    "article_path_pattern": r"/community/[^/]+/[^/]+/",
    "script_xpath": '//script[@id="__NEXT_DATA__"]/text()',
    "items_path": "props.pageProps.posts",
    "title_field": "title",
    "body_field": "description",
    "date_field": "createdDate",
    "slug_field": "slug",
    "community_field": "community.slug",
    "url_template": "{origin}/community/{community}/{slug}/",
}


def community_source(settings=None):
    return source(
        id="public_community",
        connector="community",
        group="parent_communities",
        stream="social_community",
        url=ORIGIN + "/list",
        allowed_hosts=["community.example.invalid"],
        community=HTML_SETTINGS if settings is None else settings,
    )


def html_transport(body=BODY, robots="User-agent: *\nDisallow:"):
    def handle(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text=robots)
        if request.url.path == "/list":
            page = '<a class="question-link" href="/question/1">Chăm sóc sau sinh</a>'
        elif request.url.path == "/question/1":
            date = (datetime.now(UTC) - timedelta(days=1)).isoformat()
            page = (
                f'<div class="question"><h1 class="question-title">Gói ở cữ mới</h1>'
                f'<p class="question-body">{body}</p><time datetime="{date}"></time></div>'
                '<p class="question-author">private-author-id</p>'
                '<section class="answers">private-commenter-name private-avatar-url</section>'
            )
        else:
            raise AssertionError(f"Unexpected URL: {request.url}")
        return httpx.Response(200, text=page, headers={"content-type": "text/html"})

    return handle


def test_html_community_keeps_only_question_and_original_metadata(engine, tmp_path):
    root = setup(tmp_path, sources=[community_source()])
    collect(engine, root, tmp_path, html_transport())
    with Session(engine) as session:
        doc = session.scalars(select(RawDocument)).one()
        assert doc.text == BODY.strip()
        assert doc.details["title"] == "Gói ở cữ mới"
        assert doc.details["published"] and doc.details["date_source"] == "community_published"
        assert "private-" not in doc.text + json.dumps(doc.details)
        link = session.scalars(select(CrawlUrl)).one()
        assert link.published is not None and link.status == "stored"


# Long enough for prefilter.min_chars (200 characters).
PTT_POST = "請問大家住月子中心的費用大概多少？比較了三家月子中心，想知道服務差異。" * 8


def ptt_transport(date_text: str):
    def handle(request):
        path = request.url.path
        if path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /bbs/*/manage")
        if path == "/bbs/BabyMother/search":
            page = (
                '<div class="r-ent"><div class="title">'
                '<a href="/bbs/BabyMother/M.1762700000.A.1B2.html">[月子] 月子中心費用</a>'
                '</div><div class="meta"><div class="author">private-list-author</div></div></div>'
            )
        elif path == "/bbs/BabyMother/M.1762700000.A.1B2.html":
            page = (
                '<div id="main-content">'
                '<div class="article-metaline"><span class="article-meta-tag">作者</span>'
                '<span class="article-meta-value">private-author-id (nick)</span></div>'
                '<div class="article-metaline-right"><span class="article-meta-tag">看板</span>'
                '<span class="article-meta-value">BabyMother</span></div>'
                '<div class="article-metaline"><span class="article-meta-tag">標題</span>'
                '<span class="article-meta-value">[月子] 月子中心費用</span></div>'
                '<div class="article-metaline"><span class="article-meta-tag">時間</span>'
                f'<span class="article-meta-value">{date_text}</span></div>'
                f"{PTT_POST}\n--\n"
                '<span class="f2">※ 發信站: 批踢踢實業坊(ptt.cc), 來自: 203.0.113.7</span>'
                '<div class="push"><span class="push-userid">private-pusher</span>'
                '<span class="push-content">: private push text</span></div>'
                "</div>"
            )
        else:
            raise AssertionError(f"Unexpected URL: {request.url}")
        return httpx.Response(200, text=page, headers={"content-type": "text/html"})

    return handle


def ptt_source() -> dict:
    configured = next(s for s in load_config().sources.sources if s.id == "ptt_babymother")
    # One search page is enough for the fixture.
    return {
        **configured.model_dump(exclude_none=True),
        "id": "ptt_fixture",
        "page_url": None,
        "max_pages": 1,
    }


def test_ptt_post_keeps_opening_text_without_author_ip_or_pushes(engine, tmp_path):
    from zoneinfo import ZoneInfo

    posted = datetime.now(ZoneInfo("Asia/Taipei")) - timedelta(days=1)
    source_config = {k: v for k, v in ptt_source().items() if v is not None}
    root = setup(tmp_path, sources=[source_config])
    collect(engine, root, tmp_path, ptt_transport(posted.strftime("%a %b %d %H:%M:%S %Y")))
    with Session(engine) as session:
        doc = session.scalars(select(RawDocument)).one()
        assert PTT_POST in doc.text
        assert doc.details["title"] == "[月子] 月子中心費用"
        stored = datetime.fromisoformat(doc.details["published"])
        assert abs(stored - posted.replace(microsecond=0)) < timedelta(seconds=1)
        everything = doc.text + json.dumps(doc.details, ensure_ascii=False)
        # No account IDs, commenter names, push text or IP addresses are stored.
        assert "private-" not in everything and "203.0.113.7" not in everything
        assert "作者" not in doc.text and "發信站" not in doc.text


def test_ptt_unreadable_date_is_missing_not_guessed(engine, tmp_path):
    source_config = {k: v for k, v in ptt_source().items() if v is not None}
    root = setup(tmp_path, sources=[source_config])
    collect(engine, root, tmp_path, ptt_transport("yesterday afternoon"))
    with Session(engine) as session:
        doc = session.scalars(select(RawDocument)).one()
        assert doc.details["published"] is None and doc.details["date_source"] == "missing"


@pytest.mark.parametrize("broken", ["missing", "multiple"])
def test_html_layout_change_never_falls_back_to_whole_page(engine, tmp_path, broken):
    settings = {**HTML_SETTINGS, "body_xpath": "//missing" if broken == "missing" else "//p"}
    root = setup(tmp_path, sources=[community_source(settings)])
    run_id = collect(engine, root, tmp_path, html_transport())
    with Session(engine) as session:
        assert not list(session.scalars(select(RawDocument)))
        assert session.get(CrawlRun, run_id).metrics["sources"]["public_community"]["failed"] == 1


def json_transport(robots="User-agent: *\nDisallow:", age=1, shape="valid"):
    def handle(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text=robots)
        assert request.url.path == "/list", "Embedded posts must not fetch profiles or replies"
        item = {
            "title": "Chăm sóc sau sinh",
            "description": f"<p>{BODY}</p>"
            '<a href="/users/hidden-id">private-mention</a><img alt="private-avatar" src="secret">'
            "<script>private-script</script>",
            "slug": "post-one",
            "community": {"slug": "postpartum"},
            "createdDate": (datetime.now(UTC) - timedelta(days=age)).isoformat(),
            "author": {"id": "private-author-id", "name": "private-author-name"},
            "comments": [{"user": {"id": "private-commenter-id"}, "body": "private-comment"}],
        }
        payload = {"props": {"pageProps": {"posts": [item]}}} if shape == "valid" else {}
        page = (
            '<script id="__NEXT_DATA__" type="application/json">'
            + json.dumps(payload).replace("<", "\\u003c")
            + "</script>"
        )
        return httpx.Response(200, text=page, headers={"content-type": "text/html"})

    return handle


def test_embedded_community_copies_no_author_comment_or_image_fields(engine, tmp_path):
    root = setup(tmp_path, sources=[community_source(JSON_SETTINGS)])
    collect(engine, root, tmp_path, json_transport())
    with Session(engine) as session:
        doc = session.scalars(select(RawDocument)).one()
        assert doc.text == BODY.strip()
        assert doc.canonical_url == ORIGIN + "/community/postpartum/post-one/"
        assert "private-" not in doc.text + json.dumps(doc.details)
    exported = "".join(
        path.read_text(encoding="utf-8") for path in (tmp_path / "out").glob("*.jsonl")
    )
    assert "private-" not in exported


@pytest.mark.parametrize("mode", ["html", "embedded_json"])
def test_community_post_robots_denial_blocks_storage(engine, tmp_path, mode):
    settings = HTML_SETTINGS if mode == "html" else JSON_SETTINGS
    path = "/question/" if mode == "html" else "/community/"
    robots = f"User-agent: *\nDisallow: {path}"
    root = setup(tmp_path, sources=[community_source(settings)])
    transport = html_transport(robots=robots) if mode == "html" else json_transport(robots=robots)
    collect(engine, root, tmp_path, transport)
    with Session(engine) as session:
        assert not list(session.scalars(select(RawDocument)))
        assert session.scalars(select(CrawlUrl)).one().status == "denied"


def test_community_embedded_date_rejects_old_posts(engine, tmp_path):
    root = setup(tmp_path, sources=[community_source(JSON_SETTINGS)])
    collect(engine, root, tmp_path, json_transport(age=100))
    with Session(engine) as session:
        assert not list(session.scalars(select(RawDocument)))
        assert session.scalars(select(CrawlUrl)).one().status == "too_old"


def test_community_missing_json_list_is_source_failure(engine, tmp_path):
    root = setup(tmp_path, sources=[community_source(JSON_SETTINGS)])
    run_id = collect(engine, root, tmp_path, json_transport(shape="missing"))
    with Session(engine) as session:
        stats = session.get(CrawlRun, run_id).metrics["sources"]["public_community"]
        assert stats["feeds_failed"] == 1 and "post list missing" in stats["error"]
        assert not list(session.scalars(select(RawDocument)))


def test_community_repeat_poll_skips_finished_question(engine, tmp_path):
    root = setup(tmp_path, sources=[community_source()])
    collect(engine, root, tmp_path, html_transport())
    requests = []
    handler = html_transport()

    def repeated(request):
        requests.append(request.url.path)
        return handler(request)

    collect(engine, root, tmp_path, repeated)
    assert "/question/1" not in requests
    with Session(engine) as session:
        assert len(list(session.scalars(select(RawDocument)))) == 1


def test_community_question_keeps_length_gate(engine, tmp_path):
    root = setup(tmp_path, sources=[community_source()])
    collect(engine, root, tmp_path, html_transport(body="Chăm sóc sau sinh"))
    with Session(engine) as session:
        assert not list(session.scalars(select(RawDocument)))
        assert session.scalars(select(CrawlUrl)).one().status == "too_short"


@pytest.mark.parametrize("settings", [None, {"mode": "html", "article_path_pattern": "/post/.*"}])
def test_community_config_requires_explicit_extractors(tmp_path, settings):
    root = setup(tmp_path, sources=[community_source()])
    import yaml

    path = root / "sources.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    value["sources"][-1]["community"] = settings
    path.write_text(yaml.safe_dump(value, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="[Cc]ommunity"):
        load_config(root)


# 82cook board posts live at read.php?bn=15&num=...; list links add search and paging state.
COOK_POST = "공공 산후조리원 이용 기준을 두고 의견이 많네요. 비용과 우선순위가 궁금합니다. " * 6


def cook_transport(date_text: str):
    def handle(request):
        path, params = request.url.path, dict(request.url.params)
        if path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /ajax/")
        if path == "/entiz/enti.php":
            page = (
                '<table><tr><td class="title">'
                '<a href="read.php?bn=15&num=4255209&page=1&searchType=search&keys=x">'
                "산후조리원 비용</a></td><td>private-list-nick</td></tr>"
                # Content search: this title has no scope term, the body does.
                '<tr><td class="title"><a href="read.php?bn=15&num=4255313">요즘 생각</a></td></tr>'
                '<tr><td class="title"><a href="read.php?bn=1&num=7">other board</a></td></tr>'
                "</table>"
            )
        elif path == "/entiz/read.php" and params.get("bn") == "15" and len(params) == 2:
            title = {"4255209": "산후조리원 비용", "4255313": "요즘 생각"}[params["num"]]
            page = (
                '<div id="readHead">private-author-nick 조회수 : 10</div>'
                f'<div class="readRight">작성일 : {date_text}</div>'
                f'<h4 class="title bbstitle">{title}</h4>'
                f'<div id="articleBody"><p>{COOK_POST}</p></div>'
                '<ul class="reply"><li>private-commenter : private reply</li></ul>'
            )
        else:
            raise AssertionError(f"Unexpected URL: {request.url}")
        return httpx.Response(200, text=page, headers={"content-type": "text/html"})

    return handle


def cook_source() -> dict:
    configured = next(
        s for s in load_config().sources.sources if s.id == "cook82_postpartum_center"
    )
    data = configured.model_dump(exclude_none=True)
    return {**data, "id": "cook_fixture", "page_url": None, "max_pages": 1}


def test_query_article_urls_keep_only_configured_keys_and_board(engine, tmp_path):
    from zoneinfo import ZoneInfo

    posted = datetime.now(ZoneInfo("Asia/Seoul")) - timedelta(days=1)
    root = setup(tmp_path, sources=[cook_source()])
    collect(engine, root, tmp_path, cook_transport(posted.strftime("%Y-%m-%d %H:%M:%S")))
    with Session(engine) as session:
        docs = {doc.canonical_url: doc for doc in session.scalars(select(RawDocument))}
        # Paging and search state are dropped; the post on another board is never fetched.
        # discovery_filter none keeps the content-search hit whose title has no scope term.
        base = "https://www.82cook.com/entiz/read.php?bn=15&num="
        assert set(docs) == {base + "4255209", base + "4255313"}
        doc = docs[base + "4255209"]
        assert COOK_POST.strip() in doc.text and doc.details["title"] == "산후조리원 비용"
        stored = datetime.fromisoformat(doc.details["published"])
        assert abs(stored - posted.replace(microsecond=0)) < timedelta(seconds=1)
        everything = doc.text + json.dumps(doc.details, ensure_ascii=False)
        assert "private-" not in everything


def test_query_in_article_url_is_rejected_without_configured_keys(engine, tmp_path):
    # Sources without article_query_keys keep the old rule: article URLs carry no query.
    data = cook_source()
    data["community"] = {
        k: v for k, v in data["community"].items() if not k.startswith("article_query")
    }
    root = setup(tmp_path, sources=[data])
    collect(engine, root, tmp_path, cook_transport("2026-11-09 10:00:00"))
    with Session(engine) as session:
        assert session.scalars(select(RawDocument)).first() is None
