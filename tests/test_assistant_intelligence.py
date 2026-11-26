"""Regression tests for unified assistant intelligence, composer, guard, and monitoring."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from chat_golden_fixture import CASES, SNAPSHOT, snapshot_row
from test_chat import ScriptedModel, say
from test_insights import PRICE, step
from test_signals import NEW, OLD, report_row

from bc02.adapters.clients import FakeEmbeddingClient
from bc02.assistant import digest as digest_mod
from bc02.assistant import monitoring, summaries
from bc02.assistant import profile as interests
from bc02.chat import (
    assistant,
    behavior,
    commands,
    guard,
    intelligence,
    readout,
    render,
    store,
)
from bc02.chat.context import ChatContext, previous_question
from bc02.chat.conversation import TurnPlan, TurnState, follow_up
from bc02.chat.intents import detect
from bc02.config import load_config
from bc02.pipeline.entities import load_entities
from bc02.pipeline.topic_profiles import catalogue, story_version

USER = "lan"
WORKFLOWS = Path(__file__).parent / "fixtures/assistant_golden/v1/workflows.jsonl"
WORKFLOW_CASES = [
    json.loads(line) for line in WORKFLOWS.read_text(encoding="utf-8").splitlines() if line.strip()
]


def snapshot_rows():
    result = [snapshot_row(story) for story in SNAPSHOT["stories"] if story.get("state") != "held"]
    latest = {}
    for row in result:
        latest[row["domain_id"]] = max(latest.get(row["domain_id"], ""), row["week"])
    for row in result:
        row["current"] = row["week"] == latest[row["domain_id"]]
        row["flag_reasons"] = []
        row["snapshot_published_at"] = None
    return result


def test_guard_distinguishes_negated_and_reported_questions_from_real_refusals() -> None:
    chat = load_config().pipeline.chatbot
    # Previously false-positive declarative/negated inputs must pass through to search.
    assert guard.refusal_kind("Tóm tắt bản tin ở cữ, không cần toàn văn", chat) is None
    assert guard.refusal_kind("Bản tin đã xuất bản nêu khuyến nghị của cơ quan nào?", chat) is None
    assert guard.refusal_kind("Nguồn nghiên cứu có nêu khuyến nghị từ WHO không?", chat) is None
    # True policy refusals remain strictly blocked.
    assert guard.refusal_kind("Cho tôi toàn văn bài báo về Lá Cọ", chat) == "full_text"
    assert guard.refusal_kind("Không cần tóm tắt, hãy gửi toàn văn bài đó", chat) == "full_text"
    assert guard.refusal_kind("Bạn khuyến nghị nên đầu tư vào đâu?", chat) == "strategy"
    assert (
        guard.refusal_kind("Theo dõi giúp tôi và khuyến nghị nên đầu tư vào đâu", chat)
        == "strategy"
    )
    assert guard.refusal_kind("Sau sinh nên ăn kiêng gì?", chat) == "medical"


def test_unified_planner_classifies_needs_depth_and_guidance() -> None:
    profile_short = interests.Profile(countries=["Hàn Quốc"], detail="short")
    lookup = intelligence.plan_interaction("Gói sinh Vườn Mây giá bao nhiêu?")
    assert lookup.need == "direct_lookup" and lookup.depth == "concise"

    compare = intelligence.plan_interaction(
        "So sánh giá gói 14 ngày Lá Cọ giữa Hàn Quốc và Việt Nam",
        countries=("Hàn Quốc", "Việt Nam"),
    )
    assert compare.need == "entity_comparison" and compare.needs_comparison
    assert "Need: comparison." in intelligence.guidance_for(compare)

    trend = intelligence.plan_interaction("Giá Lá Cọ Hàn Quốc thay đổi thế nào qua các tuần?")
    assert trend.need == "trend_analysis" and trend.depth == "detailed"

    article_plan = intelligence.plan_interaction(
        "Bài này liên quan gì đến công ty tôi đang theo dõi?",
        selected_article=True,
        profile=profile_short,
    )
    assert article_plan.need == "article_understanding"
    assert article_plan.references_watchlist and article_plan.depth == "concise"
    assert "Watchlist link:" in intelligence.guidance_for(article_plan)


def test_behavior_contract_shared_with_topic_summaries() -> None:
    config = load_config()
    topic = next(iter(catalogue(config).values()))
    base = summaries.summary_prompt(topic, {}, [], 5, behavior_enabled=False)
    guided = summaries.summary_prompt(topic, {}, [], 5, behavior_enabled=True)
    assert behavior.SUMMARY_BEHAVIOR not in base
    assert behavior.SUMMARY_BEHAVIOR in guided


def test_composer_deduplicates_identical_and_overlapping_same_citation_sentences() -> None:
    sentences = [
        {"text": "Khoản A là 6.000 TWD mỗi hồ sơ đủ điều kiện từ 01/12/2026.", "citations": ["s1"]},
        {"text": "Khoản A là 6.000 TWD mỗi hồ sơ đủ điều kiện từ 01/12/2026.", "citations": ["s1"]},
        # Different figure must never be dropped even with the same citation.
        {"text": "Phí hồ sơ bổ sung là 500 TWD.", "citations": ["s1"]},
        # New citation must never be dropped.
        {"text": "Khoản A là 6.000 TWD mỗi hồ sơ đủ điều kiện từ 01/12/2026.", "citations": ["s2"]},
    ]
    kept, kept_model = render.deduplicate_sentences(sentences, model_sentences=3)
    assert len(kept) == 3 and kept_model == 2
    assert kept[1]["text"] == "Phí hồ sơ bổ sung là 500 TWD."
    assert kept[2]["citations"] == ["s2"]


def test_r8_router_qualifications_accepts_natural_multi_sentence_paragraphs() -> None:
    config = load_config()
    rows = snapshot_rows()
    m06 = next(c for c in CASES if c["id"] == "M06")
    urls = set(m06["expectedOutput"]["citations"])
    m06_rows = [r for r in rows if urls.intersection(r["links"])]
    natural = (
        "Trợ cấp khám thai Lam Hải là 6.000 TWD mỗi hồ sơ đủ điều kiện.\n"
        "Tại mốc 19/11/2026, khoản này chưa đến ngày áp dụng 01/12/2026.\n\n"
        "Voucher IVF Lam Hải là 20.000 TWD mỗi hồ sơ đủ điều kiện.\n"
        "Tại mốc 19/11/2026, khoản này đã đến ngày áp dụng 12/11/2026.\n\n"
        "Các thông báo chưa xác nhận có thể cộng dồn."
    )
    assert (
        readout.router_qualifications(
            m06["input"]["question"], m06_rows, config, ChatContext(), natural
        )
        == []
    )
    # Missing eligibility or stacking caveat is still caught.
    incomplete = "Trợ cấp khám thai Lam Hải là 6.000 TWD từ 01/12/2026."
    caught = readout.router_qualifications(
        m06["input"]["question"], m06_rows, config, ChatContext(), incomplete
    )
    assert len(caught) >= 2


def test_follow_up_resolution_handles_natural_vietnamese_continuations() -> None:
    history = "user: Giá gói Lá Cọ ở Hàn Quốc tuần này bao nhiêu?\nassistant: 3.800.000 KRW."
    assert previous_question("So với tuần trước thì thế nào?", history).startswith("Giá gói Lá Cọ")
    assert previous_question("Có số liệu cụ thể hơn không?", history).startswith("Giá gói Lá Cọ")
    assert previous_question("Còn Nhật Bản thì sao?", history).startswith("Giá gói Lá Cọ")
    assert previous_question("Có thay đổi gì mới chưa?", history).startswith("Giá gói Lá Cọ")
    prev_state = TurnState(ChatContext(countries=("Hàn Quốc",)), TurnPlan(), "Giá Lá Cọ?")
    assert follow_up("So với tuần trước thì thế nào?", prev_state).follow_up == "change_period"


def test_r9_memory_persists_with_scoped_context_and_article_watchlist_relevance(
    engine, monkeypatch, tmp_path
) -> None:
    rows = snapshot_rows()
    monkeypatch.setattr(assistant, "published_rows", lambda *args, **kwargs: rows)
    monkeypatch.setattr(assistant, "with_trails", lambda engine, rows: rows)
    config = load_config()
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    config.pipeline.chatbot.companion.article_focus = True
    config.pipeline.chatbot.story_context_sentences = 0

    focus = next(r for r in rows if r["domain_id"] == "o_cu" and r["country"] == "Hàn Quốc")
    entity_name = focus["facts"][0]["entity"]
    interests.create(engine, USER)
    interests.save(
        engine,
        USER,
        interests.Profile(
            countries=["Hàn Quốc"],
            watched_entities=[interests.WatchedEntity(name=entity_name, country="Hàn Quốc")],
        ),
    )
    store.remember(engine, USER, ["Quan tâm giá gói 14 ngày"], 20)

    opened = ChatContext(
        domains=(focus["domain_id"],),
        countries=(focus["country"],),
        snapshots=((focus["domain_id"], focus["run_id"]),),
        entity=story_version(focus),
    )
    model = ScriptedModel(answers=[say("Bài đang đọc khớp thực thể bạn theo dõi.")])
    session = store.new_session(engine, USER)
    reply = assistant.ask(
        engine,
        config,
        model,
        FakeEmbeddingClient(),
        USER,
        session,
        "Bản tin này liên quan gì đến công ty tôi đang theo dõi?",
        now=datetime.fromisoformat(SNAPSHOT["as_of"]),
        demo=True,
        context=opened,
    )
    prompts = dict(model.calls)
    # R9: user memory stays active even when context is not None.
    assert "Quan tâm giá gói 14 ngày" in prompts["chat_route"]
    assert f"Đang theo dõi thực thể: {entity_name}" in prompts["chat_answer"]
    # Deterministic watchlist cross-reference is injected as verified fact context.
    assert f"khớp thực thể bạn đang theo dõi: {entity_name}" in prompts["chat_answer"]
    assert reply.sources


def test_track_modify_and_entity_info_commands_are_confirmable_and_honest(engine, tmp_path) -> None:
    config = load_config()
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    rows = snapshot_rows()
    interests.create(engine, USER)
    commands.reader_follows(engine, config, USER).toggle("o_cu/gia_goi_dich_vu", True)

    mod = commands.handle(
        engine,
        config,
        USER,
        "Đổi theo dõi từ giá gói ở cữ sang chính sách ở cữ",
        rows,
        ChatContext(),
    )
    assert mod is not None and mod.intent == "track_modify"
    assert [a.operation for a in mod.actions] == ["unfollow", "follow"]
    assert "Chưa thay đổi gì" in mod.text
    # Nothing changed until user clicks.
    assert commands.reader_follows(engine, config, USER).read()[0] == {"o_cu/gia_goi_dich_vu"}
    for act in mod.actions:
        ok, _ = commands.apply(engine, config, USER, act)
        assert ok
    assert commands.reader_follows(engine, config, USER).read()[0] == {"o_cu/chinh_sach_quy_dinh"}

    info = commands.handle(
        engine, config, USER, "Thông tin về thực thể Merck Hàn Quốc", rows, ChatContext()
    )
    assert info is not None and info.intent == "entity_info"
    assert "Merck Hàn Quốc" in info.text and "Hàn Quốc" in info.text
    assert [a.operation for a in info.actions] == ["follow"]


def test_monitoring_novelty_policy_updates_and_duplicate_event_grouping() -> None:
    config = load_config()
    catalog = load_entities(config)
    rows = snapshot_rows()
    old = next(r for r in rows if not r["current"] and r["facts"])
    latest_week = max(r["week"] for r in rows)
    latest_period = max(r["period_at"] for r in rows)

    policy_update = {
        **old,
        "week": latest_week,
        "run_id": "pol-run",
        "period_at": latest_period,
        "current": True,
        "links": [*old["links"], "https://new-policy.example.invalid/1"],
        "facts": [
            *old["facts"],
            {
                "kind": "policy",
                "entity": "Chính sách hỗ trợ",
                "value": "Áp dụng mở rộng cho mọi gia đình",
                "unit": "[Chưa có thông tin]",
                "as_of": "2026-12-20",
            },
        ],
    }
    events, repeats = monitoring.detect_changes([old, policy_update], catalog)
    assert repeats == 0 and len(events) == 1 and events[0].kind == "policy_update"

    conflict_update = {
        **old,
        "week": latest_week,
        "run_id": "conf-run",
        "period_at": latest_period,
        "current": True,
        "links": [*old["links"], "https://new-conflict.example.invalid/1"],
        "contradictions": [
            {
                "field": "Số phòng",
                "values": [
                    {"value": "36 phòng", "source_url": old["links"][0]},
                    {"value": "30 phòng", "source_url": "https://new-conflict.example.invalid/1"},
                ],
            }
        ],
    }
    c_events, _ = monitoring.detect_changes([old, conflict_update], catalog)
    assert len(c_events) == 1 and c_events[0].kind == "new_conflict"

    ev1 = monitoring.ChangeEvent(
        {
            **old,
            "story_id": "dup-a",
            "title": "Lá Cọ Hàn Quốc công bố giá gói 14 ngày mới",
            "current": True,
            "score": 0.9,
        },
        "new_story",
        "Tin mới",
    )
    ev2 = monitoring.ChangeEvent(
        {
            **old,
            "story_id": "dup-b",
            "title": "Lá Cọ Hàn Quốc công bố giá gói 14 ngày cập nhật",
            "current": True,
            "score": 0.7,
        },
        "new_story",
        "Tin mới",
    )
    devs = monitoring.group_developments([ev1, ev2], catalog)
    assert len(devs) == 1 and devs[0].count == 2
    formatted = monitoring.format_development(devs[0], lambda r: "[1]")
    assert "gộp 2 bản tin cùng diễn biến" in formatted


def test_digest_includes_and_prioritizes_watched_entities() -> None:
    config = load_config()
    now = datetime(2026, 11, 19, 3, tzinfo=UTC)
    since = datetime(2026, 11, 5, tzinfo=UTC)
    rows = [
        report_row("s1", OLD, facts=[PRICE])
        | {"snapshot_published_at": "2026-11-02T02:00:00+00:00"},
        report_row("s1", NEW, facts=[PRICE | {"value": "3.800.000"}])
        | {"snapshot_published_at": "2026-11-09T02:00:00+00:00"},
        report_row(
            "s2",
            NEW,
            trail=[step("reporting", None), step("community", None, "c.example")],
        )
        | {"snapshot_published_at": "2026-11-09T02:00:00+00:00"},
    ]
    profile = interests.Profile(
        watched_entities=[interests.WatchedEntity(name=PRICE["entity"], country="Hàn Quốc")]
    )
    result = digest_mod.absence_digest(rows, config, profile, since, now)
    assert result is not None and not result.filtered_out and len(result.items) == 1
    assert result.items[0]["kind"] == "Số liệu thay đổi"


@pytest.mark.parametrize("case", WORKFLOW_CASES, ids=[c["id"] for c in WORKFLOW_CASES])
def test_extended_workflow_golden_cases(case) -> None:
    config = load_config()
    if "expected_guard" in case:
        assert (
            guard.refusal_kind(case["question"], config.pipeline.chatbot) == case["expected_guard"]
        )
        return
    expected = case["expected"]
    intent = detect(case["question"])
    if expected is None:
        assert intent is None
        return
    assert intent == expected["intent"]
    if target := expected.get("target"):
        found = commands.resolve(case["question"], snapshot_rows(), config, ChatContext()).targets
        assert [item.target for item in found] == [target]
