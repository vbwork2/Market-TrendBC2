"""Published-version, workspace and reader regression cases using offline clients."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from dashboard_helpers import active_view, choose_page, native_app
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_chat import QUESTION, ScriptedModel
from test_process import VerifiedLLM, seed

from bc02 import config as configuration
from bc02.adapters.clients import FakeEmbeddingClient
from bc02.chat import store
from bc02.chat.assistant import Route, ask, resolve_context, retrieve
from bc02.chat.context import ChatContext
from bc02.chat.index import build_index, index_after_publish
from bc02.dashboard.briefs import markdown_brief
from bc02.dashboard.follows import Follows
from bc02.dashboard.reports import published_report
from bc02.dashboard.repository import published_rows
from bc02.db.models import Article, CrawlRun, Domain, EnrichmentRun, RawDocument, StoryDomain
from bc02.delivery.excel import NOTICE
from bc02.pipeline.discourse import agreement, load_annotations, load_codebook, samples
from bc02.pipeline.process import run_processing
from bc02.pipeline.runner import run_fixture
from bc02.pipeline.topic_profiles import UPDATED, catalogue, changes, story_version, timeline

SCOPE = "o_cu"
TOPIC = "o_cu/gia_goi_dich_vu"
PUBLISHED = datetime(2026, 11, 12, 2, tzinfo=UTC)


@pytest.fixture
def versions(engine):
    config = configuration.load_config()
    old = run_fixture(engine, config)
    new = run_fixture(engine, config)
    with Session(engine) as session:
        past = session.get(CrawlRun, old)
        future = session.get(CrawlRun, new)
        past.started_at = PUBLISHED - timedelta(days=8)
        past.metrics = {**past.metrics, "published_at": (PUBLISHED - timedelta(days=4)).isoformat()}
        future.started_at = PUBLISHED - timedelta(days=1)
        future.metrics = {**future.metrics, "published_at": PUBLISHED.isoformat()}
        before = session.scalar(
            select(StoryDomain).where(
                StoryDomain.run_id == old,
                StoryDomain.domain_id == SCOPE,
            )
        )
        after = session.get(StoryDomain, (before.story_id, SCOPE, new))
        after.summary = "Bản cập nhật xác nhận giá 1400 won cho gói 14 ngày."
        enrichment = session.scalar(
            select(EnrichmentRun).where(
                EnrichmentRun.run_id == new,
                EnrichmentRun.domain_id == SCOPE,
                EnrichmentRun.story_id == before.story_id,
            )
        )
        raw = session.get(RawDocument, enrichment.result["article_ids"][0])
        article_id = "fixture-later-version"
        session.add(
            RawDocument(
                id=article_id,
                source_id=raw.source_id,
                run_id=new,
                canonical_url=raw.canonical_url,
                content_hash=article_id,
                text=after.summary,
            )
        )
        session.flush()
        session.add(
            Article(
                id=article_id,
                story_id=before.story_id,
                title="Bản sửa",
                language="vi",
                embedding=FakeEmbeddingClient().embed(after.summary),
            )
        )
        enrichment.result = {
            **enrichment.result,
            "article_ids": [article_id],
            "verified": True,
            "claims": [
                {"field": "summary", "text": after.summary, "source_url": raw.canonical_url}
            ],
        }
        held = next(domain for domain in config.domains if domain.domain_id != SCOPE)
        future.metrics = {
            **future.metrics,
            "publication": {**future.metrics["publication"], held.domain_id: False},
        }
        future.status = "held"
        session.get(Domain, held.domain_id).published_run_id = old
        story = before.story_id
        session.commit()
    return config, old, new, story, held.domain_id


def test_old_snapshot_cannot_see_later_chunk_even_at_same_url(engine, versions):
    config, old, new, story, _ = versions
    embedding = FakeEmbeddingClient()
    build_index(engine, config, embedding, demo=True)
    rows = published_rows(engine, True, include_history=True, evidence=True)
    older = [row for row in rows if story_version(row) == (SCOPE, story, old)]
    newer = [row for row in rows if story_version(row) == (SCOPE, story, new)]
    _, old_chunks = retrieve(engine, config, embedding, older, "giá 1400 won")
    _, new_chunks = retrieve(engine, config, embedding, newer, "giá 1400 won")
    assert old_chunks and all("1400 won" not in item.text for item in old_chunks)
    assert any("1400 won" in item.text for item in new_chunks)
    known = published_rows(
        engine,
        True,
        include_history=True,
        evidence=True,
        as_of=PUBLISHED - timedelta(days=2),
    )
    assert {row["run_id"] for row in known} == {old}


def test_changes_and_reports_use_each_scopes_own_published_versions(engine, versions):
    config, old, new, story, held = versions
    rows = published_rows(engine, True, include_history=True, evidence=True)
    active = [row for row in rows if row["current"]]
    topic = catalogue(config)[TOPIC]
    result = changes(rows, [topic], active)
    assert [(item.kind, item.row["story_id"]) for item in result] == [(UPDATED, story)]
    assert len(timeline(rows, topic)) == len(
        {row["story_id"] for row in active if row["domain_id"] == SCOPE}
    )
    report = published_report(engine, config, snapshots=rows, demo=True)
    assert report.periods[SCOPE] == new and report.periods[held] == old
    assert report.filename.startswith("FIXTURE_") and report.subject.startswith("[FIXTURE]")
    with pytest.raises(ValueError, match="data mode"):
        published_report(engine, config, snapshots=rows)
    draft = markdown_brief("Tổng hợp chi phí", [(item.row, item.kind) for item in result], config)
    assert "1400 won" in draft and "Nguồn 1" in draft and NOTICE in draft
    assert published_rows(engine, False, include_history=True, evidence=True) == []


def test_explicit_calendar_week_and_followup_filters(engine, versions):
    config, old, _, _, _ = versions
    rows = published_rows(engine, True, include_history=True, evidence=True)
    route = Route(
        intent="report", domain_ids=[], weeks=[], countries=[], search_query="", remember=[]
    )
    context = ChatContext(TOPIC, (SCOPE,), snapshots=((SCOPE, old),))
    scoped, context = resolve_context(rows, route, context, "Ở Hàn thì sao?", config, PUBLISHED)
    assert not scoped and context.countries == ("Hàn Quốc",) and context.topic_id == TOPIC
    assert context.snapshots == ((SCOPE, old),)
    scoped, context = resolve_context(rows, route, context, "Dịch vụ thai sản", config, PUBLISHED)
    assert scoped and context.domains == ("thai_san",)
    assert not (context.topic_id or context.countries or context.snapshots)
    model = ScriptedModel(route={"intent": "report"})
    reply = ask(
        engine,
        config,
        model,
        FakeEmbeddingClient(),
        "workspace",
        store.new_session(engine, "workspace"),
        "Kỳ này có gì mới?",
        now=PUBLISHED + timedelta(days=10),
        demo=True,
    )
    assert reply.status == "no_published_data" and "chat_answer" not in model.stages()


def test_index_failure_leaves_publication_and_retry_repairs_it(engine, monkeypatch):
    import bc02.chat.index as index

    seed(engine)
    config = configuration.load_config()
    with monkeypatch.context() as failed:

        def unavailable(*args, **kwargs):
            raise ValueError("fixture embedding unavailable")

        failed.setattr(index, "build_index", unavailable)
        run = run_processing(engine, config, llm=VerifiedLLM(), embedding=FakeEmbeddingClient())
    with Session(engine) as session:
        batch = session.get(CrawlRun, run)
        assert batch.status == "published"
        assert batch.metrics["chat_index"] == {"attempts": 1, "status": "pending"}
    index_after_publish(engine, config, FakeEmbeddingClient(), "next-run")
    with Session(engine) as session:
        index_state = session.get(CrawlRun, run).metrics["chat_index"]
        assert index_state["attempts"] == 2 and index_state["status"] == "ready"
        assert all(
            count["eligible"] == count["indexed"] > 0 for count in index_state["coverage"].values()
        )
    assert build_index(engine, config, FakeEmbeddingClient())["story_docs"] == 0


def test_provider_failure_has_distinct_status_and_logs_no_provider_text(engine, versions):
    class Broken(ScriptedModel):
        def request(self, *args, **kwargs):
            raise ValueError("private provider response")

    config, *_ = versions
    log = store.new_session(engine, "workspace")
    reply = ask(
        engine, config, Broken(), FakeEmbeddingClient(), "workspace", log, QUESTION, demo=True
    )
    assert reply.status == "provider_error"
    assert "private provider response" not in json.dumps(store.answer_logs(engine, log)[0].payload)


def test_discourse_review_uses_published_claim_versions(engine, versions):
    book = load_codebook()
    allowed = samples(published_rows(engine, True, include_history=True, evidence=True))
    claim = next(iter(allowed.values()))
    label = {
        "claim_id": claim.id,
        "evidence_ids": [claim.id],
        "stance": "unclear",
        "frame_labels": ["access"],
        "source_role": "reporting",
        "review_status": "independently_reviewed",
        "method_version": book.version,
    }
    left = load_annotations(json.dumps([label]).encode(), allowed, book)
    right = load_annotations(
        json.dumps([{**label, "frame_labels": ["unclear"]}]).encode(), allowed, book
    )
    assert agreement(left, right, allowed)[0]["Tỷ lệ đồng thuận"] == 0
    with pytest.raises(ValueError):
        load_annotations(
            json.dumps([{**label, "evidence_ids": ["unpublished"]}]).encode(), allowed, book
        )


def test_product_navigation_and_session_draft(engine, versions, monkeypatch, tmp_path):
    config, *_ = versions
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    monkeypatch.setenv("BC02_FIXTURE_DEMO", "1")
    monkeypatch.setenv("TEST_DATABASE_URL", str(engine.url))
    app = native_app()
    choose_page(app.run(), "Tổng quan kỳ")
    # The workspace places Profiles beside the reading pages when the assistant is enabled.
    assert app.sidebar.radio(key="navigation").options == [
        "Tổng quan",
        "Xu hướng",
        "Thị trường",
        "Tin & nguồn",
        "Trợ lý",
        "Báo cáo",
        "Tôi",
        "Luồng thông tin",
        "Vận hành hệ thống",
    ]
    assert not app.exception and active_view(app) == "Tổng quan kỳ"
    assert app.header[0].value == "Tổng quan"
    assert app.segmented_control(key="views-Tổng quan kỳ").options == [
        "Tổng quan nhanh",
        "Tổng quan kỳ",
    ]
    choose_page(app, "Cập nhật của tôi")
    assert not app.exception and active_view(app) == "Cập nhật của tôi"
    app.segmented_control(key="update_mode").set_value("Tất cả chủ đề").run()
    next(button for button in app.button if button.label == "Xem diễn biến").click().run()
    assert not app.exception and active_view(app) == "Cập nhật của tôi"
    assert "update_detail" in app.session_state
    assert any(item.value.startswith("Diễn biến · ") for item in app.subheader)
    next(button for button in app.button if button.label == "Theo dõi chủ đề").click().run()
    next(button for button in app.button if button.label == "Thêm vào bản tổng hợp").click().run()
    next(button for button in app.button if button.label == "Mở hồ sơ chủ đề đầy đủ").click().run()
    assert not app.exception and active_view(app) == "Chủ đề"
    next(button for button in app.button if button.label == "Hỏi về chủ đề").click().run()
    assert not app.exception and active_view(app) == "Hỏi đáp"
    assert app.sidebar.radio(key="navigation").value == "Trợ lý"
    assert app.session_state["chat_context"].snapshots
    # The suggested question waits for a click; nothing is asked on arrival.
    assert app.session_state["chat_handoff"]
    assert "chat_suggestion" not in app.session_state
    choose_page(app, "Bản tổng hợp")
    assert not app.exception and any(
        item.proto.label == "Tải bản Markdown" for item in app.get("download_button")
    )
    assert all(item.label != "Chủ đề và thay đổi trong kỳ" for item in app.expander)
    choose_page(app, "Hỏi đáp")
    choose_page(app, "Báo cáo")
    assert not app.exception and active_view(app) == "Bản tổng hợp"
    app.segmented_control(key="views-Bản tổng hợp").set_value("Báo cáo").run()
    assert not app.exception and active_view(app) == "Báo cáo"
    assert any(item.label == "Chủ đề và thay đổi trong kỳ" for item in app.expander)
    legacy = native_app()
    legacy.query_params["page"] = "Báo cáo"
    legacy.run()
    assert not legacy.exception and active_view(legacy) == "Báo cáo"
    assert len(legacy.get("download_button")) == 2
    assert legacy.sidebar.radio(key="navigation").value == "Báo cáo"
    assert any(item.label == "Chủ đề và thay đổi trong kỳ" for item in legacy.expander)

    choose_page(app, "Vận hành")
    # The review page is a view of Vận hành hệ thống, shown only when enabled.
    assert "Rà soát diễn ngôn" not in app.segmented_control(key="views-Vận hành").options
    config.pipeline.dashboard.discourse_review = True
    app.run()
    assert "Rà soát diễn ngôn" in app.segmented_control(key="views-Vận hành").options


def test_follow_state_survives_reopen_and_is_workspace_scoped(tmp_path):
    path = tmp_path / "workspace.db"
    first = Follows(path, "one")
    first.toggle(TOPIC, True)
    first.mark(TOPIC, "story", "revision")
    assert Follows(path, "one").read() == ({TOPIC}, {(TOPIC, "story", "revision")})
    assert Follows(path, "two").read() == (set(), set())


def open_workspace(engine, config, monkeypatch, tmp_path):
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    monkeypatch.setenv("BC02_FIXTURE_DEMO", "1")
    monkeypatch.setenv("TEST_DATABASE_URL", str(engine.url))
    return native_app().run()


def test_news_page_filters_by_stream_and_dimension_and_ranks_within_streams(
    engine, versions, monkeypatch, tmp_path
):
    from bc02.dashboard.hub import STREAM_LABELS

    config, *_ = versions
    app = open_workspace(engine, config, monkeypatch, tmp_path)
    choose_page(app, "Danh sách tin")
    assert not app.exception and app.header[0].value == "Tin & nguồn"
    # Same default as the page: every story of the runs that are current for some scope.
    history = published_rows(engine, True, include_history=True)
    current = {row["run_id"] for row in history if row["current"]}
    rows = [row for row in history if row["run_id"] in current]
    assert app.segmented_control(key="news-stream").options[0] == f"Cả 4 luồng · {len(rows)}"
    dimension = rows[0]["dimension"]
    app.segmented_control(key="news-dimension").set_value(dimension).run()
    assert not app.exception
    shown = [row for row in rows if row["dimension"] == dimension]
    assert app.segmented_control(key="news-stream").options[0] == f"Cả 4 luồng · {len(shown)}"

    app.segmented_control(key="news-view").set_value("Xếp hạng theo luồng").run()
    assert not app.exception
    blocks = {block.key for block in app.get("flex_container")}
    assert {f"rank-{stream}" for stream in STREAM_LABELS} <= blocks
    assert any("không đổi công thức" in item.value for item in app.caption)
    # Ranking reads published rows only and never starts a job.
    with Session(engine) as session:
        runs = session.scalar(select(func.count()).select_from(CrawlRun))
    assert runs == 2


def test_trend_and_market_pages_share_the_dimension_filter(engine, versions, monkeypatch, tmp_path):
    config, *_ = versions
    app = open_workspace(engine, config, monkeypatch, tmp_path)
    choose_page(app, "Xu hướng chủ đề")
    assert not app.exception and app.header[0].value == "Xu hướng"
    dimension = next(iter(config.pipeline.dimension_labels))
    app.segmented_control(key="view-dimension").set_value(dimension).run()
    assert not app.exception
    choose_page(app, "Số liệu thị trường")
    assert not app.exception and app.header[0].value == "Thị trường"
    assert app.segmented_control(key="view-dimension").value == dimension
    choose_page(app, "Danh sách tin")
    assert (
        not app.exception
        and not app.get("segmented_control")
        or all(control.key != "view-dimension" for control in app.get("segmented_control"))
    )
