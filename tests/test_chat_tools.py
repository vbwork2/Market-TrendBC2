"""Tool results report what they cut and why they are empty (TODO 7.1 C)."""

import json
import re

import pytest
from test_chat_golden import CASES, corpus  # noqa: F401

from bc02.chat import tools
from bc02.chat.agent import encode_records
from bc02.chat.context import ChatContext


def run(corpus, name, **args):  # noqa: F811
    return tools.execute(corpus, name, json.dumps(args, ensure_ascii=False))


def envelope(text: str) -> dict:
    body = text.removeprefix("<tool_data>").removesuffix("</tool_data>")
    return json.loads(body.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))


def test_cut_result_reports_total_and_a_citable_note(corpus):  # noqa: F811
    config = corpus.config.model_copy(deep=True)
    config.pipeline.chatbot.max_fact_items = 1
    found = run(tools.PublishedCorpus(corpus.rows, config), "lookup_facts", kind="price")
    assert len(found) == 1 and found.total > 1 and found.empty_reason is None
    items: dict = {}
    data = envelope(encode_records(found, items, 6000, 100000))
    assert (data["total"], data["returned"], data["omitted"]) == (found.total, 1, found.total - 1)
    note = data["records"][-1]
    assert note["note"] and f"đang hiện 1 trên {found.total}" in note["data"]
    assert f"đang hiện 1 trên {found.total}" in items[note["id"]].text
    # Plain record lists (initial evidence, readouts) get the counts but no note.
    data = envelope(encode_records(list(found), {}, 6000, 100000))
    assert data["omitted"] == 0 and not any(record.get("note") for record in data["records"])


def test_size_bound_keeps_room_for_the_note(corpus):  # noqa: F811
    found = run(corpus, "period_report", scope="o_cu", week="2026-11-09")
    output = encode_records(found, {}, 1500, 100000)
    data = envelope(output)
    assert len(output) <= 1500 and data["omitted"] > 0
    assert f"đang hiện {data['returned']} trên {data['total']}" in data["records"][-1]["data"]


@pytest.mark.parametrize(
    ("name", "args", "code"),
    [
        # C06: the requested period has no published snapshot, which is not "0 stories".
        (
            "lookup_facts",
            {"scope": "thai_san", "country": "Đài Loan", "week": "2026-10-26", "kind": "policy"},
            "no_snapshot_for_week",
        ),
        ("lookup_facts", {"scope": "o_cu", "week": "2026-11-09", "country": "Đài Loan"}, "country"),
        ("lookup_facts", {"scope": "o_cu", "week": "2026-11-09", "kind": "capacity"}, "kind"),
        ("lookup_facts", {"entity": "Không Tồn Tại"}, "unknown_entity"),
        # A short name shared by several countries is known, only ambiguous.
        ("lookup_facts", {"entity": "Lá Cọ", "kind": "price"}, "entity"),
        ("search_stories", {"query": "zzzqqq"}, "no_match"),
    ],
)
def test_empty_results_carry_a_fixed_reason(corpus, name, args, code):  # noqa: F811
    found = run(corpus, name, **args)
    assert not found
    reason = found.empty_reason
    assert code in {reason["code"], reason.get("field")}
    data = envelope(encode_records(found, {}, 6000, 100000))
    assert data["empty_reason"] == reason["code"] and data["records"][0]["data"] == reason["text"]


def test_empty_reason_for_a_held_period_reveals_nothing(corpus):  # noqa: F811
    case = next(case for case in CASES if case["id"] == "C03")
    found = run(corpus, "get_story", story_id="ivf-tw-voucher", week="2026-11-16")
    output = encode_records(found, {}, 6000, 100000)
    assert not found and found.empty_reason["code"] == "no_match"
    assert "publish gate" not in output.casefold()
    assert all(text not in output for text in case["expectedOutput"]["forbidden_text"])


def test_period_report_has_numeric_counts_that_add_up(corpus):  # noqa: F811
    found = run(corpus, "period_report", scope="o_cu", week="2026-11-09")
    counts = next(record.data for record in found if isinstance(record.data, dict))
    assert counts["by_country"] == {"Hàn Quốc": 1, "Việt Nam": 1}
    assert sum(counts["by_country"].values()) == counts["total"] == 2
    assert counts["by_topic"] and counts["weeks"] == ["2026-11-09"]
    line = next(record.data for record in found if isinstance(record.data, str))
    assert "2 tin đã xuất bản" in line
    for scope in corpus.names:
        for record in run(corpus, "period_report", scope=scope):
            if isinstance(record.data, dict) and "by_country" in record.data:
                assert sum(record.data["by_country"].values()) == record.data["total"]


def test_full_listing_uses_every_matching_row(corpus):  # noqa: F811
    context = ChatContext(domains=("o_cu",), weeks=("2026-11-09",))
    listing = tools.full_listing(corpus, "Liệt kê tất cả tin Ở cữ tuần 09/11/2026", context)
    expected = {
        row["story_id"]
        for row in corpus.rows
        if row["domain_id"] == "o_cu" and row["week"] == "2026-11-09"
    }
    assert listing[0].data == (
        f"Danh sách đầy đủ gồm {len(expected)} tin đã xuất bản khớp phạm vi đã hỏi."
    )
    assert {record.sources[0]["story_id"] for record in listing[1:]} == expected
    assert all(record.links for record in listing[1:])
    assert tools.full_listing(corpus, "Giá gói Lá Cọ là bao nhiêu?", context) == []


def test_descriptions_say_when_to_use_and_carry_a_valid_example():
    for name, description in tools.DESCRIPTIONS.items():
        assert description.startswith("Use when") and "Not for" in description, name
        example = re.search(r"Example: (\{.*\})\.$", description)
        assert example, name
        tools.parse(name, example[1])


def test_call_key_ignores_case_accents_and_list_order():
    first = tools.Compare(entities=["Lá Cọ", "Aoba"], country="Hàn Quốc")
    second = tools.Compare(entities=["aoba", "la co"], country="han quoc")
    assert tools.call_key("compare_entities", first) == tools.call_key("compare_entities", second)
    assert tools.call_key("lookup_facts", first) != tools.call_key("compare_entities", first)


def test_published_week_outside_the_resolved_rows_is_not_missing(corpus):  # noqa: F811
    sliced = tools.PublishedCorpus(
        [row for row in corpus.rows if row["week"] == "2026-11-09"],
        corpus.config,
        periods=corpus.published(),
    )
    found = run(sliced, "lookup_facts", scope="o_cu", week="2026-11-16")
    assert (found.empty_reason["code"], found.empty_reason["field"]) == (
        "no_rows_after_filter",
        "week",
    )
    # Without the published periods the slice can only report its own weeks.
    alone = tools.PublishedCorpus(sliced.rows, corpus.config)
    assert run(alone, "lookup_facts", scope="o_cu", week="2026-11-16").empty_reason["code"] == (
        "no_snapshot_for_week"
    )
    assert run(sliced, "lookup_facts", scope="o_cu", week="2026-10-26").empty_reason["code"] == (
        "no_snapshot_for_week"
    )
