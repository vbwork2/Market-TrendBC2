"""Changed facts, notable items, the facts sheet, the email section and chat fact lookup."""

from datetime import datetime
from io import BytesIO

import pytest
from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_chat import ScriptedModel, chat, published  # noqa: F401 - pytest fixture
from test_insights import PRICE, SCOPE, step, story

from bc02 import config as configuration
from bc02.assistant.market_summary import MARKET_HEADING, open_questions, summarize_market
from bc02.assistant.summaries import summarize_topics
from bc02.chat.facts import fact_lookup
from bc02.dashboard.reports import published_report
from bc02.db.models import EnrichmentRun, StoryDomain
from bc02.delivery.excel import ENTITIES_SHEET, FACTS_SHEET, NOTICE, SUMMARY_SHEET, build_workbook
from bc02.delivery.mail import compose
from bc02.fixtures import FixtureSummaryModel
from bc02.pipeline.insights import (
    fact_changes,
    new_fact_count,
    numeric,
    report_signals,
    weekly_signals,
)
from bc02.pipeline.runner import run_fixture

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
    assert report_signals(history, config, since=datetime.fromisoformat(NEW)) == []
    assert [item["headline"] for item in signals] == [
        "Gói 14 ngày · Hàn Quốc: 3.500.000 → 3.800.000 KRW (tăng), "
        "so với tuần 02/11/2026 – 08/11/2026"
    ]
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
    assert any(row[0] == "Số liệu thay đổi" and row[3] == signals[0]["headline"] for row in summary)
    assert facts[2][-2:] == ("Thực thể chuẩn", "Mức bằng chứng")
    message = compose("file", current, "2026-11-09", config, [], path, signals=signals)
    text = message.get_body(("plain",)).get_content()
    assert "Điều đáng chú ý" in text and "3.500.000 → 3.800.000" in text
    assert "Mức bằng chứng" in text


def test_new_fact_count_includes_new_keys_in_previously_published_stories():
    before = report_row("s1", OLD, facts=[PRICE], current=False)
    after = report_row("s1", NEW, facts=[PRICE | {"value": "3.800.000"}, POLICY])
    duplicate = report_row("s2", NEW, facts=[POLICY])
    assert new_fact_count([before, after, duplicate], [after, duplicate]) == 1


def test_entities_sheet_has_canonical_names_and_preserves_literal_web_text(tmp_path):
    config = configuration.load_config()
    entity = "Chương trình trung tâm ở cữ an tâm kiểu Seoul"
    value = '=HYPERLINK("https://bad.invalid","unsafe")'
    before = report_row("old", OLD, facts=[PRICE | {"entity": entity}])
    after = report_row("new", NEW, facts=[PRICE | {"entity": entity, "value": value}])
    country = report_row("jp", NEW, country="Nhật Bản", facts=[])
    path = build_workbook(
        [after, country],
        {},
        config,
        after["week"],
        tmp_path / "entities.xlsx",
        history=[before, after, country],
    )
    book = load_workbook(path)
    entities = book[ENTITIES_SHEET]
    assert entities["A4"].value == "Trung tâm ở cữ an tâm kiểu Seoul"
    assert entities["E4"].value == value and entities["E4"].data_type == "s"
    assert any(row[0] == "Số liệu thay đổi theo thực thể" for row in entities.values)
    assert any(
        "giá và chi phí tại Nhật Bản" in question["text"]
        for question in open_questions([after, country], config)
    )
    empty = build_workbook([country], {}, config, after["week"], tmp_path / "empty.xlsx")
    assert load_workbook(empty)[ENTITIES_SHEET]["A2"].value == (
        "Chưa có số liệu khớp thực thể đã theo dõi"
    )


@pytest.mark.parametrize("market_state", ["verified", "disabled", "failed"])
def test_report_sections_share_snapshots_and_preserve_order(engine, market_state):
    class Unavailable(FixtureSummaryModel):
        def request(self, prompt, schema, stage, max_output_tokens=None):
            raise ValueError("Fixture provider unavailable")

    config = configuration.load_config()
    config.pipeline.assistant.summary.enabled = True
    config.pipeline.delivery.market_summary.enabled = market_state != "disabled"
    run = run_fixture(engine, config)
    with Session(engine) as session:
        multiple_sources = next(
            row
            for row in session.scalars(select(StoryDomain).where(StoryDomain.run_id == run))
            if len(row.links) >= 2
        )
        multiple_sources.contradictions = [
            {
                "field": "Giá gói",
                "values": [
                    {"value": str(index), "source_url": url}
                    for index, url in enumerate(multiple_sources.links[:2], 1)
                ],
            }
        ]
        session.commit()
    summarize_topics(engine, config, FixtureSummaryModel(), run, followed=set())
    summarize_market(
        engine, config, Unavailable() if market_state == "failed" else FixtureSummaryModel(), run
    )
    bundle = published_report(engine, config, demo=True)
    body = bundle.email_body
    titles = [
        NOTICE,
        "Điều đáng chú ý",
        "5 tin có điểm cao nhất",
        "Tình hình chủ đề",
        "Nên tìm hiểu thêm",
        "Số tin trong file",
    ]
    if market_state == "verified":
        titles.insert(1, MARKET_HEADING)
    else:
        assert MARKET_HEADING not in body
    assert all(title in body for title in titles), [title for title in titles if title not in body]
    indexes = [body.index(title) for title in titles]
    assert indexes == sorted(indexes)
    summary_values = list(load_workbook(BytesIO(bundle.workbook))[SUMMARY_SHEET].values)
    assert any(values[0] == "Tình hình chủ đề" for values in summary_values)
    assert any(values[0] == MARKET_HEADING for values in summary_values) == (
        market_state == "verified"
    )

    config.pipeline.delivery.extra_sections = False
    base = published_report(engine, config, demo=True)
    assert len(load_workbook(BytesIO(base.workbook)).sheetnames) == 3
    assert MARKET_HEADING not in base.email_body and "Tình hình chủ đề" not in base.email_body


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
