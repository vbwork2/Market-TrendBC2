"""Answer layout, readable source records and article context, all with fake clients."""

import json

import pytest
from chat_golden_fixture import SNAPSHOT, snapshot_row

from bc02.chat import article, render
from bc02.chat.assistant import Item, answer_prompt, answer_version, compose
from bc02.chat.context import ChatContext
from bc02.config import load_config
from bc02.pipeline.topic_profiles import story_version


def rows():
    return [snapshot_row(story) for story in SNAPSHOT["stories"] if story.get("state") != "held"]


def draft(*sentences):
    return {
        "sentences": [{"text": text, "citations": list(cites)} for text, *cites in sentences],
        "contradictions": [],
    }


def items_for(*picked):
    return {
        f"s{number}": Item(f"s{number}", "story", f"[s{number}] {row['title']}", row=row)
        for number, row in enumerate(picked, 1)
    }


@pytest.fixture
def config():
    config = load_config()
    config.pipeline.chatbot.story_context_sentences = 0
    config.pipeline.chatbot.story_context_facts = 0
    return config


def test_sentences_about_one_story_form_a_paragraph_with_their_own_marks(config) -> None:
    first, second = rows()[0], rows()[-1]
    items = items_for(first, second)
    answer = draft(("Câu một.", "s1"), ("Câu hai.", "s1"), ("Tin khác.", "s2"))
    text, sources = compose(answer, items, [first, second], config, model_sentences=3)
    assert text == "Câu một. [1] Câu hai. [1]\n\nTin khác. [2]"
    assert [source["n"] for source in sources] == [1, 2]


def test_layout_is_unchanged_when_the_flag_is_off_or_lines_come_from_code(config) -> None:
    # Layout only; the closing metadata sentence has its own test.
    config.pipeline.chatbot.companion.provenance = False
    row = rows()[0]
    answer = draft(("Câu một.", "s1"), ("Câu hai.", "s1"))
    separate = "Câu một. [1]\n\nCâu hai. [1]"
    assert compose(answer, items_for(row), [row], config)[0] == separate
    config.pipeline.chatbot.companion.group_paragraphs = False
    assert compose(answer, items_for(row), [row], config, model_sentences=2)[0] == separate


def test_long_groups_keep_the_direct_answer_apart() -> None:
    key = frozenset({"a"})
    lines = ["Trả lời.", "Một.", "Hai.", "Ba."]
    assert render.paragraphs(lines, [key] * 4) == "Trả lời.\n\nMột. Hai. Ba."


def test_a_comparison_lead_does_not_absorb_the_lines_about_each_story() -> None:
    subjects = [frozenset({"a", "b"}), frozenset({"a"}), frozenset({"b"}), frozenset({"b"})]
    assert render.paragraphs(["0.", "1.", "2.", "3."], subjects) == "0.\n\n1.\n\n2. 3."


def test_markdown_blocks_never_join_a_paragraph() -> None:
    key = frozenset({"a"})
    lines = ["Câu.", "| a |\n| --- |", "- mục", "Câu sau."]
    assert render.paragraphs(lines, [key] * 4).split("\n\n") == lines


def test_dates_are_local_but_links_are_untouched() -> None:
    text = "Từ 2026-11-12, xem https://x.invalid/2026-11-12/a và mã 12026-11-123."
    assert render.local_dates(text) == (
        "Từ 12/11/2026, xem https://x.invalid/2026-11-12/a và mã 12026-11-123."
    )


def test_stored_records_are_shown_with_labels_and_no_internal_ids() -> None:
    record = {
        "filters": {"domains": ["thai_san"], "weeks": ["2026-10-26"], "countries": ["Đài Loan"]},
        "matched_rows": 0,
        "story_id": "abc",
        "run_id": "run-1",
    }
    shown = render.readable_record(json.dumps(record), {"thai_san": "Dịch vụ thai sản"})
    assert "Số tin khớp: 0" in shown and "26/10/2026" in shown and "Dịch vụ thai sản" in shown
    for raw in ("matched_rows", "story_id", "run-1", "{", '"'):
        assert raw not in shown
    assert render.readable_record("Câu thường [1]") == "Câu thường [1]"


def test_stored_contradictions_stay_visible() -> None:
    record = {
        "contradictions": [
            {"field": "Số phòng", "values": [{"value": "36", "source_url": "https://a.invalid"}]}
        ]
    }
    shown = render.readable_record(json.dumps(record, ensure_ascii=False))
    assert "Số phòng" in shown and "36" in shown


def test_behaviour_rules_are_opt_in_and_versioned(config) -> None:
    row = rows()[0]
    items = list(items_for(row).values())
    plain_prompt = answer_prompt("Giá?", items, config, [], "", "", [])
    version = answer_version(config.pipeline.chatbot)
    assert "Behaviour:" not in plain_prompt and "assistant-v3" not in version
    config.pipeline.chatbot.companion.behavior_enabled = True
    prompt = answer_prompt("Giá?", items, config, [], "", "", [])
    assert "Behaviour:" in prompt and "assistant-v3" in answer_version(config.pipeline.chatbot)
    # The contract is added to the evidence and safety rules, not in place of them.
    assert "never give medical advice or business recommendations" in prompt


def test_contract_replaces_the_atomic_writer_rules(config) -> None:
    # Phase 1 (audit 26/11/2026): "one item per claim" and "up to six short sentences"
    # contradicted the contract and made answers read as a list of extracted facts.
    from bc02.chat import behavior

    row = rows()[0]
    items = list(items_for(row).values())
    atomic = "Use one item in the sentences array per distinct claim or qualification."
    short = "up to six short cited sentences"
    base = answer_prompt("Giá?", items, config, [], "", "", [], tool_data=True)
    assert atomic in base and short in base and "Include the evidence code" in base
    assert behavior.SYNTHESIS_RULE not in base and behavior.STORY_RULES not in base

    config.pipeline.chatbot.companion.behavior_enabled = True
    prompt = answer_prompt("Giá?", items, config, [], "", "", [], tool_data=True)
    assert (
        atomic not in prompt and short not in prompt and "Include the evidence code" not in prompt
    )
    assert behavior.SYNTHESIS_RULE in prompt and behavior.STORY_RULES in prompt
    assert behavior.EVIDENCE_RULE in prompt
    # Router mode (no tool data) is the production path and gets the same evidence rule.
    router = answer_prompt("Mức bằng chứng?", items, config, [], "", "", [])
    assert behavior.EVIDENCE_RULE in router and atomic not in router
    assert behavior.EVIDENCE_RULE not in base
    # Citation, number and safety rules stay.
    assert "Every sentence cites at least one item ID" in prompt
    assert "Numbers, dates and names must appear in the cited items" in prompt
    # A repair keeps the supported parts of a flagged sentence.
    repair = answer_prompt("Giá?", items, config, [], "", "", ["sentence 0: number"])
    assert behavior.REPAIR_RULE in repair
    # A planned or listing answer gets no single-story rules.
    listing = answer_prompt("Giá?", items, config, [], "", "", [], listing=True)
    assert behavior.STORY_RULES not in listing and short not in listing


def test_contract_keeps_the_code_appended_story_context(config) -> None:
    # assistant-v2 turned this off; the paired live run lost details (L11, L20), so v3 keeps it.
    row = dict(rows()[0])
    row["claims"] = [{"field": "summary", "text": "Tin cũng nêu mức 999 won từ 01/01/2027."}]
    answer = draft(("Câu một.", "s1"))
    config.pipeline.chatbot.companion.provenance = False
    config.pipeline.chatbot.story_context_sentences = 2
    added = compose(answer, items_for(row), [row], config, model_sentences=1)[0]
    config.pipeline.chatbot.companion.behavior_enabled = True
    kept = compose(answer, items_for(row), [row], config, model_sentences=1)[0]
    assert "999" in added and kept == added


def test_v3_writer_rules_name_the_regressions_of_the_v2_run(config) -> None:
    from bc02.chat import behavior

    assert "Never write item IDs" in behavior.SYNTHESIS_RULE
    assert "does not include" in behavior.SYNTHESIS_RULE
    assert "a count, size or study figure has no effective date" in behavior.STORY_RULES


def test_related_stories_exclude_the_article_and_follow_the_requested_place() -> None:
    data = rows()
    focus = next(row for row in data if row["country"] == "Hàn Quốc")
    elsewhere = article.related_rows(data, focus, "Nước khác có tin tương tự không?", [], 3)
    assert elsewhere and all(
        row["country"] != focus["country"]
        and row["story_id"] != focus["story_id"]
        and row["domain_id"] == focus["domain_id"]
        for row in elsewhere
    )
    assert article.related_rows(data, focus, "Điều gì đáng chú ý?", [], 3) == []
    named = article.related_rows(data, focus, "Còn Việt Nam thì sao?", ["Việt Nam"], 3)
    assert all(row["country"] == "Việt Nam" for row in named)


def test_related_items_are_labelled_outside_the_article(config) -> None:
    focus, other = rows()[0], rows()[-1]
    items = list(items_for(focus, other).values())
    primary, related = article.mark(items, focus)
    assert (primary, related) == ("s1", ("s2",))
    assert items[1].outside_article and article.OUTSIDE_LABEL in items[1].text
    assert not items[0].outside_article
    prompt = answer_prompt("?", items, config, [], "", "", [], selected=(primary, related))
    assert "Its item is s1" in prompt and "Items s2 are other published stories" in prompt


def test_selected_article_comes_from_the_open_context() -> None:
    data = rows()
    focus = data[0]
    opened = ChatContext(entity=story_version(focus))
    assert article.selected_row(data, opened, ChatContext()) is focus
    assert article.selected_row(data, ChatContext(), ChatContext()) is None


JINJU_FIELDS = {
    "domain_id": "ho_tro_sinh_san",
    "story_id": "kr-jinju",
    "run_id": "r1",
    "title": "Thành phố Jinju hướng dẫn gộp 5 chương trình hỗ trợ hiếm muộn",
    "links": ["https://kr.example.invalid/jinju"],
    "week": "2026-11-16",
    "published_date": "2026-11-18",
    "independent_sources": 1,
    "flags": [],
    "flag_reasons": [],
    "country": "Hàn Quốc",
    "summary": "Jinju gộp 5 chương trình hỗ trợ hiếm muộn vào một cửa.",
    "claims": [],
    "contradictions": [],
    "facts": [
        # A real L06 fact: a value without a figure that says nothing on its own is skipped.
        {
            "kind": "service",
            "entity": "Dịch vụ một cửa hỗ trợ hiếm muộn của Jinju",
            "value": "vận hành",
            "unit": "[Chưa có thông tin]",
            "as_of": "[Chưa có thông tin]",
        },
        {
            "kind": "service",
            "entity": "Dịch vụ một cửa hỗ trợ hiếm muộn của Jinju",
            "value": "5 chương trình hỗ trợ",
            "unit": "chương trình",
            "as_of": "[Chưa có thông tin]",
        },
        {
            "kind": "capacity",
            "entity": "Thử nghiệm Jinju",
            "value": "24",
            "unit": "hộ",
            "as_of": "2026-11-10",
        },
        {
            "kind": "price",
            "entity": "Hỗ trợ chi phí chẩn đoán hiếm muộn",
            "value": "tối đa 20",
            "unit": "triệu won cho mỗi cặp vợ chồng",
            "as_of": "2026-12-01",
        },
        {
            "kind": "price",
            "entity": "Hỗ trợ điều trị Đông y hiếm muộn",
            "value": "tối đa 160",
            "unit": "triệu won cho mỗi cặp vợ chồng",
            "as_of": "[Chưa có thông tin]",
        },
    ],
}


def jinju() -> dict:
    """A published row shaped like the real L06 story, built on a golden snapshot row."""
    return dict(rows()[0]) | JINJU_FIELDS


def test_card_names_an_effective_date_only_for_terms_that_take_effect(config) -> None:
    row = jinju()
    # Audit 26/11/2026: as_of is the date the source gives; "áp dụng" fits prices, policies and
    # services, not a household count of a trial.
    from bc02.chat.assistant import story_card
    from bc02.chat.render import format_fact_phrase
    from bc02.pipeline.insights import fact_date_label

    card = story_card("s1", row, config)
    assert "hộ · Mốc theo nguồn 2026-11-10" in card
    assert "triệu won cho mỗi cặp vợ chồng · Áp dụng 2026-12-01" in card
    assert (
        fact_date_label("capacity") == "mốc theo nguồn" and fact_date_label("policy") == "áp dụng"
    )
    trial = format_fact_phrase(row["facts"][2])
    assert trial == "Thử nghiệm Jinju: 24 hộ (mốc theo nguồn 10/11/2026)"


def test_one_story_answer_gets_the_verified_facts_it_left_out(config) -> None:
    row = jinju()
    from bc02.chat.assistant import story_facts

    config.pipeline.chatbot.companion.provenance = False
    config.pipeline.chatbot.story_context_facts = 2
    answer = draft(("Cơ chế một cửa của Jinju gom 5 chương trình hỗ trợ hiếm muộn.", "s1"))
    text = compose(answer, items_for(row), [row], config, model_sentences=1)[0]
    # Prices come first; the date is kept only where the source gives one.
    assert text == (
        "Cơ chế một cửa của Jinju gom 5 chương trình hỗ trợ hiếm muộn. [1] Tin này còn nêu: "
        "Hỗ trợ chi phí chẩn đoán hiếm muộn tối đa 20 triệu won cho mỗi cặp vợ chồng "
        "(áp dụng 01/12/2026); Hỗ trợ điều trị Đông y hiếm muộn tối đa 160 triệu won cho mỗi "
        "cặp vợ chồng. [1]"
    )
    items = items_for(row)
    # Facts already stated are skipped; nothing is left once every figure is said.
    said = [
        {"text": "Mức 20 và 160 triệu won, thử nghiệm 24 hộ, 5 chương trình.", "citations": ["s1"]}
    ]
    assert story_facts(said, items, [row], 2) is None
    # A text fact mostly said by an earlier line is not repeated (live L20, 26/11/2026).
    centre = row | {
        "facts": [
            {
                "kind": "technology",
                "entity": "Trung tâm ở cữ công lập Chungnam Nonsan",
                "value": "có thiết bị âm áp để phòng ngừa lây nhiễm",
                "unit": "[Chưa có thông tin]",
                "as_of": "[Chưa có thông tin]",
            }
        ]
    }
    said = [{"text": "Trung tâm có 15 phòng, thiết bị âm áp.", "citations": ["s1"]}]
    assert story_facts(said, items_for(centre), [centre], 2) is None
    fresh = [{"text": "Trung tâm có 15 phòng.", "citations": ["s1"]}]
    assert story_facts(fresh, items_for(centre), [centre], 2) is not None
    # A non-money figure whose extracted unit is a run of words is skipped (live L26).
    baby = row | {
        "facts": [
            {
                "kind": "capacity",
                "entity": "Night Nanny Luna",
                "value": "0–4 tháng tuổi",
                "unit": "trẻ sơ sinh chủ yếu",
                "as_of": "2026-11-05",
            }
        ]
    }
    assert story_facts(fresh, items_for(baby), [baby], 2) is None
    # A story with conflicting values, several stories or a zero limit get nothing.
    conflicted = row | {"contradictions": [{"field": "giá"}]}
    assert story_facts(answer["sentences"], items_for(conflicted), [conflicted], 2) is None
    assert story_facts(answer["sentences"], items, [row], 0) is None
    other = rows()[0]
    two = items_for(row, other)
    both = [{"text": "Hai tin.", "citations": ["s1", "s2"]}]
    assert story_facts(both, two, [row, other], 2) is None
    # The default (0) keeps the old answer.
    config.pipeline.chatbot.story_context_facts = 0
    plain_text = compose(answer, items_for(row), [row], config, model_sentences=1)[0]
    assert "Tin này còn nêu" not in plain_text


def by_story(story_id: str) -> dict:
    return next(row for row in rows() if row["story_id"] == story_id)


def brief_draft(*sentences):
    return {
        "sentences": [
            {"text": text, "citations": list(cites), "role": role, "label": label}
            for role, label, text, *cites in sentences
        ],
        "contradictions": [],
    }


def test_brief_layout_is_opt_in_in_schema_prompt_and_version(config) -> None:
    # Off in code; config turned it on for the project user's dashboard test (26/11/2026).
    from bc02.config import ChatCompanionSettings

    assert ChatCompanionSettings().brief_layout is False
    config.pipeline.chatbot.companion.brief_layout = False
    # sections-v2 replaces the brief roles on the dashboard since 27/11/2026; test brief-v1 alone.
    config.pipeline.chatbot.companion.section_layout = False
    from bc02.chat import behavior
    from bc02.chat.assistant import scoped_answer

    plain_schema = scoped_answer(["s1"]).model_json_schema()
    assert '"role"' not in json.dumps(plain_schema)
    schema = json.dumps(scoped_answer(["s1"], brief=True).model_json_schema())
    assert '"role"' in schema and '"label"' in schema and '"insight"' in schema
    items = list(items_for(rows()[0]).values())
    assert behavior.BRIEF_RULES not in answer_prompt("?", items, config, [], "", "", [])
    prompt = answer_prompt("?", items, config, [], "", "", [], brief=True)
    assert behavior.BRIEF_RULES in prompt and "Choose the format from the question" in prompt
    assert "brief-v1" not in answer_version(config.pipeline.chatbot)
    config.pipeline.chatbot.companion.brief_layout = True
    assert "brief-v1" in answer_version(config.pipeline.chatbot)


def test_row_labels_must_be_named_by_the_sentence_or_its_items() -> None:
    from bc02.chat.assistant import ground_labels

    korea = by_story("ivf-kr-grant")
    items = items_for(korea)
    sentences = [
        {
            "text": "Hỗ trợ 500.000 KRW mỗi hồ sơ.",
            "citations": ["s1"],
            "role": "row",
            "label": "Hàn Quốc",
        },
        {
            "text": "Hỗ trợ 500.000 KRW mỗi hồ sơ.",
            "citations": ["s1"],
            "role": "row",
            "label": "Nhật Bản",
        },
        {"text": "Câu mở đầu.", "citations": ["s1"], "role": "lead", "label": "Hàn Quốc"},
    ]
    items["s1"] = Item("s1", "story", "[s1] Quận Namu · Hàn Quốc", row=korea)
    ground_labels(sentences, items)
    assert [(s["role"], s["label"]) for s in sentences] == [
        ("row", "Hàn Quốc"),
        ("detail", ""),
        ("lead", ""),
    ]


def test_comparison_answer_renders_as_an_analyst_brief(config) -> None:
    # Layout from the project user's example (26/11/2026): lead, table by market, notable
    # changes, one observation from the data, then the gap. Sources follow display order.
    config.pipeline.chatbot.companion.provenance = False
    korea, taiwan = by_story("ivf-kr-grant"), by_story("ivf-tw-voucher")
    items = items_for(korea, taiwan)
    answer = brief_draft(
        ("gap", "", "Chưa có số liệu hỗ trợ IVF đã xuất bản cho Nhật Bản.", "s1"),
        ("insight", "", "Hàn Quốc hỗ trợ theo hồ sơ, Đài Loan cấp voucher.", "s1", "s2"),
        ("detail", "", "Lam Hải còn có trợ cấp khám thai riêng.", "s2"),
        ("row", "Hàn Quốc", "Ở Hàn Quốc, quận Namu hỗ trợ 500.000 KRW mỗi hồ sơ IVF.", "s1"),
        ("row", "Đài Loan", "Lam Hải cấp voucher IVF 20.000 TWD.", "s2"),
        ("change", "", "Voucher Lam Hải áp dụng từ 12/11/2026.", "s2"),
        ("lead", "", "Hàn Quốc và Đài Loan có số liệu hỗ trợ IVF cụ thể nhất.", "s1", "s2"),
    )
    text, sources = compose(answer, items, [korea, taiwan], config, model_sentences=7)
    assert text == (
        "Hàn Quốc và Đài Loan có số liệu hỗ trợ IVF cụ thể nhất. [1][2]\n\n"
        "| Thị trường | Điểm chính |\n| --- | --- |\n"
        "| Hàn Quốc | Quận Namu hỗ trợ 500.000 KRW mỗi hồ sơ IVF. [1] |\n"
        "| Đài Loan | Lam Hải cấp voucher IVF 20.000 TWD. [2] |\n\n"
        "Lam Hải còn có trợ cấp khám thai riêng. [2]\n\n"
        "Thay đổi đáng chú ý:\n- Voucher Lam Hải áp dụng từ 12/11/2026. [2]\n\n"
        "Nhận định từ dữ liệu: Hàn Quốc hỗ trợ theo hồ sơ, Đài Loan cấp voucher. [1][2]\n\n"
        "Chưa có số liệu hỗ trợ IVF đã xuất bản cho Nhật Bản. [1]"
    )
    assert [source["title"] for source in sources] == [korea["title"], taiwan["title"]]


def test_a_lookup_in_the_brief_layout_stays_a_paragraph(config) -> None:
    # The format follows the question: one subject gives prose, and a lone row is a detail.
    config.pipeline.chatbot.companion.provenance = False
    korea = by_story("ivf-kr-grant")
    answer = brief_draft(
        ("row", "Hàn Quốc", "Mức này áp dụng cho hồ sơ đủ điều kiện.", "s1"),
        ("lead", "", "Quận Namu hỗ trợ 500.000 KRW mỗi hồ sơ IVF.", "s1"),
    )
    text = compose(answer, items_for(korea), [korea], config, model_sentences=2)[0]
    assert text == (
        "Quận Namu hỗ trợ 500.000 KRW mỗi hồ sơ IVF. [1] "
        "Mức này áp dụng cho hồ sơ đủ điều kiện. [1]"
    )
    assert "|" not in text and "Nhận định" not in text


def section_draft(*sentences):
    return {
        "sentences": [
            {"text": text, "citations": list(cites), "role": role, "label": label, "heading": head}
            for role, head, label, text, *cites in sentences
        ],
        "contradictions": [],
    }


def test_section_layout_is_opt_in_in_schema_prompt_verifier_and_version(config) -> None:
    from bc02.chat import behavior
    from bc02.chat.assistant import scoped_answer, verify_prompt
    from bc02.config import ChatCompanionSettings

    assert ChatCompanionSettings().section_layout is False
    brief_schema = json.dumps(scoped_answer(["s1"], brief=True).model_json_schema())
    assert '"heading"' not in brief_schema
    schema = json.dumps(scoped_answer(["s1"], brief=True, sectioned=True).model_json_schema())
    assert '"heading"' in schema and '"point"' in schema and '"insight"' in schema
    assert '"row"' not in schema and '"change"' not in schema
    items = list(items_for(rows()[0]).values())
    brief = answer_prompt("?", items, config, [], "", "", [], brief=True)
    assert behavior.SECTION_RULES not in brief and "say so when you use it" in brief
    prompt = answer_prompt("?", items, config, [], "", "", [], brief=True, sectioned=True)
    assert behavior.SECTION_RULES in prompt and behavior.BRIEF_RULES not in prompt
    # Review flags go to the source list, so the writer is not asked to repeat them.
    assert "say so when you use it" not in prompt
    sentence = [{"text": "Nguồn chưa nêu thời điểm.", "citations": ["s1"]}]
    by_id = items_for(rows()[0])
    assert behavior.SECTION_GAP_VERIFY_RULE not in verify_prompt(sentence, [0], by_id)
    assert behavior.SECTION_GAP_VERIFY_RULE in verify_prompt(sentence, [0], by_id, sectioned=True)
    # Config turned it on for the dashboard on 27/11/2026; check both states explicitly.
    config.pipeline.chatbot.companion.brief_layout = True
    config.pipeline.chatbot.companion.section_layout = False
    assert "brief-v1" in answer_version(config.pipeline.chatbot)
    config.pipeline.chatbot.companion.section_layout = True
    version = answer_version(config.pipeline.chatbot)
    assert "sections-v2" in version and "brief-v1" not in version


def test_section_labels_and_headings_are_grounded() -> None:
    from bc02.chat.assistant import ground_sections

    korea = by_story("ivf-kr-grant")
    items = items_for(korea)
    items["s1"] = Item("s1", "story", "[s1] Quận Namu · Hàn Quốc · hỗ trợ IVF", row=korea)
    sentences = section_draft(
        ("point", "Các khoản hỗ trợ", "IVF", "Hỗ trợ 500.000 KRW mỗi hồ sơ.", "s1"),
        ("point", "Các khoản hỗ trợ", "Voucher", "Một khoản khác.", "s1"),
        ("detail", "Hàn Quốc dẫn đầu", "", "Câu giải thích.", "s1"),
        ("detail", "Không phải dẫn đầu", "", "Câu giải thích khác.", "s1"),
        ("detail", "Mức 500.000 KRW", "", "Câu có số.", "s1"),
        ("lead", "Tiêu đề thừa", "IVF", "Câu mở đầu.", "s1"),
    )["sentences"]
    ground_sections(sentences, items)
    assert [(s["role"], s["heading"], s["label"]) for s in sentences] == [
        ("point", "Các khoản hỗ trợ", "IVF"),
        # The items never name "Voucher", so the point becomes a paragraph of its section.
        ("detail", "Các khoản hỗ trợ", ""),
        # A heading that ranks without negation, or states a figure, is dropped.
        ("detail", "", ""),
        ("detail", "Không phải dẫn đầu", ""),
        ("detail", "", ""),
        ("lead", "", ""),
    ]


def test_a_point_does_not_repeat_the_dash_or_label_that_code_prints() -> None:
    # Live U01 and S03 (26/11/2026): "- **Hàn Quốc**: - Hàn Quốc: …", "Về phạm vi dịch vụ, …".
    from bc02.chat.assistant import ground_sections

    korea = by_story("ivf-kr-grant")
    items = items_for(korea)
    items["s1"] = Item("s1", "story", "[s1] Quận Namu · Hàn Quốc · hỗ trợ IVF", row=korea)
    sentences = section_draft(
        ("point", "Chính sách", "Hàn Quốc", "- Hàn Quốc: bỏ tiêu chí thu nhập.", "s1"),
        ("point", "Chính sách", "hỗ trợ IVF", "Về hỗ trợ IVF, quận Namu cấp tiền.", "s1"),
        ("point", "Chính sách", "Hàn Quốc", "Hàn Quốc hỗ trợ tối đa 25 lần.", "s1"),
        ("detail", "Chính sách", "", "- Một câu giải thích.", "s1"),
    )["sentences"]
    ground_sections(sentences, items)
    assert [(s["label"], s["text"]) for s in sentences] == [
        ("Hàn Quốc", "Bỏ tiêu chí thu nhập."),
        ("Hỗ trợ IVF", "Quận Namu cấp tiền."),
        # A label used as the subject of the sentence stays.
        ("Hàn Quốc", "Hàn Quốc hỗ trợ tối đa 25 lần."),
        ("", "Một câu giải thích."),
    ]


def test_answer_renders_in_the_section_layout_of_the_users_example(config) -> None:
    # Layout of the project user's edited example (26/11/2026): lead paragraph, a headed
    # section of bulleted points, a headed section of paragraphs, the gap line with Cần kiểm
    # tra, and a closing sentence. No copied lines, figures or provenance are added.
    config.pipeline.chatbot.companion.provenance = True
    korea, taiwan = by_story("ivf-kr-grant"), by_story("ivf-tw-voucher")
    items = items_for(korea, taiwan)
    answer = section_draft(
        # Sections follow the writer's order; roles are regrouped around them.
        ("gap", "", "", "Nguồn chưa nêu thời điểm áp dụng ở các nước khác.", "s1"),
        ("point", "Các khoản được nêu", "Quận Namu", "Hỗ trợ 500.000 KRW mỗi hồ sơ.", "s1"),
        ("detail", "Hai nơi khác nhau thế nào?", "", "Hai mức này khác đơn vị.", "s1", "s2"),
        ("gap", "", "", "Cần dữ liệu cùng tiêu chí để so sánh.", "s1"),
        ("point", "Các khoản được nêu", "Lam Hải", "Voucher 20.000 TWD. [Cần kiểm tra]", "s2"),
        ("point", "Các khoản được nêu", "Quận Namu", "Áp dụng cho hồ sơ đủ điều kiện.", "s1"),
        ("lead", "", "", "Hai địa phương có số liệu hỗ trợ IVF.", "s1", "s2"),
    )
    text, sources = compose(answer, items, [korea, taiwan], config, model_sentences=7)
    assert text == (
        "Hai địa phương có số liệu hỗ trợ IVF. [1][2]\n\n"
        "**Các khoản được nêu**\n\n"
        "- **Quận Namu**: Hỗ trợ 500.000 KRW mỗi hồ sơ. [1] "
        "Áp dụng cho hồ sơ đủ điều kiện. [1]\n"
        "- **Lam Hải**: Voucher 20.000 TWD. [2]\n\n"
        "**Hai nơi khác nhau thế nào?**\n\n"
        "Hai mức này khác đơn vị. [1][2]\n\n"
        "**Điều chưa xác minh được:** Nguồn chưa nêu thời điểm áp dụng ở các nước khác. "
        "Cần kiểm tra. [1]\n\n"
        "Cần dữ liệu cùng tiêu chí để so sánh. [1]"
    )
    assert "Tin này còn nêu" not in text and "Tin đăng ngày" not in text
    assert [source["title"] for source in sources] == [korea["title"], taiwan["title"]]


def test_without_a_gap_line_the_first_review_tag_stays(config) -> None:
    # AGENTS.md: a missing detail is marked Cần kiểm tra. Only the gap line may replace the tag.
    config.pipeline.chatbot.companion.provenance = False
    korea = by_story("ivf-kr-grant")
    answer = section_draft(
        ("lead", "", "", "Quận Namu hỗ trợ IVF. Cần kiểm tra.", "s1"),
        ("detail", "", "", "Nguồn chưa nêu thời điểm. Cần kiểm tra.", "s1"),
    )
    text = compose(answer, items_for(korea), [korea], config, model_sentences=2)[0]
    assert text.count("Cần kiểm tra") == 1 and text.startswith(
        "Quận Namu hỗ trợ IVF. Cần kiểm tra."
    )


def test_a_lookup_in_the_section_layout_stays_a_paragraph(config) -> None:
    config.pipeline.chatbot.companion.provenance = False
    korea = by_story("ivf-kr-grant")
    answer = section_draft(
        ("detail", "", "", "Mức này áp dụng cho hồ sơ đủ điều kiện.", "s1"),
        ("lead", "", "", "Quận Namu hỗ trợ 500.000 KRW mỗi hồ sơ IVF.", "s1"),
    )
    text = compose(answer, items_for(korea), [korea], config, model_sentences=2)[0]
    # The format follows the question: a lookup without headings or points is one paragraph.
    assert text == (
        "Quận Namu hỗ trợ 500.000 KRW mỗi hồ sơ IVF. [1] "
        "Mức này áp dụng cho hồ sơ đủ điều kiện. [1]"
    )


def test_a_detail_about_the_previous_point_continues_its_bullet() -> None:
    # Live U01 (26/11/2026): "Hàn Quốc cũng có …" split the country list into paragraphs.
    from bc02.chat.assistant import section_blocks

    ordered = section_draft(
        ("point", "Chính sách", "Hàn Quốc", "Bỏ tiêu chí thu nhập.", "s1"),
        ("detail", "Chính sách", "", "Hàn Quốc cũng hỗ trợ đông lạnh trứng.", "s1"),
        ("point", "Chính sách", "Đài Loan", "Tăng trợ cấp IVF.", "s2"),
        # Live S03 (27/11/2026): a detail citing only this point's items continues it.
        ("detail", "Chính sách", "", "Nguồn không nêu giá.", "s2", "f1"),
        # A detail that also cites another bullet's item compares them, so it stays apart.
        ("detail", "Chính sách", "", "Hai nơi dùng đơn vị khác nhau.", "s1", "s2"),
    )["sentences"]
    blocks = section_blocks(ordered, [], lambda s: s["text"], lambda cites: "")
    assert blocks == [
        "**Chính sách**",
        "- **Hàn Quốc**: Bỏ tiêu chí thu nhập. Hàn Quốc cũng hỗ trợ đông lạnh trứng.\n"
        "- **Đài Loan**: Tăng trợ cấp IVF. Nguồn không nêu giá.",
        "Hai nơi dùng đơn vị khác nhau.",
    ]


def test_insights_come_before_the_gap_under_their_own_heading() -> None:
    # sections-v2 (27/11/2026): the project user asked for the assistant's own reading of the
    # sources; it stays a cross-source observation checked like brief-v1 insights.
    from bc02.chat.assistant import section_blocks, section_order

    written = section_draft(
        ("gap", "", "", "Nguồn chưa nêu thời điểm.", "s1"),
        ("insight", "", "", "Hai nơi hỗ trợ cùng một điều trị theo cách khác nhau.", "s1", "s2"),
        ("point", "Chính sách", "Hàn Quốc", "Bỏ tiêu chí thu nhập.", "s1"),
        ("point", "Chính sách", "Đài Loan", "Tăng trợ cấp IVF.", "s2"),
        ("lead", "", "", "Hai thị trường có số liệu.", "s1", "s2"),
    )["sentences"]
    blocks = section_blocks(section_order(written), [], lambda s: s["text"], lambda c: "[1]")
    assert blocks == [
        "Hai thị trường có số liệu.",
        "**Chính sách**",
        "- **Hàn Quốc**: Bỏ tiêu chí thu nhập.\n- **Đài Loan**: Tăng trợ cấp IVF.",
        "**Nhận định từ dữ liệu**",
        "Hai nơi hỗ trợ cùng một điều trị theo cách khác nhau.",
        "**Điều chưa xác minh được:** Nguồn chưa nêu thời điểm. Cần kiểm tra. [1]",
    ]


def test_long_prose_in_the_section_layout_splits_by_source() -> None:
    # Live S01 (26/11/2026): five untitled details after the lead read as one wall of text.
    from bc02.chat.assistant import section_blocks

    def line(sentence):
        return sentence["text"]

    def marks(cites):
        return ""

    ordered = section_draft(
        ("lead", "", "", "Mở đầu.", "s1", "s2"),
        ("detail", "", "", "A1.", "s1"),
        ("detail", "", "", "A2.", "s1"),
        ("detail", "", "", "B1.", "s2"),
        ("detail", "", "", "B2.", "s2"),
        ("gap", "", "", "Thiếu so sánh.", "s1"),
    )["sentences"]
    blocks = section_blocks(ordered, [], line, marks)
    assert blocks == [
        "Mở đầu.",
        "A1. A2.",
        "B1. B2.",
        "**Điều chưa xác minh được:** Thiếu so sánh. Cần kiểm tra. ",
    ]
    short = section_blocks(ordered[:2], [], line, marks, [{"text": "Chép.", "citations": ["s1"]}])
    assert short == ["Mở đầu. A1. Chép."]


def test_supplementary_figures_come_from_the_next_ranked_stories(config) -> None:
    # facts-v1 (27/11/2026, option c): more published figures without more story cards.
    import copy

    from bc02.chat.facts import supplement_facts

    data = rows()
    korea = by_story("ivf-kr-grant")
    package = next(
        row for row in data if row["story_id"] == "oc-kr-14" and row["week"] == "2026-11-09"
    )
    # A newer week of the Korean package with a higher price, so code computes the change.
    newer = copy.deepcopy(package)
    # It belongs to the same 16/11 snapshot as the other o_cu stories of that week.
    same_week = by_story("oc-kr-capacity")
    for key in ("week", "period_at", "period_executed_at", "run_id"):
        if key in same_week:
            newer[key] = same_week[key]
    newer["facts"][0]["value"] = "4.100.000"
    data.append(newer)
    # The Korean card again from another run: still the same story, so no figure line.
    rerun = {**korea, "run_id": "another-run"}
    extra = [
        by_story("ivf-tw-voucher"),
        by_story("oc-kr-discount"),  # its unit is missing, so the figure stays out
        korea,  # already a full card
        rerun,
        by_story("ts-tw-grant"),
    ]
    lines, origins, changes = supplement_facts(data, [korea, newer], extra, config)
    assert [line.split(" · ")[4].split(":")[0] for line in lines] == [
        "Voucher IVF Lam Hải",
        "Trợ cấp khám thai Lam Hải",
    ]
    assert all(line.startswith("Số liệu đã kiểm chứng · ") for line in lines)
    assert len(origins) == len(lines)
    assert len(changes) == 1 and "3.800.000" in changes[0] and "4.100.000 KRW" in changes[0]
    assert changes[0].endswith(", tăng, chênh lệch 300.000 KRW")
    config.pipeline.chatbot.fact_supplement_items = 1
    assert len(supplement_facts(data, [korea], extra, config)[0]) == 1


def test_supplementary_figures_have_their_own_budget_after_the_cards(config) -> None:
    from bc02.chat.assistant import SUPPLEMENT_MARK, context_items

    korea = by_story("ivf-kr-grant")
    config.pipeline.chatbot.fact_supplement_chars = 200
    lines = ["Số liệu đã kiểm chứng · a: 1 KRW", "Số liệu thay đổi · b: 1 → 2 KRW", "x" * 300]
    items = context_items(
        ["Đếm 3 tin."],
        [korea],
        [],
        config,
        supplement=lines,
        supplement_origins=[("https://example.org/a", ("d", "s", "w"))],
    )
    assert [item.id for item in items] == ["f1", "s1", "f2", "f3"]
    assert items[2].text.startswith(f"[f2] {SUPPLEMENT_MARK}") and items[2].links
    assert not items[3].links  # a computed change has no article of its own
    # The answer schema may cite them, and the writer is told what they are.
    prompt = answer_prompt("?", items, config, [], "", "", [])
    assert "are verified figures from further published stories" in prompt
    assert "are verified figures from further published" not in answer_prompt(
        "?", items[:2], config, [], "", "", []
    )
    # Off in code, on in config for the dashboard since 27/11/2026.
    from bc02.config import ChatbotSettings

    assert ChatbotSettings.model_fields["fact_supplement"].default is False
    config.pipeline.chatbot.fact_supplement = False
    assert "facts-v1" not in answer_version(config.pipeline.chatbot)
    config.pipeline.chatbot.fact_supplement = True
    assert "+facts-v1" in answer_version(config.pipeline.chatbot)
    config.pipeline.chatbot.agent.enabled = True
    # The agent fetches its own records, so its answers carry no figure-line version.
    assert "facts-v1" not in answer_version(config.pipeline.chatbot)


def test_repeated_figure_lines_are_pruned_from_a_sentence() -> None:
    # Live U01 (27/11/2026): one value cited from a card and two figure lines that repeat it.
    from bc02.chat.guard import prune_citations

    cited = {
        "s1": "[s1] Đài Loan · IVF 3.0 tối đa 15 vạn Đài tệ, 13 vạn với nhóm 40 tuổi",
        "f2": "[f2] Số liệu bổ sung: IVF 3.0: 15 vạn Đài tệ",
        "f3": "[f3] Số liệu bổ sung: IVF 3.0: 15 vạn Đài tệ",
        "f4": "[f4] Số liệu bổ sung: xét nghiệm: 7.000 Đài tệ",
        "s2": "[s2] Hàn Quốc · bỏ tiêu chí thu nhập",
    }
    sentences = [
        {"text": "Mức tối đa là 15 vạn Đài tệ.", "citations": ["s1", "f2", "f3"]},
        {"text": "Mức 15 vạn và 7.000 Đài tệ.", "citations": ["s1", "f4", "f2"]},
        {"text": "Hai nước có chính sách.", "citations": ["s1", "s2", "f2"]},
        {"text": "Mức 15 vạn Đài tệ.", "citations": ["f2", "f3"]},
        {"text": "Mức 15 vạn Đài tệ.", "citations": ["f3"]},
    ]
    prune_citations(sentences, cited, {"f2", "f3", "f4"})
    assert [s["citations"] for s in sentences] == [
        ["s1"],
        ["s1", "f4"],  # f4 alone states 7.000
        ["s1", "s2"],  # story cards are never pruned
        ["f2"],
        ["f3"],  # a sentence keeps one citation
    ]


def test_an_insight_needs_two_stories_and_an_answer_always_has_a_lead() -> None:
    from bc02.chat.assistant import section_order, single_source_insights

    korea, taiwan = by_story("ivf-kr-grant"), by_story("ivf-tw-voucher")
    items = items_for(korea, taiwan)
    # A figure line of the Korean story counts as the same story as its card.
    items["f1"] = Item(
        "f1", "fact", "[f1] Số liệu bổ sung: x", related=(("d", "ivf-kr-grant", "r"),)
    )
    sentences = section_draft(
        ("insight", "", "", "Một tin, hai trích dẫn.", "s1", "f1"),
        ("insight", "", "", "Hai tin khác nhau.", "s1", "s2"),
    )["sentences"]
    single_source_insights(sentences, items)
    assert [s["role"] for s in sentences] == ["detail", "insight"]
    # Live S01 (27/11/2026): no lead even after the repair; the first body sentence opens.
    written = section_draft(
        ("point", "Kỹ thuật", "PPOS", "PPOS được dùng nhiều hơn.", "s1"),
        ("detail", "Kỹ thuật", "", "Chi tiết.", "s1"),
        ("gap", "", "", "Thiếu so sánh.", "s1"),
    )["sentences"]
    ordered = section_order(written)
    assert [(s["role"], s["label"], s["heading"]) for s in ordered] == [
        ("lead", "", ""),
        ("detail", "", "Kỹ thuật"),
        ("gap", "", ""),
    ]


def test_hits_spread_across_countries_within_the_pool() -> None:
    from bc02.chat.facts import spread_by_country

    hits = ["kr1", "kr2", "kr3", "jp1", "kr4", "tw1", "vn1"]
    country = {"kr": "Hàn Quốc", "jp": "Nhật Bản", "tw": "Đài Loan", "vn": "Việt Nam"}
    spread = spread_by_country(hits, lambda key: country[key[:2]], 6)
    # Best of each country inside the pool first, then the rest in rank; vn1 is past the pool.
    assert spread == ["kr1", "jp1", "tw1", "kr2", "kr3", "kr4", "vn1"]
    assert spread_by_country(hits, lambda key: country[key[:2]], 0) == hits


def test_cross_country_questions_are_recognised() -> None:
    from bc02.chat.facts import CROSS_COUNTRY
    from bc02.pipeline.insights import plain

    asks = [
        "Các quốc gia khác có số liệu chính sách và hỗ trợ nào trong dữ liệu đã xuất bản?",
        "Nước nào có trợ cấp IVF cao nhất?",
        "So sánh giữa các thị trường về giá gói ở cữ",
    ]
    assert all(CROSS_COUNTRY.search(plain(question)) for question in asks)
    assert not CROSS_COUNTRY.search(plain("Giá gói ở cữ Lá Cọ tại Hàn Quốc là bao nhiêu?"))


def test_figures_of_the_asked_kind_spread_across_countries(config) -> None:
    from bc02.chat.facts import fact_lookup

    base = by_story("ivf-kr-grant")

    def policy(story_id: str, country: str, entity: str, value: str) -> dict:
        fact = {
            "kind": "policy",
            "entity": entity,
            "value": value,
            "unit": "won",
            "as_of": "2026-12-01",
        }
        return base | {"story_id": story_id, "country": country, "facts": [fact]}

    data = [
        policy("kr-a", "Hàn Quốc", "Hỗ trợ chính sách IVF Seoul", "500.000"),
        policy("kr-b", "Hàn Quốc", "Hỗ trợ chính sách IVF Busan", "400.000"),
        policy("kr-c", "Hàn Quốc", "Hỗ trợ chính sách IVF Daegu", "300.000"),
        policy("tw-a", "Đài Loan", "Trợ cấp IVF Đào Viên", "150.000"),
    ]
    question = "Các quốc gia có số liệu chính sách hỗ trợ nào?"
    config.pipeline.chatbot.max_fact_items = 2
    config.pipeline.chatbot.country_spread_pool = 40

    def countries(lines: list[str]) -> list[str]:
        return [line.split(" · ")[2] for line in lines]

    assert countries(fact_lookup(data, config, question)[0]) == ["Hàn Quốc", "Hàn Quốc"]
    spread = fact_lookup(data, config, question, spread=True)[0]
    assert countries(spread) == ["Hàn Quốc", "Đài Loan"]
    assert "Trợ cấp IVF Đào Viên: 150.000 won" in spread[1]
    # The pool setting at 0 turns the spread off.
    config.pipeline.chatbot.country_spread_pool = 0
    assert countries(fact_lookup(data, config, question, spread=True)[0]) == ["Hàn Quốc"] * 2


def test_rows_of_one_subject_share_a_cell_and_review_tags_are_not_repeated(config) -> None:
    config.pipeline.chatbot.companion.provenance = False
    korea, taiwan = by_story("ivf-kr-grant"), by_story("ivf-tw-voucher")
    answer = brief_draft(
        ("lead", "", "Hai thị trường có số liệu. [Cần kiểm tra]", "s1", "s2"),
        ("row", "Hàn Quốc", "Namu hỗ trợ 500.000 KRW. [Cần kiểm tra]", "s1"),
        ("row", "Hàn Quốc", "Hồ sơ phải đủ điều kiện.", "s1"),
        ("row", "Đài Loan", "Voucher 20.000 TWD. [Cần kiểm tra]", "s2"),
    )
    text = compose(answer, items_for(korea, taiwan), [korea, taiwan], config, model_sentences=4)[0]
    assert "| Hàn Quốc | Namu hỗ trợ 500.000 KRW. [1] Hồ sơ phải đủ điều kiện. [1] |" in text
    assert text.count("| Hàn Quốc |") == 1 and "| Đài Loan | Voucher 20.000 TWD. [2] |" in text
    assert text.count("[Cần kiểm tra]") == 1


def test_country_openings_become_rows_and_repeated_review_words_collapse(config) -> None:
    # Live U01 (26/11/2026): details opening with "Ở Hàn Quốc, …" and "Cần kiểm tra." after
    # every sentence.
    from bc02.chat.assistant import ground_labels

    config.pipeline.chatbot.companion.provenance = False
    korea, taiwan = by_story("ivf-kr-grant"), by_story("ivf-tw-voucher")
    items = items_for(korea, taiwan)
    answer = brief_draft(
        ("lead", "", "Hai thị trường có số liệu. Cần kiểm tra.", "s1", "s2"),
        ("detail", "", "Ở Hàn Quốc, Namu hỗ trợ 500.000 KRW. Cần kiểm tra.", "s1"),
        ("detail", "", "Ở Đài Loan, voucher 20.000 TWD. Cần kiểm tra.", "s2"),
        ("detail", "", "Ở Pháp, chưa có tin.", "s1"),
    )
    ground_labels(answer["sentences"], items)
    assert [(s["role"], s["label"]) for s in answer["sentences"]] == [
        ("lead", ""),
        ("row", "Hàn Quốc"),
        ("row", "Đài Loan"),
        ("detail", ""),
    ]
    text = compose(answer, items, [korea, taiwan], config, model_sentences=4)[0]
    assert "| Hàn Quốc | Namu hỗ trợ 500.000 KRW. [1] |" in text
    assert text.count("Cần kiểm tra") == 1
    # One country opening alone stays a detail sentence.
    single = brief_draft(("detail", "", "Ở Hàn Quốc, Namu hỗ trợ 500.000 KRW.", "s1"))
    ground_labels(single["sentences"], items)
    assert single["sentences"][0]["role"] == "detail"
