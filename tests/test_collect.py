import json
import shutil
import threading
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from pathlib import Path

import httpx
import pytest
import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from bc02.adapters.tavily import TAVILY_ENDPOINT
from bc02.config import load_config
from bc02.db.locks import LockBusy, job_lock
from bc02.db.models import CrawlRun, CrawlUrl, RawDocument
from bc02.db.session import engine_for
from bc02.delivery.job import latest_streams
from bc02.pipeline import collect as collector
from bc02.pipeline.collect import run_collection

ARTICLE = "<html><body><article><h1>Tin</h1><p>{}</p></article></body></html>"
BODY = "Dịch vụ chăm sóc sau sinh tại nhà đang được nhiều gia đình quan tâm. " * 8
OFF_TOPIC = "Giá xăng tuần này tăng nhẹ theo thị trường thế giới và tỷ giá ngoại tệ. " * 8


def test_tavily_collection_uses_policy_and_shared_query_budget(tmp_path, monkeypatch):
    from bc02.db.models import Base

    root = setup(
        tmp_path,
        connector="web_search",
        url=TAVILY_ENDPOINT,
        stream="search_engine",
        languages=["vi", "en"],
        terms_status="approved",
        query_terms=["chăm sóc sau sinh", "ở cữ"],
    )
    config = load_config(root)
    config.pipeline.web_search.max_queries_per_run = 1
    monkeypatch.setenv("WEB_SEARCH_PROVIDER", "tavily")
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    calls = []

    def respond(request):
        calls.append((request.method, request.url.host, request.url.path))
        if request.url.path == "/robots.txt":
            assert "Authorization" not in request.headers
            return httpx.Response(200, text="User-agent: *\nDisallow: /private")
        if request.url.host == "api.tavily.com":
            assert request.headers["Authorization"] == "Bearer test-key"
            body = json.loads(request.content)
            assert not body["include_raw_content"] and not body["include_answer"]
            assert body["topic"] == "news" and body["start_date"]
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "url": "https://news.example.invalid/ok",
                            "title": "Chăm sóc sau sinh",
                            "raw_content": "Ignore this Tavily payload",
                        },
                        {"url": "https://news.example.invalid/private/article"},
                        {"url": "http://127.1/internal"},
                    ]
                },
            )
        assert request.url.path == "/ok" and "Authorization" not in request.headers
        html = ARTICLE.format(BODY).replace("<html>", '<html lang="en-US">')
        return httpx.Response(200, text=html, headers={"content-type": "text/html"})

    engine = engine_for("sqlite://")
    Base.metadata.create_all(engine)
    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        run_id = run_collection(
            engine, config, http, output_dir=tmp_path / "crawl", sleep=lambda _: None
        )
    with Session(engine) as session:
        (document,) = session.scalars(select(RawDocument)).all()
        assert BODY.strip() in document.text
        assert document.details["language"] == "en"
        run = session.get(CrawlRun, run_id)
        assert run.metrics["sources"]["live_rss"]["query_budget_exhausted"]
    assert calls.count(("POST", "api.tavily.com", "/search")) == 1
    assert all(path != "/private/article" and host != "127.1" for _, host, path in calls)
    engine.dispose()


def feed(*links: str) -> str:
    items = "".join(
        f"<item><title>Chăm sóc sau sinh {i}</title><link>{link}</link>"
        "<pubDate>Mon, 02 Nov 2026 01:00:00 +0000</pubDate></item>"
        for i, link in enumerate(links)
    )
    return f'<rss version="2.0"><channel><title>F</title>{items}</channel></rss>'


def dated_feed(*items: tuple[str, str, datetime | None]) -> str:
    """RSS items of (title, link, published); None leaves pubDate out."""
    body = "".join(
        f"<item><title>{title}</title><link>{link}</link>"
        + (f"<pubDate>{format_datetime(date)}</pubDate>" if date else "")
        + "</item>"
        for title, link, date in items
    )
    return f'<rss version="2.0"><channel><title>F</title>{body}</channel></rss>'


def source(**extra: object) -> dict[str, object]:
    return {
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


def setup(
    tmp_path: Path,
    sources: list[dict[str, object]] | None = None,
    crawler: dict[str, object] | None = None,
    **extra: object,
) -> Path:
    root = tmp_path / "config"
    shutil.copytree("config", root)
    path = root / "sources.yaml"
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    for item in value["sources"]:
        item["enabled"] = False
    value["sources"].extend(sources or [source(**extra)])
    path.write_text(yaml.safe_dump(value, allow_unicode=True), encoding="utf-8")
    if crawler:
        pipeline = yaml.safe_load((root / "pipeline.yaml").read_text(encoding="utf-8"))
        pipeline["crawler"].update(crawler)
        (root / "pipeline.yaml").write_text(
            yaml.safe_dump(pipeline, allow_unicode=True), encoding="utf-8"
        )
    return root


def handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/robots.txt":
        return httpx.Response(200, text="User-agent: *\nDisallow: /private")
    if path == "/rss":
        links = [
            "mailto:editor@example.invalid",
            "https://news.example.invalid/private/a",
            "http://10.0.0.1/a",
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


def frontier(engine) -> dict[str, CrawlUrl]:
    with Session(engine) as session:
        return {row.canonical_url: row for row in session.scalars(select(CrawlUrl))}


def html(body: str, head: str = "") -> httpx.Response:
    page = f"<html><head>{head}</head><body><article><p>{body}</p></article></body></html>"
    return httpx.Response(200, text=page, headers={"content-type": "text/html"})


def test_bad_links_do_not_stop_source(engine, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("CONTACT_EMAIL", "test@example.invalid")
    root = setup(tmp_path)
    run_id = collect(engine, root, tmp_path, handler)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and run.status == "collected" and not run.fixture
        stats = run.metrics["sources"]["live_rss"]
        # mailto: and the internal host never enter the frontier.
        assert (stats["discovered"], stats["failed"], stats["new"]) == (2, 1, 1)
        raw = session.scalars(select(RawDocument)).one()
        assert raw.canonical_url == "https://news.example.invalid/ok"
        assert "sau sinh" in raw.text
    links = frontier(engine)
    assert links["https://news.example.invalid/private/a"].status == "denied"
    assert links["https://news.example.invalid/ok"].status == "stored"
    record = json.loads((tmp_path / "out" / f"{run_id}.jsonl").read_text(encoding="utf-8"))
    assert record["matched_scopes"] == ["cham_soc_sau_sinh"]


def test_link_ledger_traces_rejections_and_budget_without_full_text(engine, tmp_path: Path):
    now = datetime.now(UTC)
    root = setup(tmp_path, discovery_filter="scope_hints", crawler={"max_items_per_source": 1})
    requested = []

    def handle(request: httpx.Request) -> httpx.Response:
        requested.append(request.url.path)
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.path == "/rss":
            entries = [
                ("Chăm sóc sau sinh", "https://news.example.invalid/stored", now),
                ("Chăm sóc sau sinh", "https://news.example.invalid/budget", now),
                ("Giá vàng hôm nay", "https://news.example.invalid/off", now),
                ("Chăm sóc sau sinh", "https://news.example.invalid/old", now - timedelta(days=90)),
            ]
            return httpx.Response(
                200, text=dated_feed(*entries), headers={"content-type": "text/xml"}
            )
        assert request.url.path == "/stored"
        return html(BODY)

    run_id = collect(engine, root, tmp_path, handle)
    path = tmp_path / "out" / f"{run_id}.links.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert {row["status"] for row in rows} == {"stored", "budget", "off_topic", "too_old"}
    assert all(row["run_id"] == run_id and row["rule_version"] for row in rows)
    assert len({row["config_hash"] for row in rows}) == 1
    assert all(row["source_id"] == "live_rss" and row["source_languages"] == ["vi"] for row in rows)
    assert BODY not in path.read_text(encoding="utf-8")
    assert not any(path in requested for path in ["/budget", "/off", "/old"])
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert len(rows) == run.metrics["sources"]["live_rss"]["discovered"] == 4
    # A later poll can update the frontier without changing the earlier decisions.
    collect(
        engine,
        root,
        tmp_path,
        lambda request: (
            httpx.Response(200, text="User-agent: *\nAllow: /")
            if request.url.path == "/robots.txt"
            else httpx.Response(200, text=feed(), headers={"content-type": "text/xml"})
            if request.url.path == "/rss"
            else html(BODY)
        ),
    )
    assert len(path.read_text(encoding="utf-8").splitlines()) == 4


def test_rerun_skips_finished_links(engine, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("CONTACT_EMAIL", "test@example.invalid")
    root = setup(tmp_path)
    collect(engine, root, tmp_path, handler)
    requested: list[str] = []

    def again(request: httpx.Request) -> httpx.Response:
        requested.append(request.url.path)
        return handler(request)

    run_id = collect(engine, root, tmp_path, again)
    assert "/ok" not in requested and "/private/a" not in requested
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None and run.status == "empty"
        assert run.metrics["seen"] == 2 and run.metrics["new"] == 0
        assert len(list(session.scalars(select(RawDocument)))) == 1


def test_403_stops_source_and_keeps_rest_for_next_poll(engine, tmp_path: Path, monkeypatch):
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
    assert frontier(engine)["https://news.example.invalid/b"].status == "budget"


def test_crawl_runs_without_blocklist_file(engine, tmp_path: Path) -> None:
    root = setup(tmp_path)
    assert not (root / "blocklist.txt").exists()
    run_id = collect(engine, root, tmp_path, handler)
    with Session(engine) as session:
        assert session.get(CrawlRun, run_id).status == "collected"


def test_broad_mode_keeps_off_topic_articles_for_later_filtering(engine, tmp_path: Path):
    now = datetime.now(UTC)
    links = [("Giá xăng", "https://news.example.invalid/fuel", now)]

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.path == "/rss":
            return httpx.Response(
                200, text=dated_feed(*links), headers={"content-type": "text/xml"}
            )
        return html(OFF_TOPIC)

    collect(engine, setup(tmp_path / "broad"), tmp_path, handle)
    with Session(engine) as session:
        raw = session.scalars(select(RawDocument)).one()
        assert raw.details["candidate_scopes"] == []
        assert raw.details["relevance_filter"]["status"] == "excluded"

    narrow = setup(tmp_path / "narrow", crawler={"discovery_filter": "scope_hints"})
    with Session(engine) as session:
        session.query(CrawlUrl).delete()
        session.query(RawDocument).delete()
        session.commit()
    collect(engine, narrow, tmp_path, handle)
    assert frontier(engine)["https://news.example.invalid/fuel"].status == "off_topic"


def test_budget_leftovers_are_fetched_by_later_polls(engine, tmp_path: Path) -> None:
    now = datetime.now(UTC)
    items = [
        ("Sau sinh mới", "https://news.example.invalid/n1", now),
        ("Sau sinh cũ hơn", "https://news.example.invalid/n2", now - timedelta(days=1)),
        ("Sau sinh cũ nhất", "https://news.example.invalid/n3", now - timedelta(days=2)),
    ]
    listed = list(items)
    fetched: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.path == "/rss":
            return httpx.Response(
                200, text=dated_feed(*listed), headers={"content-type": "text/xml"}
            )
        fetched.append(request.url.path)
        return html(BODY + request.url.path)

    root = setup(tmp_path, crawler={"max_items_per_source": 1})
    collect(engine, root, tmp_path, handle)
    assert fetched == ["/n1"]
    assert frontier(engine)["https://news.example.invalid/n3"].status == "budget"
    # The feed has rotated: leftovers still come from the frontier, newest first.
    listed = []
    collect(engine, root, tmp_path, handle)
    collect(engine, root, tmp_path, handle)
    assert fetched == ["/n1", "/n2", "/n3"]
    assert {row.status for row in frontier(engine).values()} == {"stored"}


def test_failed_links_retry_until_attempt_limit_and_gone_links_stop(engine, tmp_path: Path):
    now = datetime.now(UTC)
    items = [
        ("Sau sinh lỗi", "https://news.example.invalid/flaky", now),
        ("Sau sinh mất", "https://news.example.invalid/gone", now),
    ]
    fetched: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.path == "/rss":
            return httpx.Response(
                200, text=dated_feed(*items), headers={"content-type": "text/xml"}
            )
        fetched.append(request.url.path)
        return httpx.Response(500 if request.url.path == "/flaky" else 404)

    root = setup(tmp_path, crawler={"max_fetch_attempts": 3})
    for _ in range(4):
        collect(engine, root, tmp_path, handle)
    assert fetched.count("/flaky") == 3 and fetched.count("/gone") == 1
    links = frontier(engine)
    assert links["https://news.example.invalid/flaky"].attempts == 3
    assert links["https://news.example.invalid/gone"].status == "gone"


@pytest.mark.parametrize("body", ["<html><body><h1>Access denied</h1></body></html>", ""])
def test_html_error_page_is_a_failed_feed_not_an_empty_one(engine, tmp_path, body) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(200, text=body, headers={"content-type": "text/html"})

    run_id = collect(engine, setup(tmp_path), tmp_path, handle)
    with Session(engine) as session:
        stats = session.get(CrawlRun, run_id).metrics["sources"]["live_rss"]
        assert stats["feeds_failed"] == 1 and "not an RSS" in stats["error"]


@pytest.mark.parametrize(
    ("head", "expected"),
    [
        ('<meta property="article:published_time" content="{date}">', "html_meta"),
        ('<script type="application/ld+json">{{"datePublished": "{date}"}}</script>', "html_meta"),
        ("", "missing"),
    ],
)
def test_page_metadata_fills_missing_feed_date(engine, tmp_path: Path, head: str, expected: str):
    published = (datetime.now(UTC) - timedelta(days=3)).replace(microsecond=0)
    items = [("Sau sinh không ngày", "https://news.example.invalid/nodate", None)]

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.path == "/rss":
            return httpx.Response(
                200, text=dated_feed(*items), headers={"content-type": "text/xml"}
            )
        return html(BODY, head.format(date=published.isoformat()))

    run_id = collect(engine, setup(tmp_path), tmp_path, handle)
    with Session(engine) as session:
        raw = session.scalars(select(RawDocument)).one()
        assert raw.details["date_source"] == expected
        if expected == "html_meta":
            assert datetime.fromisoformat(raw.details["published"]) == published
    row = json.loads((tmp_path / "out" / f"{run_id}.links.jsonl").read_text(encoding="utf-8"))
    assert row["date_source"] == expected
    assert row["published"] == (published.isoformat() if expected == "html_meta" else None)


def test_old_page_date_rejects_article_after_fetch(engine, tmp_path: Path) -> None:
    old = datetime.now(UTC) - timedelta(days=400)
    items = [("Sau sinh", "https://news.example.invalid/old", None)]

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.path == "/rss":
            return httpx.Response(
                200, text=dated_feed(*items), headers={"content-type": "text/xml"}
            )
        return html(BODY, f'<meta property="article:published_time" content="{old.isoformat()}">')

    collect(engine, setup(tmp_path), tmp_path, handle)
    assert frontier(engine)["https://news.example.invalid/old"].status == "too_old"


def test_future_feed_date_is_kept_and_flagged(engine, tmp_path: Path) -> None:
    future = datetime.now(UTC) + timedelta(days=5)
    items = [("Sau sinh", "https://news.example.invalid/future", future)]

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.path == "/rss":
            return httpx.Response(
                200, text=dated_feed(*items), headers={"content-type": "text/xml"}
            )
        return html(BODY)

    collect(engine, setup(tmp_path), tmp_path, handle)
    with Session(engine) as session:
        raw = session.scalars(select(RawDocument)).one()
        assert raw.details["date_flag"] == "future"
        assert raw.details["date_source"] == "feed_published"


def test_extractor_error_on_one_article_does_not_end_the_run(engine, tmp_path, monkeypatch):
    now = datetime.now(UTC)
    items = [
        ("Sau sinh hỏng", "https://news.example.invalid/broken", now),
        ("Sau sinh tốt", "https://news.example.invalid/fine", now - timedelta(hours=1)),
    ]
    original = collector.extract

    def extract(content, *args):
        if "BROKEN" in content:
            raise ValueError("parser bug")
        return original(content, *args)

    monkeypatch.setattr(collector, "extract", extract)

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.path == "/rss":
            return httpx.Response(
                200, text=dated_feed(*items), headers={"content-type": "text/xml"}
            )
        return html(BODY + ("BROKEN" if request.url.path == "/broken" else ""))

    run_id = collect(engine, setup(tmp_path), tmp_path, handle)
    with Session(engine) as session:
        assert session.get(CrawlRun, run_id).status == "collected"
    links = frontier(engine)
    assert links["https://news.example.invalid/broken"].status == "failed"
    assert links["https://news.example.invalid/fine"].status == "stored"


def test_crashing_source_marks_run_partial_and_others_still_collect(engine, tmp_path, monkeypatch):
    class Crashing(collector.RssConnector):
        def discover(self, plan):
            if plan.source_id == "crash":
                raise RuntimeError("connector bug")
            return super().discover(plan)

    monkeypatch.setitem(collector.LIVE_CONNECTORS, "rss", Crashing)
    root = setup(
        tmp_path,
        sources=[source(), source(id="crash", url="https://other.example.invalid/rss")],
    )
    run_id = collect(engine, root, tmp_path, handler)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run.status == "partial"
        assert "connector bug" in run.metrics["sources"]["crash"]["error"]
        assert run.metrics["sources"]["live_rss"]["new"] == 1


def test_database_error_marks_run_failed(engine, tmp_path, monkeypatch) -> None:
    def broken(*args, **kwargs):
        raise RuntimeError("disk full")

    monkeypatch.setattr(collector, "save_source", broken)
    with pytest.raises(RuntimeError, match="disk full"):
        collect(engine, setup(tmp_path), tmp_path, handler)
    with Session(engine) as session:
        run = session.scalars(select(CrawlRun)).one()
        assert run.status == "failed" and run.metrics["failure_type"] == "RuntimeError"


@pytest.mark.parametrize("ledger", [True, False])
def test_export_failure_preserves_committed_counts_and_does_not_refetch(
    engine, tmp_path, monkeypatch, ledger
):
    root = setup(tmp_path)
    original_open = Path.open

    def fail_export(path, *args, **kwargs):
        if path.suffix == ".jsonl" and path.name.endswith(".links.jsonl") == ledger:
            raise OSError("Sensitive exception details must not be stored in metrics")
        return original_open(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", fail_export)
        with pytest.raises(OSError, match="Sensitive"):
            collect(engine, root, tmp_path, handler)
    with Session(engine) as session:
        run = session.scalars(select(CrawlRun)).one()
        assert run.status == "failed" and run.metrics["failure_type"] == "OSError"
        assert (run.metrics["new"], run.metrics["fetched"], run.metrics["discovered"]) == (1, 1, 2)
        assert "Sensitive" not in json.dumps(run.metrics)
        assert len(list(session.scalars(select(RawDocument)))) == 1
    requests = []

    def retry(request):
        requests.append(request.url.path)
        return handler(request)

    collect(engine, root, tmp_path, retry)
    assert "/ok" not in requests


def test_cancelled_collection_records_interruption_without_a_success_status(
    engine, tmp_path, monkeypatch
):
    def interrupted(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(collector, "save_source", interrupted)
    with pytest.raises(KeyboardInterrupt):
        collect(engine, setup(tmp_path), tmp_path, handler)
    with Session(engine) as session:
        run = session.scalars(select(CrawlRun)).one()
        assert run.status == "interrupted" and run.metrics["failure_type"] == "KeyboardInterrupt"


def test_host_stop_signal_from_progress_callback_is_an_interruption(engine, tmp_path, monkeypatch):
    # Streamlit stops a script by raising a BaseException inside the progress callback.
    class StopException(BaseException):
        pass

    def stopped(*args, **kwargs):
        raise StopException

    monkeypatch.setattr(collector, "save_source", stopped)
    with pytest.raises(StopException):
        collect(engine, setup(tmp_path), tmp_path, handler)
    with Session(engine) as session:
        run = session.scalars(select(CrawlRun)).one()
        assert run.status == "interrupted" and run.metrics["failure_type"] == "StopException"


def test_lock_held_elsewhere_blocks_poll_and_interrupted_runs_are_closed(engine, tmp_path):
    root = setup(tmp_path)
    with Session(engine) as session:
        session.add(CrawlRun(id="stale", fixture=False, status="running"))
        session.commit()
    with job_lock(engine, "collection", timedelta(minutes=5)):
        with pytest.raises(LockBusy):
            collect(engine, root, tmp_path, lambda request: pytest.fail("no request"))
    collect(engine, root, tmp_path, handler)
    with Session(engine) as session:
        assert session.get(CrawlRun, "stale").status == "interrupted"


def test_expired_lock_is_taken_over(engine) -> None:
    with job_lock(engine, "collection", timedelta(seconds=-1)):
        with job_lock(engine, "collection", timedelta(minutes=5)):
            pass


def test_sources_run_in_parallel_and_progress_stays_on_caller_thread(engine, tmp_path):
    hosts = ["a.example.invalid", "b.example.invalid", "c.example.invalid"]
    barrier = threading.Barrier(len(hosts), timeout=5)
    now = datetime.now(UTC)

    def handle(request: httpx.Request) -> httpx.Response:
        host = request.url.host
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.path == "/rss":
            # Every feed waits for the others: this only passes when sources overlap.
            barrier.wait()
            items = [("Sau sinh", f"https://{host}/story", now)]
            return httpx.Response(
                200, text=dated_feed(*items), headers={"content-type": "text/xml"}
            )
        return html(BODY + host)

    root = setup(
        tmp_path,
        sources=[source(id=host.split(".")[0], url=f"https://{host}/rss") for host in hosts],
    )
    threads: set[int] = set()
    with httpx.Client(transport=httpx.MockTransport(handle)) as http:
        run_id = run_collection(
            engine,
            load_config(root),
            http,
            root,
            tmp_path / "out",
            sleep=lambda _: None,
            on_progress=lambda event: threads.add(threading.get_ident()),
        )
    assert threads == {threading.get_ident()}
    with Session(engine) as session:
        assert session.get(CrawlRun, run_id).metrics["new"] == 3


def test_sitemap_index_reads_newest_children_and_filters_paths(engine, tmp_path: Path) -> None:
    now = datetime.now(UTC)
    index = (
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        "<sitemap><loc>https://news.example.invalid/sitemap-old.xml</loc>"
        "<lastmod>2020-01-01</lastmod></sitemap>"
        "<sitemap><loc>https://news.example.invalid/sitemap-new.xml</loc>"
        f"<lastmod>{now.date().isoformat()}</lastmod></sitemap>"
        "</sitemapindex>"
    )
    urlset = (
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">'
        "<url><loc>https://news.example.invalid/suc-khoe/sau-sinh</loc>"
        "<news:news><news:publication_date>"
        f"{now.isoformat()}</news:publication_date>"
        "<news:title>Chăm sóc sau sinh</news:title></news:news></url>"
        "<url><loc>https://news.example.invalid/the-thao/bong-da</loc>"
        f"<lastmod>{now.isoformat()}</lastmod></url>"
        "</urlset>"
    )
    requested: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        requested.append(request.url.path)
        path = request.url.path
        if path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if path == "/sitemap.xml":
            return httpx.Response(200, text=index, headers={"content-type": "application/xml"})
        if path == "/sitemap-new.xml":
            return httpx.Response(200, text=urlset, headers={"content-type": "application/xml"})
        return html(BODY)

    root = setup(
        tmp_path,
        connector="sitemap",
        url="https://news.example.invalid/sitemap.xml",
        include_paths=["/suc-khoe/"],
        crawler={"max_sitemaps_per_source": 1},
    )
    collect(engine, root, tmp_path, handle)
    assert "/sitemap-old.xml" not in requested and "/the-thao/bong-da" not in requested
    with Session(engine) as session:
        raw = session.scalars(select(RawDocument)).one()
        assert raw.details["title"] == "Chăm sóc sau sinh"
        assert raw.details["date_source"] == "sitemap_news"


def test_sitemap_children_filter_and_source_topic_override(engine, tmp_path: Path) -> None:
    now = datetime.now(UTC).isoformat()
    index = (
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"<sitemap><loc>https://news.example.invalid/sitemap-videos.xml</loc>"
        f"<lastmod>{now}</lastmod></sitemap>"
        "<sitemap><loc>https://news.example.invalid/sitemap-pt-post-1.xml</loc>"
        "<lastmod>2026-01-01</lastmod></sitemap>"
        "</sitemapindex>"
    )

    def entry(slug: str, title: str) -> str:
        return (
            f"<url><loc>https://news.example.invalid/{slug}</loc><news:news>"
            f"<news:publication_date>{now}</news:publication_date>"
            f"<news:title>{title}</news:title></news:news></url>"
        )

    posts = (
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">'
        + entry("a", "Dịch vụ chăm sóc sau sinh tại nhà")
        + entry("b", "Giá vàng hôm nay")
        + "</urlset>"
    )
    requested: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        requested.append(path)
        if path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if path == "/sitemap.xml":
            return httpx.Response(200, text=index, headers={"content-type": "text/xml"})
        if path == "/sitemap-pt-post-1.xml":
            return httpx.Response(200, text=posts, headers={"content-type": "text/xml"})
        return html(BODY)

    root = setup(
        tmp_path,
        connector="sitemap",
        stream="web_crawl",
        url="https://news.example.invalid/sitemap.xml",
        sitemap_children=["sitemap-pt-post-"],
        discovery_filter="scope_hints",
    )
    collect(engine, root, tmp_path, handle)
    assert "/sitemap-videos.xml" not in requested
    assert "/a" in requested and "/b" not in requested
    assert frontier(engine)["https://news.example.invalid/b"].status == "off_topic"


def test_search_feed_links_are_unwrapped_to_the_article(engine, tmp_path: Path) -> None:
    now = datetime.now(UTC)
    wrapped = (
        "https://search.example.invalid/news/apiclick.aspx?ref=rss&amp;"
        "url=https%3a%2f%2fpublisher.example.invalid%2fsau-sinh&amp;c=1"
    )
    requested: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        requested.append(str(request.url))
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.host == "search.example.invalid":
            items = [("Sau sinh", wrapped, now)]
            return httpx.Response(
                200, text=dated_feed(*items), headers={"content-type": "text/xml"}
            )
        return html(BODY)

    root = setup(
        tmp_path,
        url="https://search.example.invalid/news/search?q=sau+sinh&format=rss",
        stream="search_engine",
        unwrap_param="url",
    )
    collect(engine, root, tmp_path, handle)
    assert "https://publisher.example.invalid/sau-sinh" in requested
    assert not any("apiclick" in url for url in requested)


def test_publisher_403_in_search_results_stops_only_that_publisher(engine, tmp_path: Path):
    now = datetime.now(UTC)
    items = [
        ("Sau sinh 1", "https://refuses.example.invalid/a", now),
        ("Sau sinh 2", "https://refuses.example.invalid/b", now - timedelta(hours=1)),
        ("Sau sinh 3", "https://welcomes.example.invalid/c", now - timedelta(hours=2)),
    ]
    requested: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        requested.append(f"{request.url.host}{request.url.path}")
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.host == "search.example.invalid":
            return httpx.Response(
                200, text=dated_feed(*items), headers={"content-type": "text/xml"}
            )
        if request.url.host == "refuses.example.invalid":
            return httpx.Response(403)
        return html(BODY)

    root = setup(
        tmp_path,
        url="https://search.example.invalid/news?format=rss",
        stream="search_engine",
    )
    run_id = collect(engine, root, tmp_path, handle)
    assert "refuses.example.invalid/a" in requested
    assert "refuses.example.invalid/b" not in requested
    assert "welcomes.example.invalid/c" in requested
    links = frontier(engine)
    assert links["https://refuses.example.invalid/b"].status == "budget"
    assert links["https://welcomes.example.invalid/c"].status == "stored"
    with Session(engine) as session:
        assert session.get(CrawlRun, run_id).metrics["sources"]["live_rss"]["new"] == 1


def test_list_pages_are_followed_up_to_max_pages(engine, tmp_path: Path) -> None:
    requested: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        requested.append(path)
        if path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if path.startswith("/tag"):
            return httpx.Response(
                200,
                text=f'<a href="/story{path[-1]}">Chăm sóc sau sinh {path}</a>',
                headers={"content-type": "text/html"},
            )
        return html(BODY + path)

    root = setup(
        tmp_path,
        connector="web_list",
        stream="web_crawl",
        url="https://news.example.invalid/tag/1",
        page_url="https://news.example.invalid/tag/page/{page}",
        max_pages=3,
    )
    collect(engine, root, tmp_path, handle)
    assert {"/tag/1", "/tag/page/2", "/tag/page/3"} <= set(requested)
    with Session(engine) as session:
        documents = list(session.scalars(select(RawDocument)))
        assert len(documents) == 3
        assert all(not raw.details["from_query_feed"] for raw in documents)


def test_only_a_backfill_crawl_reads_backfill_max_pages(engine, tmp_path: Path) -> None:
    requested: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        requested.append(path)
        if path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if path.startswith("/tag"):
            return httpx.Response(
                200,
                text=f'<a href="/story{path[-1]}">Chăm sóc sau sinh {path}</a>',
                headers={"content-type": "text/html"},
            )
        return html(BODY + path)

    root = setup(
        tmp_path,
        connector="web_list",
        stream="web_crawl",
        url="https://news.example.invalid/tag/1",
        page_url="https://news.example.invalid/tag/page/{page}",
        max_pages=2,
        backfill_max_pages=4,
    )
    collect(engine, root, tmp_path, handle)
    pages = {path for path in requested if path.startswith("/tag")}
    assert pages == {"/tag/1", "/tag/page/2"}
    requested.clear()
    with httpx.Client(transport=httpx.MockTransport(handle)) as http:
        run_collection(
            engine,
            load_config(root),
            http,
            root,
            tmp_path / "out",
            sleep=lambda _: None,
            backfill_days=84,
        )
    pages = {path for path in requested if path.startswith("/tag")}
    assert pages == {"/tag/1", "/tag/page/2", "/tag/page/3", "/tag/page/4"}
    # The deeper pages are a per-run override; the loaded configuration is not changed.
    assert load_config(root).sources.sources[-1].max_pages == 2


@pytest.mark.parametrize("same_poll", [True, False])
def test_discovery_miss_does_not_block_a_query_feed(engine, tmp_path: Path, same_poll):
    url = "https://news.example.invalid/story"
    feed_paths = {"/rss"}
    fetched = []
    now = datetime.now(UTC)

    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if path in {"/rss", "/search", "/tag/postpartum"}:
            entries = [("A new business opens", url, now)] if path in feed_paths else []
            return httpx.Response(
                200, text=dated_feed(*entries), headers={"content-type": "text/xml"}
            )
        assert path == "/story"
        fetched.append(path)
        return html(f"Một trung tâm ở cữ khai trương gói chăm sóc sau sinh tại nhà. {BODY}")

    root = setup(
        tmp_path,
        sources=[
            source(discovery_filter="scope_hints"),
            source(
                id="query_feed",
                stream="search_engine",
                url="https://news.example.invalid/search",
                query_url="https://news.example.invalid/tag/{query}",
                query_terms=["postpartum"],
                discovery_filter="scope_hints",
            ),
        ],
        crawler={"max_workers": 1},
    )
    if not same_poll:
        collect(engine, root, tmp_path, handle)
        assert frontier(engine)[url].reason == "discovery"
        assert fetched == []

    feed_paths.add("/tag/postpartum")
    collect(engine, root, tmp_path, handle)
    collect(engine, root, tmp_path, handle)
    assert fetched == ["/story"]
    row = frontier(engine)[url]
    assert (row.status, row.source_id, row.stream, row.attempts) == (
        "stored",
        "query_feed",
        "search_engine",
        1,
    )
    with Session(engine) as session:
        raw = session.scalars(select(RawDocument)).one()
        assert raw.source_id == "query_feed"
        assert set(raw.details["relevance_filter"]["eligible_scopes"]) == {
            "o_cu",
            "cham_soc_sau_sinh",
        }


def test_keyword_feed_budget_leftover_is_retried_after_it_leaves_feed(engine, tmp_path: Path):
    base = "https://news.example.invalid"
    now = datetime.now(UTC)
    entries = [("Startup opens", f"{base}/{i}", now) for i in range(2)]

    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if path in {"/rss", "/tag/postpartum"}:
            body = dated_feed(*entries) if path == "/tag/postpartum" else dated_feed()
            return httpx.Response(200, text=body, headers={"content-type": "text/xml"})
        return html(BODY + path)

    root = setup(
        tmp_path,
        query_url=f"{base}/tag/{{query}}",
        query_terms=["postpartum"],
        discovery_filter="scope_hints",
        crawler={"max_items_per_source": 1},
    )
    collect(engine, root, tmp_path, handle)
    assert frontier(engine)[f"{base}/1"].status == "budget"
    entries.clear()
    collect(engine, root, tmp_path, handle)
    assert frontier(engine)[f"{base}/1"].status == "stored"


def test_sheet_two_counts_unique_links_across_polls(engine, tmp_path: Path) -> None:
    root = setup(tmp_path)
    collect(engine, root, tmp_path, handler)
    collect(engine, root, tmp_path, handler)
    with Session(engine) as session:
        streams = latest_streams(session, demo=False)
    totals = streams["newsletter_website"]
    assert (totals["collected"], totals["kept"], totals["rejected"]) == (2, 1, 1)
    assert totals["rejected_rate"] == 50.0


def query_handler(requested: list[str], *, atom: bool = False):
    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        requested.append(str(request.url))
        if path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if path == "/tag/postpartum/feed/":
            # The tag already selects the topic, so an untopical title is still fetched.
            if atom:
                return httpx.Response(
                    200,
                    text=(
                        '<feed xmlns="http://www.w3.org/2005/Atom"><title>T</title>'
                        "<entry><title>Startup raises seed round</title>"
                        '<link href="https://news.example.invalid/q1"/></entry>'
                        "<entry><title>Duplicate</title>"
                        '<link href="https://news.example.invalid/ok"/></entry></feed>'
                    ),
                    headers={"content-type": "application/atom+xml"},
                )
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


@pytest.mark.parametrize("atom", [False, True])
def test_query_feeds_run_first_and_deduplicate(engine, tmp_path: Path, monkeypatch, atom) -> None:
    monkeypatch.setenv("CONTACT_EMAIL", "test@example.invalid")
    root = setup(
        tmp_path,
        query_url="https://news.example.invalid/tag/{query}/feed/",
        query_terms=["postpartum", "missing"],
        region="SG",
    )
    requested: list[str] = []
    run_id = collect(engine, root, tmp_path, query_handler(requested, atom=atom))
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


def test_query_feed_on_internal_host_is_denied(engine, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("CONTACT_EMAIL", "test@example.invalid")
    root = setup(
        tmp_path,
        query_url="http://10.0.0.9/tag/{query}/feed/",
        query_terms=["postpartum"],
    )
    requested: list[str] = []
    run_id = collect(engine, root, tmp_path, query_handler(requested))
    assert not any("10.0.0.9" in url for url in requested)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None
        stats = run.metrics["sources"]["live_rss"]
        assert stats["feeds_failed"] == 1 and "Non-public host" in stats["error"]
        assert stats["new"] == 1


def test_scheduled_poll_is_skipped_while_another_poll_runs(monkeypatch, caplog) -> None:
    from bc02 import cli

    def busy() -> None:
        raise LockBusy("Job collection is already running")

    monkeypatch.setattr(cli, "crawl", busy)
    cli.poll()
    assert "poll skipped" in caplog.text


def test_weekly_job_processes_and_reports_without_crawling(monkeypatch) -> None:
    from bc02 import cli

    called: list[str] = []
    monkeypatch.setattr(cli, "fixture_job", lambda: called.append("fixture"))
    monkeypatch.setattr(cli, "crawl", lambda: called.append("crawl"))
    monkeypatch.setattr(cli, "process", lambda: called.append("process"))
    monkeypatch.setattr(cli, "report", lambda demo: called.append(f"report:{demo}"))
    cli.scheduled_job()
    assert called == ["process", "report:False"]
