"""Changed facts, notable items, the facts sheet, the email section and chat fact lookup."""

from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_chat import ScriptedModel, chat, published  # noqa: F401 - pytest fixture
from test_insights import PRICE, SCOPE, step, story

from bc02 import config as configuration
from bc02.chat.facts import fact_lookup
from bc02.db.models import EnrichmentRun
from bc02.delivery.excel import FACTS_SHEET, SUMMARY_SHEET, build_workbook
from bc02.delivery.mail import compose
from bc02.pipeline.insights import fact_changes, numeric, report_signals, weekly_signals

NAMES = {SCOPE: "Ở cữ"}
TOPICS = {f"{SCOPE}/gia_goi_dich_vu": "Giá và gói dịch vụ"}
ROLES = {"reporting": "Báo chí", "community": "Cộng đồng"}
OLD = "2026-11-02T00:00:00+00:00"
NEW = "2026-11-09T00:00:00+00:00"
POLICY = {
    "kind": "policy",
    "entity": "Voucher Seoul",
    "value": "1.000.000",
    "unit": "KRW",
    "as_of": "2026",
}


def report_row(story_id: str, period: str, **extra):
    fields = {
        "language": "ko",
        "score": 0.5,
        "independent_sources": 1,
        "product_specs": [],
        "highlights": [],
        "contradictions": [],
        "tier": "B",
    }
    return story(story_id, f"run-{period[:10]}", period, **(fields | extra))


def test_numeric_accepts_only_whole_numbers_with_digit_groups():
    assert numeric("3.500.000") == 3500000
    assert numeric("1,400") == 1400
    assert numeric("350") == 350
    assert numeric("3,5 triệu") is None
    assert numeric("3.5") is None


def test_fact_changes_match_entity_and_unit_and_need_the_latest_week():
    before = report_row("s1", OLD, facts=[PRICE])
    after = report_row("s1", NEW, facts=[PRICE | {"value": "3.800.000", "entity": "gói 14 NGÀY"}])
    other_unit = report_row("s2", NEW, facts=[PRICE | {"unit": "USD", "value": "2.700"}])
    stale = report_row("s3", OLD, facts=[PRICE | {"entity": "Gói 7 ngày"}])
    changes = fact_changes([before, after, other_unit, stale], NAMES)
    assert len(changes) == 1
    change = changes[0]
    assert (change["before"], change["after"], change["direction"]) == (
        "3.500.000",
        "3.800.000",
        "tăng",
    )
    words = report_row("s1", NEW, facts=[PRICE | {"value": "3,8 triệu"}])
    assert fact_changes([before, words], NAMES)[0]["direction"] == ""
    assert fact_changes([before, report_row("s1", NEW, facts=[PRICE])], NAMES) == []


def test_weekly_signals_follow_rule_order_once_per_story_and_limit():
    undated = PRICE | {"entity": "Gói 7 ngày", "as_of": "[Chưa có thông tin]"}
    rows = [
        report_row("s1", OLD, facts=[PRICE]),
        report_row("s1", NEW, facts=[PRICE | {"value": "3.800.000"}]),
        report_row(
            "s2",
            NEW,
            score=0.9,
            trail=[step("reporting", OLD), step("community", NEW, "c.example")],
        ),
        report_row("s3", NEW, facts=[undated]),
        report_row("s4", NEW, flags=["Cần kiểm tra"]),
    ]
    signals = weekly_signals(rows, NAMES, TOPICS, ROLES, 10)
    assert [item["kind"] for item in signals] == [
        "Số liệu thay đổi",
        "Nhiều nguồn cùng đưa",
        "Giá và chi phí mới",
        "Chủ đề có nhiều tin mới",
    ]
    assert signals[1]["roles"] == ["Báo chí", "Cộng đồng"]
    assert signals[2]["gap"] == "Thiếu đơn vị hoặc thời điểm áp dụng"
    assert signals[3]["certainty"] == "Cần kiểm tra"
    assert len(weekly_signals(rows, NAMES, TOPICS, ROLES, 2)) == 2
    assert weekly_signals([report_row("s9", NEW)], NAMES, TOPICS, ROLES, 5) == []


def test_workbook_and_email_carry_facts_changes_and_notable_items(tmp_path):
    config = configuration.load_config()
    history = [
        report_row("s1", OLD, facts=[PRICE]),
        report_row("s1", NEW, facts=[PRICE | {"value": "3.800.000"}]),
    ]
    current = [history[1]]
    signals = report_signals(history, config)
    path = build_workbook(
        current, {}, config, "2026-11-09", tmp_path / "w.xlsx", history=history, signals=signals
    )
    book = load_workbook(path)
    facts = list(book[FACTS_SHEET].iter_rows(values_only=True))
    assert ("Ở cữ", "Hàn Quốc", "Giá và chi phí", "Gói 14 ngày", "3.800.000") in [
        row[:5] for row in facts
    ]
    changed = next(row for row in facts if row[0] == "Ở cữ" and row[6] == "3.500.000")
    assert changed[9] == "3.800.000" and changed[11] == "tăng"
    summary = list(book[SUMMARY_SHEET].iter_rows(values_only=True))
    assert summary[3][0] == "Điều đáng chú ý"
    assert any(row[0] == "Số liệu thay đổi" for row in summary)
    message = compose("file", current, "2026-11-09", config, [], path, signals=signals)
    text = message.get_body(("plain",)).get_content()
    assert "Điều đáng chú ý" in text and "3.500.000 → 3.800.000" in text
    assert "Số liệu thị trường" in text


def test_fact_lookup_matches_kind_or_entity_and_returns_nothing_otherwise():
    config = configuration.load_config()
    rows = [report_row("s1", NEW, facts=[PRICE]), report_row("s2", NEW, facts=[POLICY])]
    lines, stories = fact_lookup(rows, config, "Giá gói ở Hàn bao nhiêu?")
    assert len(lines) == 1 and "Gói 14 ngày: 3.500.000 KRW" in lines[0]
    assert [row["story_id"] for row in stories] == ["s1"]
    lines, _ = fact_lookup(rows, config, "Voucher Seoul thế nào?")
    assert len(lines) == 1 and "Voucher Seoul" in lines[0]
    assert fact_lookup(rows, config, "Tin nổi bật tuần này?") == ([], [])


def test_facts_intent_puts_verified_figures_in_context_and_falls_back(published):  # noqa: F811
    with Session(published) as session:
        for run in session.scalars(select(EnrichmentRun).where(EnrichmentRun.valid.is_(True))):
            payload = dict(run.result)
            output = dict(payload.get("output", payload))
            output.update(verified=True, facts=[PRICE])
            run.result = {**payload, "output": output} if "output" in payload else output
        session.commit()
    model = ScriptedModel(route={"intent": "facts"})
    reply, _ = chat(published, model, question="Giá gói 14 ngày bao nhiêu?")
    answer = next(prompt for stage, prompt in model.calls if stage == "chat_answer")
    assert "Số liệu đã kiểm chứng" in answer and "3.500.000 KRW" in answer
    assert reply.intent == "facts"
    fallback = ScriptedModel(route={"intent": "facts"})
    chat(published, fallback, question="Tin nổi bật tuần này?")
    prompt = next(prompt for stage, prompt in fallback.calls if stage == "chat_answer")
    assert "Số liệu đã kiểm chứng" not in prompt
