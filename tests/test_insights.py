"""Market facts, information flow and chat helpers built from published snapshots only."""

from dashboard_helpers import active_view, choose_page, native_app
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_product_workspace import SCOPE, versions  # noqa: F401 - pytest fixture

from bc02 import config as configuration
from bc02.adapters.clients import FakeEmbeddingClient
from bc02.chat.assistant import Reply, story_card
from bc02.chat.context import ChatContext
from bc02.dashboard.chat import (
    cited_facts,
    cited_rows,
    follow_ups,
    reply_details,
    starter_questions,
)
from bc02.dashboard.repository import published_rows, story_trails
from bc02.db.models import Article, EnrichmentRun, RawDocument
from bc02.pipeline.discourse import load_codebook
from bc02.pipeline.insights import (
    coverage,
    fact_rows,
    first_sources,
    pathway,
    pathways,
    role_weeks,
)
from bc02.pipeline.runner import run_fixture

ROLES = {"official": "Cơ quan", "reporting": "Báo chí", "community": "Cộng đồng"}
PRICE = {
    "kind": "price",
    "entity": "Gói 14 ngày",
    "value": "3.500.000",
    "unit": "KRW",
    "as_of": "2026-10",
}


def step(role: str, published: str | None, host: str = "a.example", language: str = "vi"):
    return {
        "url": f"https://{host}/{role}",
        "host": host,
        "source": host,
        "stream": "web_crawl",
        "role": role,
        "language": language,
        "published_at": published,
    }


def story(story_id: str, run: str, period: str, **extra):
    row = {
        "story_id": story_id,
        "domain_id": SCOPE,
        "run_id": run,
        "period_at": period,
        "period_executed_at": period,
        "week": period[:10],
        "title": f"Tin {story_id}",
        "summary": "Tóm tắt",
        "country": "Hàn Quốc",
        "links": ["https://a.example/1"],
        "flags": [],
        "flag_reasons": [],
        "topics": ["gia_goi_dich_vu"],
        "dimension": "market",
        "published_date": "2026-11-03",
        "collected_date": "2026-11-04",
        "current": True,
        "facts": [],
        "trail": [],
    }
    return row | extra


def test_fact_rows_use_latest_version_and_keep_gaps_visible():
    old = story("s1", "r1", "2026-11-02T00:00:00+00:00", facts=[PRICE])
    new = story(
        "s1",
        "r2",
        "2026-11-09T00:00:00+00:00",
        facts=[PRICE | {"value": "3.800.000", "as_of": "[Chưa có thông tin]"}],
    )
    other = story("s2", "r2", "2026-11-09T00:00:00+00:00", country="Nhật Bản", facts=[])
    facts = fact_rows([old, new, other], {SCOPE: "Ở cữ"})
    assert [fact["value"] for fact in facts] == ["3.800.000"]
    assert facts[0]["incomplete"] and facts[0]["scope"] == "Ở cữ"
    countries, table = coverage(facts)
    assert countries == ["Hàn Quốc"]
    assert table == [{"Loại số liệu": "Giá và chi phí", "Hàn Quốc": 1}]


def test_flow_orders_dated_sources_and_never_counts_undated_as_first():
    row = story(
        "s1",
        "r1",
        "2026-11-02T00:00:00+00:00",
        trail=[
            step("reporting", "2026-11-01T00:00:00+00:00"),
            step("reporting", "2026-11-02T00:00:00+00:00", "b.example"),
            step("community", "2026-11-03T00:00:00+00:00", "c.example", "ja"),
            step("official", None, "d.example"),
        ],
    )
    single = story("s2", "r1", "2026-11-02T00:00:00+00:00", trail=[step("official", None)])
    undated = story("s3", "r1", "2026-11-02T00:00:00+00:00", published_date="", collected_date="")
    assert pathway(row, ROLES) == ("Báo chí", "Cộng đồng")
    assert pathways([row, single], ROLES) == [
        {"Thứ tự xuất hiện": "Báo chí → Cộng đồng", "Số tin": 1}
    ]
    assert first_sources([row, single], ROLES) == {"Báo chí": 1}
    series, missing = role_weeks([row, undated], ROLES)
    assert missing == 1
    assert {label: sum(counts.values()) for label, counts in series.items()} == {
        "Báo chí": 1,
        "Cộng đồng": 1,
        "Cơ quan": 1,
    }


def test_source_role_overrides_group_and_unknown_role_is_unclear():
    codebook = load_codebook()
    assert codebook.role_of("kr_mohw_press", "global_health") == "official"
    assert codebook.role_of("vnexpress_suc_khoe", "global_health") == "reporting"
    assert codebook.role_of("new_source", "parent_communities") == "community"
    assert codebook.role_of("new_source", "unknown_group") == "unclear"


def test_story_trails_hold_only_published_links_and_no_text(engine):
    config = configuration.load_config()
    run_fixture(engine, config)
    rows = published_rows(engine, True, include_history=True, evidence=True)
    target = rows[0]
    with Session(engine) as session:
        raw = session.scalar(
            select(RawDocument).where(RawDocument.canonical_url == target["links"][0])
        )
        # An article that joined the story after publication must stay invisible.
        session.add(
            RawDocument(
                id="late-article",
                source_id=raw.source_id,
                run_id=raw.run_id,
                canonical_url="https://late.example.invalid/unpublished",
                content_hash="late",
                text="Nội dung chưa xuất bản",
            )
        )
        session.flush()
        session.add(
            Article(
                id="late-article",
                story_id=target["story_id"],
                title="Bài chưa xuất bản",
                language="vi",
                embedding=FakeEmbeddingClient().embed("late"),
            )
        )
        session.commit()
    trails = story_trails(engine, rows)
    steps = trails[f"{target['run_id']}:{target['story_id']}"]
    assert steps and {item["url"] for item in steps} <= set(target["links"])
    assert all("text" not in item for item in steps)
    assert all(item["role"] in load_codebook().source_roles for item in steps)


def test_chat_helpers_ground_facts_and_follow_ups_in_cited_stories():
    config = configuration.load_config()
    row = story("s1", "r1", "2026-11-02T00:00:00+00:00", facts=[PRICE])
    sources = [
        {"n": 1, "kind": "fact", "title": "Số liệu do hệ thống tính", "text": "x"},
        {"n": 2, "kind": "story", "story": [SCOPE, "s1", "r1"]},
        {"n": 3, "kind": "chunk", "story": [SCOPE, "s1", "r1"]},
        {"n": 4, "kind": "story", "story": [SCOPE, "missing", "r1"]},
    ]
    stories = cited_rows(sources, [row])
    assert stories == [row]
    assert cited_facts(stories)[0]["Giá trị"] == "3.500.000"
    # Audit 24/11/2026: a figure the answer already states is not repeated under it.
    assert cited_facts(stories, "Gói 14 ngày giá 3.500.000 KRW [2].") == []
    assert cited_facts(stories, "Gói ở cữ có giá 3,500,000 KRW [2].") == []
    assert cited_facts(stories, "Có 3 gói, khoảng 500 phòng và giá chưa được báo [000].")
    context = ChatContext(topic_id=f"{SCOPE}/gia_goi_dich_vu")
    questions = follow_ups(stories, context, config)
    # Audit 24/11/2026: a story without two dated sources has no order to show.
    assert len(questions) == 3 and not any("Tin s1" in text for text in questions)
    dated = row | {
        "trail": [
            {"role": "press", "host": "a.example", "published_at": "2026-11-03"},
            {"role": "community", "host": "b.example", "published_at": "2026-11-04"},
        ]
    }
    assert "Tin s1" in follow_ups([dated], context, config)[0]
    assert follow_ups([], ChatContext(), config) == ["So sánh kỳ này với kỳ trước"]
    starters = starter_questions([row], config)
    assert any("Hàn Quốc" in text for text in starters) and len(starters) <= 4


def test_story_card_tells_model_the_observed_source_order():
    config = configuration.load_config()
    row = story(
        "s1",
        "r1",
        "2026-11-02T00:00:00+00:00",
        independent_sources=1,
        language="ko",
        highlights=[],
        product_specs=[],
        trail=[step("reporting", "2026-11-01T00:00:00+00:00", "news.example", "ko")],
    )
    text = story_card("S1", row, config)
    assert "Nguồn theo thứ tự đăng · 2026-11-01 Báo chí và nguồn đưa tin (news.example, ko)" in text


def test_market_page_and_flow_tab_render_published_facts(
    engine,
    versions,  # noqa: F811
    monkeypatch,
    tmp_path,
):
    config, _, new, story_id, _ = versions
    with Session(engine) as session:
        enrichment = session.scalar(
            select(EnrichmentRun).where(
                EnrichmentRun.run_id == new,
                EnrichmentRun.domain_id == SCOPE,
                EnrichmentRun.story_id == story_id,
            )
        )
        enrichment.result = {**enrichment.result, "facts": [PRICE]}
        session.commit()
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    monkeypatch.setattr(configuration, "load_config", lambda: config)
    monkeypatch.setenv("BC02_FIXTURE_DEMO", "1")
    monkeypatch.setenv("TEST_DATABASE_URL", str(engine.url))
    app = native_app()
    app.query_params["page"] = "Số liệu thị trường"
    app.run()
    assert not app.exception and active_view(app) == "Số liệu thị trường"
    assert [metric.value for metric in app.metric][:2] == ["1", "1"]
    assert any(item.value == "Số liệu thay đổi giữa các kỳ" for item in app.subheader)
    choose_page(app, "Cập nhật của tôi")
    assert not app.exception
    app.segmented_control(key="update_mode").set_value("Điều đáng chú ý").run()
    assert any(item.value == "Điều đáng chú ý" for item in app.subheader)
    topic = f"{SCOPE}/gia_goi_dich_vu"
    app.session_state["topic_profile"] = topic
    app.session_state[f"profile-tab-{topic}"] = "Luồng thông tin"
    choose_page(app, "Chủ đề")
    assert not app.exception and app.subheader[0].value == "Giá và gói dịch vụ"
    assert any(item.value == "Nhóm nguồn đưa tin theo tuần" for item in app.subheader)


def test_chat_fact_table_and_details_stay_short_under_a_short_answer():
    """Audit 24/11/2026: the Night Nanny answer repeated every fact and listed index counts."""
    config = configuration.load_config()
    missing = "[Chưa có thông tin]"
    facts = [
        {"kind": "service", "entity": "Luna", "value": "chăm sóc ban đêm", "unit": missing},
        {"kind": "price", "entity": "Luna", "value": "66.000", "unit": "yên/đêm"},
        {"kind": "price", "entity": "Luna", "value": "1.100", "unit": "yên phí đi lại"},
        {"kind": "capacity", "entity": "Luna", "value": "0–4 tháng tuổi", "unit": "trẻ"},
    ]
    row = story("s1", "r1", "2026-11-02T00:00:00+00:00", facts=[f | {"as_of": "x"} for f in facts])
    answer = "Giá 66.000 yên mỗi đêm [1]. Phí đi lại 1.100 yên [1]."
    table = cited_facts([row], answer)
    # Only the figure the answer left out stays; the single story's context columns go away.
    assert [item["Giá trị"] for item in table] == ["0–4 tháng tuổi"]
    both = cited_facts([row])
    assert len(both) == 3 and not {"Thực thể", "Quốc gia", "Tin"} & set(both[0])

    # 26/11/2026: the index notice moved out of the answer text into this detail line.
    reply = Reply(
        answer,
        "report",
        status="index_pending",
        index_coverage={("cham_soc_sau_sinh", "r1"): (4, 0)},
        periods={"cham_soc_sau_sinh": ("2026-11-23", "2026-09-21", "2026-11-02")},
    )
    assert reply_details(reply, config) == [
        "Đã tìm trong Chăm sóc sau sinh · 3 kỳ, 21/09/2026 – 29/11/2026",
        "Một số tin mới đang được lập chỉ mục; câu trả lời dùng các tin đã sẵn sàng.",
    ]
    # A reply whose text already carries the notice does not repeat it below.
    noted = Reply(
        "[Chưa có thông tin] Một số tin mới đang được lập chỉ mục nên tôi chưa tìm được.",
        "report",
        status="index_pending",
        periods={"cham_soc_sau_sinh": ("2026-11-23",)},
    )
    assert len(reply_details(noted, config)) == 1
    single = Reply("x", "report", periods={"cham_soc_sau_sinh": ("2026-11-23",)})
    assert reply_details(single, config) == [
        "Đã tìm trong Chăm sóc sau sinh · 23/11/2026 – 29/11/2026"
    ]
