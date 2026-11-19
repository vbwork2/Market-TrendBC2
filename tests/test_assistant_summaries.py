"""Summary lifecycle, spending safeguards and publish boundaries with fake clients."""

from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from bc02.assistant.market_summary import market_for_rows, market_lines, summarize_market
from bc02.assistant.summaries import cited_topic_lines, latest, summarize_topics
from bc02.config import load_config
from bc02.dashboard.repository import published_rows
from bc02.db.models import CrawlRun, StoryDomain, TopicSummary
from bc02.fixtures import FixtureSummaryModel
from bc02.pipeline.runner import run_fixture


class RecordingSummary(FixtureSummaryModel):
    def __init__(self, *, invalid=False, bad_citation=False, cost=0.0, advice=False):
        self.stages = []
        self.invalid = invalid
        self.bad_citation = bad_citation
        self.request_cost = cost
        self.advice = advice

    def request(self, prompt, schema, stage, max_output_tokens=None):
        self.stages.append(stage)
        self.cost += self.request_cost
        result = super().request(prompt, schema, stage, max_output_tokens)
        if stage == "chat_topic_summary":
            if self.invalid:
                return {"sentences": "Invalid"}
            if self.bad_citation:
                result["sentences"].append(
                    {"text": "Tin sai nguồn", "story_ids": ["missing"], "flags": []}
                )
        if stage == "chat_market_summary" and self.advice:
            result["insights"].append(
                {
                    "claim": "Nên đầu tư vào lĩnh vực này",
                    "reason": "Thị trường đang lên.",
                    "story_ids": ["S1"],
                    "confidence": "Cao",
                    "watch": "",
                    "flags": [],
                }
            )
        return result


def move_publication(engine, run_id):
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        run.started_at -= timedelta(days=7)
        session.commit()


def test_topic_summary_omits_unknown_source_and_is_idempotent(engine):
    config = load_config()
    config.pipeline.assistant.summary.enabled = True
    config.pipeline.assistant.summary.max_topics_per_run = 1
    run = run_fixture(engine, config)
    model = RecordingSummary(bad_citation=True)
    counts = summarize_topics(engine, config, model, run, followed={"o_cu/gia_goi_dich_vu"})
    assert counts["verified"] == 1
    with Session(engine) as session:
        summary = session.scalar(select(TopicSummary))
        lines = cited_topic_lines(summary, published_rows(engine, True, include_history=True))
        assert lines and all(line["text"] != "Tin sai nguồn" and line["links"] for line in lines)
        assert lines[0]["dropped"] == 1
    previous = list(model.stages)
    assert (
        summarize_topics(engine, config, model, run, followed={"o_cu/gia_goi_dich_vu"})["verified"]
        == 0
    )
    assert model.stages == previous


def test_failed_schema_keeps_prior_week_and_disabled_summary_writes_nothing(engine):
    config = load_config()
    first = run_fixture(engine, config)
    move_publication(engine, first)
    disabled = RecordingSummary()
    assert not any(summarize_topics(engine, config, disabled, first).values())
    assert disabled.stages == []
    config.pipeline.assistant.summary.enabled = True
    summarize_topics(engine, config, RecordingSummary(), first)
    second = run_fixture(engine, config)
    with Session(engine) as session:
        for row in session.scalars(select(StoryDomain).where(StoryDomain.run_id == second)):
            row.summary += " Có nội dung mới."
        session.commit()
    invalid = RecordingSummary(invalid=True)
    result = summarize_topics(engine, config, invalid, second)
    with Session(engine) as session:
        failed = session.scalar(select(TopicSummary).where(TopicSummary.run_id == second))
        assert result["failed"] and failed.status == "failed"
        prior = latest(engine, failed.topic_id, failed.domain_id)
        assert prior.run_id == first and prior.week < failed.week


def test_topic_budget_skips_later_topics_and_unchanged_input_reuses_prior(engine, caplog):
    config = load_config()
    config.pipeline.assistant.summary.enabled = True
    first = run_fixture(engine, config)
    move_publication(engine, first)
    cap = config.pipeline.assistant.summary.max_cost_usd_per_run
    model = RecordingSummary(cost=cap / 2)
    result = summarize_topics(engine, config, model, first)
    assert result["verified"] == 1 and result["skipped"] > 0
    assert "skipped" in caplog.text
    second = run_fixture(engine, config)
    replay = RecordingSummary()
    counts = summarize_topics(engine, config, replay, second)
    assert counts["reused"] == 1
    with Session(engine) as session:
        assert any(
            row.cost == 0.0 and row.model == model.chat_model
            for row in session.scalars(select(TopicSummary).where(TopicSummary.run_id == second))
        )


@pytest.mark.parametrize("over_budget", [False, True])
def test_weekly_summary_verifies_drops_advice_and_reuses_signature(engine, over_budget):
    config = load_config()
    config.pipeline.delivery.market_summary.enabled = True
    run_id = run_fixture(engine, config)
    model = RecordingSummary(cost=0.31 if over_budget else 0.0, advice=True)
    summary = summarize_market(engine, config, model, run_id)
    assert summary is not None
    rows = published_rows(engine, True)
    if over_budget:
        assert "hạn mức" in summary.payload["error"]
        assert market_for_rows(engine, rows, config) is None
        assert model.stages == ["chat_market_summary"]
    else:
        payload = summary.payload
        assert payload["thesis"] and payload["insights"] and payload["summary"]
        assert {item["confidence"] for item in payload["insights"]} == {"Vừa"}
        assert payload["dropped"] == 1 and "đầu tư" not in str(payload)
        sections = market_lines(summary, rows)
        assert [heading for heading, _ in sections] == [
            "Luận điểm",
            "Nhận định",
            "Xu hướng",
            "Tóm tắt kỳ",
        ]
        assert all(line["links"] for line in sections[1][1])
        assert "Mức chắc chắn: Vừa." in sections[1][1][0]["text"]
        assert market_for_rows(engine, rows, config).id == summary.id
    again = RecordingSummary()
    assert summarize_market(engine, config, again, run_id).id == summary.id
    assert not again.stages


def test_reading_lines_hide_inline_story_ids():
    from bc02.assistant.market_summary import reading_lines

    version = ["o_cu", "abc", "run-1"]
    line = {"versions": [version]}
    payload = {
        "thesis": {"text": "Giá ở cữ tư nhân tăng (S1).", **line},
        "insights": [
            {
                "claim": "Chính phủ rà soát phụ phí [S1]",
                "reason": "Bộ công bố kế hoạch điều tra (S1, S2) .",
                "confidence": "Vừa",
                "watch": "",
                **line,
            }
        ],
        "summary": [{"text": "Phụ phí cao bị phản ánh (S1) . Chính phủ xem xét (S2,S3).", **line}],
        "trends": [],
    }
    sections = dict(reading_lines(payload, {tuple(version): ["https://example.invalid/a"]}))
    text = " ".join(entry["text"] for lines in sections.values() for entry in lines)

    assert "S1" not in text and "S2" not in text and " ." not in text
    assert sections["Luận điểm"][0]["text"] == "Giá ở cữ tư nhân tăng."
    assert sections["Tóm tắt kỳ"][0]["text"] == "Phụ phí cao bị phản ánh. Chính phủ xem xét."
