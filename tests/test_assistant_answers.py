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
