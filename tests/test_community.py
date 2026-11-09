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
