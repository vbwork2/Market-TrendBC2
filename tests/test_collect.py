import json
import shutil
from pathlib import Path

import httpx
import pytest
import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from bc02.config import load_config
from bc02.db.models import CrawlRun, RawDocument
from bc02.pipeline.collect import run_collection

ARTICLE = "<html><body><article><h1>Tin</h1><p>{}</p></article></body></html>"
BODY = "Dịch vụ chăm sóc sau sinh tại nhà đang được nhiều gia đình quan tâm. " * 8


def feed(*links: str) -> str:
    items = "".join(
        f"<item><title>Chăm sóc sau sinh {i}</title><link>{link}</link>"
        "<pubDate>Mon, 02 Nov 2026 01:00:00 +0000</pubDate></item>"
        for i, link in enumerate(links)
    )
    return f'<rss version="2.0"><channel><title>F</title>{items}</channel></rss>'


def setup(tmp_path: Path, blocked: str = "blocked.invalid\n", **extra: object) -> Path:
    root = tmp_path / "config"
    shutil.copytree("config", root)
    (root / "blocklist.txt").write_text(blocked, encoding="utf-8")
    path = root / "sources.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    for source in value["sources"]:
        source["enabled"] = False
    value["sources"].append(
        {
            "id": "live_rss",
            "name": "Live RSS",
            "connector": "rss",
            "group": "global_health",
            "stream": "newsletter_website",
            "url": "https://news.example.invalid/rss",
            "languages": ["vi"],
            "tier": "B",
            "enabled": True,
            **extra,
        }
    )
    path.write_text(yaml.safe_dump(value, allow_unicode=True), encoding="utf-8")
    return root


def handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/robots.txt":
        return httpx.Response(200, text="User-agent: *\nDisallow: /private")
    if path == "/rss":
        links = [
            "mailto:editor@example.invalid",
            "https://news.example.invalid/private/a",
            "https://blocked.invalid/a",
            "https://news.example.invalid/ok?utm_source=x",
        ]
        return httpx.Response(200, text=feed(*links), headers={"content-type": "application/xml"})
    if path == "/ok":
        return httpx.Response(200, text=ARTICLE.format(BODY), headers={"content-type": "text/html"})
    raise AssertionError(f"Unexpected request: {request.url}")


def collect(engine, root: Path, tmp_path: Path, transport) -> str:
    with httpx.Client(transport=httpx.MockTransport(transport)) as http:
        return run_collection(
            engine, load_config(root), http, root, tmp_path / "out", sleep=lambda _: None
        )


def test_bad_links_do_not_stop_source(engine, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("CONTACT_EMAIL", "test@example.invalid")
    root = setup(tmp_path)
    run_id = collect(engine, root, tmp_path, handler)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and run.status == "collected" and not run.fixture
        stats = run.metrics["sources"]["live_rss"]
        assert (stats["discovered"], stats["failed"], stats["new"]) == (4, 3, 1)
        raw = session.scalars(select(RawDocument)).one()
        assert raw.canonical_url == "https://news.example.invalid/ok"
        assert "sau sinh" in raw.text
    record = json.loads((tmp_path / "out" / f"{run_id}.jsonl").read_text(encoding="utf-8"))
    assert record["matched_scopes"] == ["cham_soc_sau_sinh"]


def test_rerun_counts_duplicates(engine, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("CONTACT_EMAIL", "test@example.invalid")
    root = setup(tmp_path)
    collect(engine, root, tmp_path, handler)
    run_id = collect(engine, root, tmp_path, handler)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None
        assert run.metrics["new"] == 0 and run.metrics["duplicates"] == 1
        assert len(list(session.scalars(select(RawDocument)))) == 1


def test_403_stops_source(engine, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("CONTACT_EMAIL", "test@example.invalid")
    root = setup(tmp_path)
    requested = []

    def forbidden(request: httpx.Request) -> httpx.Response:
        requested.append(request.url.path)
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.path == "/rss":
            links = ["https://news.example.invalid/a", "https://news.example.invalid/b"]
            return httpx.Response(200, text=feed(*links), headers={"content-type": "text/xml"})
        return httpx.Response(403)

    run_id = collect(engine, root, tmp_path, forbidden)
    assert requested.count("/a") == 1 and "/b" not in requested
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and "403" in run.metrics["sources"]["live_rss"]["error"]


def test_missing_blocklist_aborts_before_requests(engine, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("CONTACT_EMAIL", "test@example.invalid")
    root = setup(tmp_path)
    (root / "blocklist.txt").unlink()
    with pytest.raises(FileNotFoundError):
        with httpx.Client(transport=httpx.MockTransport(handler)) as http:
            run_collection(engine, load_config(Path("config")), http, root, tmp_path / "out")


def test_crawl_requires_approved_blocklist_or_flag(monkeypatch) -> None:
    from bc02 import cli

    monkeypatch.setenv("BLOCKLIST_APPROVED", "false")
    with pytest.raises(RuntimeError, match="BLOCKLIST_APPROVED"):
        cli.crawl()


def query_handler(requested: list[str]):
    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        requested.append(str(request.url))
        if path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if path == "/tag/postpartum/feed/":
            # The tag already selects the topic, so an untopical title is still fetched.
            body = (
                '<rss version="2.0"><channel><title>T</title>'
                "<item><title>Startup raises seed round</title>"
                "<link>https://news.example.invalid/q1</link></item>"
                "<item><title>Duplicate</title><link>https://news.example.invalid/ok</link></item>"
                "</channel></rss>"
            )
            return httpx.Response(200, text=body, headers={"content-type": "application/xml"})
        if path == "/tag/missing/feed/":
            return httpx.Response(404)
        if path == "/rss":
            return httpx.Response(
                200,
                text=feed("https://news.example.invalid/ok"),
                headers={"content-type": "application/xml"},
            )
        if path in {"/ok", "/q1"}:
            return httpx.Response(
                200, text=ARTICLE.format(BODY + path), headers={"content-type": "text/html"}
            )
        raise AssertionError(f"Unexpected request: {request.url}")

    return handle


def test_query_feeds_run_first_and_deduplicate(engine, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("CONTACT_EMAIL", "test@example.invalid")
    root = setup(
        tmp_path,
        query_url="https://news.example.invalid/tag/{query}/feed/",
        query_terms=["postpartum", "missing"],
        region="SG",
    )
    requested: list[str] = []
    run_id = collect(engine, root, tmp_path, query_handler(requested))
    feeds = [url for url in requested if "feed" in url or url.endswith("/rss")]
    assert feeds == [
        "https://news.example.invalid/tag/postpartum/feed/",
        "https://news.example.invalid/tag/missing/feed/",
        "https://news.example.invalid/rss",
    ]
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None
        stats = run.metrics["sources"]["live_rss"]
        assert (stats["feeds_read"], stats["feeds_failed"]) == (2, 1)
        assert (stats["discovered"], stats["new"], stats["topical_rate"]) == (2, 2, 1.0)
        raws = {raw.canonical_url: raw for raw in session.scalars(select(RawDocument))}
        assert raws["https://news.example.invalid/q1"].details["from_query_feed"] is True
        assert raws["https://news.example.invalid/q1"].details["region"] == "SG"


def test_query_feed_on_blocked_host_is_denied(engine, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("CONTACT_EMAIL", "test@example.invalid")
    root = setup(
        tmp_path,
        query_url="https://blocked.invalid/tag/{query}/feed/",
        query_terms=["postpartum"],
    )
    requested: list[str] = []
    run_id = collect(engine, root, tmp_path, query_handler(requested))
    assert not any("blocked.invalid" in url for url in requested)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None
        stats = run.metrics["sources"]["live_rss"]
        assert stats["feeds_failed"] == 1 and "Blocked domain" in stats["error"]
        assert stats["new"] == 1


def test_process_requires_approved_blocklist_or_flag(monkeypatch) -> None:
    from bc02 import cli

    monkeypatch.setenv("BLOCKLIST_APPROVED", "false")
    with pytest.raises(RuntimeError, match="BLOCKLIST_APPROVED"):
        cli.process()


def test_schedule_stays_on_fixtures_without_approval(monkeypatch) -> None:
    from bc02 import cli

    called: list[str] = []
    monkeypatch.setenv("BLOCKLIST_APPROVED", "false")
    monkeypatch.setattr(cli, "fixture_job", lambda: called.append("fixture"))
    monkeypatch.setattr(cli, "crawl", lambda: called.append("crawl"))
    cli.scheduled_job()
    assert called == ["fixture"]
