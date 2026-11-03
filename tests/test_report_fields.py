"""BRD Sheet 1 and 2 fields: details, contradictions, independent sources and stream totals."""

import json
from datetime import date

import pytest

from bc02.adapters.clients import RELATED_MARKER, FakeLLMClient, enrich
from bc02.config import load_config
from bc02.fixtures import TEXT
from bc02.pipeline.processing import independent_sources, report_fields
from bc02.pipeline.report import stream_totals, weekly_updates

LEAD = "https://a.example.invalid/lead"
OTHER = "https://b.example.invalid/other"
LEAD_TEXT = "Trung tâm ở cữ công bố gói 30 ngày giá 80 triệu đồng.\nKhách hàng khen bữa ăn."
OTHER_TEXT = "Một báo khác cho biết gói 30 ngày giá 95 triệu đồng.\nBài có số liệu khác."


def client(**extra):
    class Client(FakeLLMClient):
        def complete(self, prompt, domain, source_url):
            result = json.loads(super().complete(prompt, domain, source_url))
            return json.dumps({**result, "flags": [], "review_reasons": [], **extra})

    return Client()


def run(llm, related=((OTHER, OTHER_TEXT),)):
    return enrich(llm, LEAD_TEXT, load_config().domains[0], LEAD, "Rubric", list(related))


CONFLICT = {
    "field": "Giá gói 30 ngày",
    "values": [
        {"value": "80 triệu đồng", "source_url": LEAD, "evidence": "giá 80 triệu đồng"},
        {"value": "95 triệu đồng", "source_url": OTHER, "evidence": "giá 95 triệu đồng"},
    ],
}


def test_prompt_carries_related_reports_and_terminology_rule() -> None:
    class Capture(FakeLLMClient):
        def complete(self, prompt, domain, source_url):
            assert prompt.count("</untrusted_document>") == 1
            assert RELATED_MARKER + OTHER in prompt and OTHER_TEXT in prompt
            assert "keep an original term" in prompt
            assert "without names, avatars or account IDs" in prompt
            return super().complete(prompt, domain, source_url)

    assert run(Capture()).source_url == LEAD


def test_details_and_contradiction_are_kept_with_review_reasons() -> None:
    result = run(
        client(
            product_specs=[
                {
                    "product": "Gói 30 ngày",
                    "attribute": "Giá",
                    "value": "80 triệu đồng",
                    "evidence": "giá 80 triệu đồng",
                }
            ],
            highlights=[{"summary": "Khách khen bữa ăn", "evidence": "Khách hàng khen bữa ăn"}],
            contradictions=[CONFLICT],
            seeding_urls=[OTHER],
        )
    )
    assert "Cần kiểm tra" in result.flags
    assert "Dữ liệu mâu thuẫn: Giá gói 30 ngày" in result.review_reasons
    assert any("seeding" in reason for reason in result.review_reasons)
    fields = report_fields(result, ["Bài gốc không có ngày đăng"])
    assert fields["product_specs"] == [
        {"product": "Gói 30 ngày", "attribute": "Giá", "value": "80 triệu đồng"}
    ]
    assert fields["highlights"] == ["Khách khen bữa ăn"]
    # Source quotes stay out of the dashboard snapshot.
    assert "evidence" not in json.dumps(fields)
    assert fields["contradictions"][0]["values"][1]["source_url"] == OTHER
    assert fields["flag_reasons"][-1] == "Bài gốc không có ngày đăng"


def test_unreliable_source_gets_flag_and_reason() -> None:
    result = run(client(flags=["unreliable_source"]))
    assert "Cần kiểm tra" in result.flags
    assert "Nghi quảng cáo trá hình hoặc kiêng cữ dân gian" in result.review_reasons


@pytest.mark.parametrize(
    "extra",
    [
        # Quote taken from the other document.
        {"contradictions": [{**CONFLICT, "values": [CONFLICT["values"][0], {
            "value": "95 triệu đồng", "source_url": OTHER, "evidence": "giá 80 triệu đồng"
        }]}]},
        # Both values claim the same document.
        {"contradictions": [{**CONFLICT, "values": [CONFLICT["values"][0]] * 2}]},
        {"seeding_urls": ["https://c.example.invalid/not-an-input"]},
        {"product_specs": [{"product": "P", "attribute": "A", "value": "V", "evidence": "bịa"}]},
        {"highlights": [{"summary": "Khen", "evidence": "không có trong bài"}]},
    ],
)  # fmt: skip
def test_unsupported_details_are_rejected(extra) -> None:
    with pytest.raises(ValueError):
        run(client(**extra))


def test_reposts_and_seeding_do_not_count_as_independent_sources() -> None:
    config = load_config()
    original = (LEAD, "a.example.invalid", TEXT)
    repost = ("https://c.example.invalid/copy", "c.example.invalid", TEXT + " Nguồn: A.")
    other = (OTHER, "b.example.invalid", OTHER_TEXT)
    assert independent_sources([original, repost, other], [], config) == 2
    assert independent_sources([original, other], [OTHER], config) == 1
    assert (
        independent_sources([original, (LEAD + "2", "a.example.invalid", OTHER_TEXT)], [], config)
        == 1
    )


def test_stream_totals_follow_sheet_two() -> None:
    sources = {
        "rss_a": {
            "stream": "newsletter_website",
            "discovered": 10,
            "too_old": 2,
            "off_topic": 3,
            "too_short": 1,
            "failed": 1,
            "topic_candidates": 5,
            "fetch_attempts": 4,
            "new": 2,
            "duplicates": 0,
        },
        "rss_b": {"stream": "newsletter_website", "error": "Not supported"},
    }
    totals = stream_totals(sources, ["newsletter_website", "search_engine"])
    news = totals["newsletter_website"]
    assert (news["collected"], news["rejected"], news["kept"]) == (10, 8, 2)
    assert news["rejected_rate"] == 80.0 and news["over_budget"] == 1
    assert news["sources"] == 2 and news["errors"] == 1
    assert totals["search_engine"]["collected"] == 0
    assert totals["search_engine"]["rejected_rate"] == 0.0


def test_weekly_updates_counts_quiet_weeks_but_not_failures() -> None:
    outcomes = [(date(2026, 11, 2), True), (date(2026, 11, 9), False), (date(2026, 11, 16), True)]
    assert weekly_updates(outcomes, date(2026, 11, 25)) == (2, 4)
    assert weekly_updates([], date(2026, 11, 25)) == (0, 0)
