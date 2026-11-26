"""Shortcut answers stay on the story the question names (live review L07, L22, L26, 25/11/2026).

Rows mirror the shape of the published records behind each failure, with fixture hosts.
"""

from datetime import UTC, datetime

import pytest
from chat_golden_fixture import snapshot_row

from bc02.chat.assistant import Route, resolve_context
from bc02.chat.context import ChatContext
from bc02.chat.facts import fact_lookup
from bc02.chat.readout import readout
from bc02.chat.tools import PublishedCorpus, initial_records
from bc02.config import load_config

NOW = datetime(2026, 11, 25, 2, 40, tzinfo=UTC)
MISSING = "[Chưa có thông tin]"


def test_requested_operator_and_same_service_follow_up():
    from bc02.chat.assistant import Item, include_requested_operator
    from bc02.dashboard.chat import follow_ups

    claim = "ss-consul ra mắt dịch vụ Night Nanny Luna."
    row = dict(LUNA, claims=[{"field": "summary", "text": claim}])
    items = {"s1": Item("s1", "story", claim, row=row)}
    question = "Night Nanny Luna ghi đơn vị khai trương, giờ phục vụ và phí ra sao?"
    draft = [{"text": "Dịch vụ có giá từ 66.000 yên.", "citations": ["s1"]}]
    include_requested_operator(question, draft, items)
    include_requested_operator(question, draft, items)
    assert draft == [
        {"text": claim, "citations": ["s1"]},
        {"text": "Dịch vụ có giá từ 66.000 yên.", "citations": ["s1"]},
    ]
    for unrelated in ["Night Nanny Luna giá bao nhiêu?", "Đơn vị khai trương Dịch vụ An là ai?"]:
        price_only = draft[1:].copy()
        include_requested_operator(unrelated, price_only, items)
        assert price_only == draft[1:]
    first = follow_ups([row], ChatContext(), load_config())[0]
    assert "Night Nanny Luna" in first and "khoản" in first


def test_priced_service_follow_up_keeps_its_service_details():
    from bc02.dashboard.chat import follow_ups

    config = load_config()
    row = dict(LUNA, facts=[dict(fact, entity="Bảo mẫu đêm Luna") for fact in LUNA["facts"]])
    question = follow_ups([row], ChatContext(), config)[0]
    corpus = PublishedCorpus([row], config)
    records = initial_records(corpus, question, "", ChatContext())
    assert any(record.story for record in records)
    assert readout(corpus, question, ChatContext(), records) == []


def test_total_only_with_period_prefix_is_answered_from_published_records():
    from bc02.chat.facts import count_only

    question = (
        "Trong kỳ báo cáo bắt đầu 23/11/2026, scope Ở cữ có bao nhiêu tin đã xuất bản? "
        "Chỉ cần tổng."
    )
    context = ChatContext(domains=("o_cu",), weeks=("2026-11-23",))
    corpus = PublishedCorpus([NANNY_CN, FEE_KR], load_config())
    assert count_only(question)
    records = initial_records(corpus, question, "", context)
    assert [record.data for record in readout(corpus, question, context, records)] == [
        "2 tin đã xuất bản."
    ]
    assert len(records[0].sources) == 2
    assert not count_only(question.replace("Chỉ cần tổng.", "Kèm tên các đơn vị."))


def test_myriad_supports_its_conversion_but_not_an_unrelated_number():
    from bc02.chat.guard import sentence_problems

    config = load_config()
    source = {"s1": "Khoản hỗ trợ là 300만 won."}

    def problems(text):
        return sentence_problems(
            [{"text": text, "citations": ["s1"]}], source, config.pipeline.chatbot, 0.1
        )

    assert not problems("Khoản hỗ trợ là 3 triệu won.")
    assert problems("Khoản hỗ trợ là 39 triệu won.")


def story(story_id, domain_id, week, country, title, summary, facts, published):
    row = snapshot_row(
        {
            "story_id": story_id,
            "domain_id": domain_id,
            "week": week,
            "country": country,
            "title": title,
            "summary": summary,
            "topics": [],
            "sources": [[f"{story_id}-host", story_id, "media", "vi", published]],
            "facts": facts,
        }
    )
    row["current"] = week == "2026-11-23"
    return row


LUNA = story(
    "jp-luna",
    "cham_soc_sau_sinh",
    "2026-11-09",
    "Nhật Bản",
    "ss-consul ra mắt dịch vụ chăm sóc sau sinh ban đêm tại nhà",
    "ss-consul bắt đầu dịch vụ chăm sóc sau sinh tại nhà ban đêm Night Nanny Luna "
    "từ 22:00 đến 7:00.",
    [
        {
            "kind": "service",
            "entity": "Night Nanny Luna",
            "value": "22:00 đến 7:00",
            "unit": "giờ",
            "as_of": "2026-11-05",
        },
        {
            "kind": "price",
            "entity": "Night Nanny Luna",
            "value": "66.000",
            "unit": "JPY/đêm",
            "as_of": "2026-11-05",
        },
    ],
    "2026-11-05T22:40:00+09:00",
)
NANNY_CN = story(
    "cn-nanny",
    "o_cu",
    "2026-11-23",
    "Trung Quốc",
    "Bảo mẫu ở cữ chia tay em bé sau 3 tháng chăm sóc",
    "Chi phí thuê bảo mẫu ở cữ có thể từ 15.000-30.000 nhân dân tệ cho 26 ngày.",
    [
        {
            "kind": "price",
            "entity": "Thuê bảo mẫu ở cữ",
            "value": "15.000-30.000 nhân dân tệ",
            "unit": "cho một đợt chăm sóc 26 ngày",
            "as_of": MISSING,
        }
    ],
    "2026-11-22T08:00:00+08:00",
)
FEE_KR = story(
    "kr-fee",
    "o_cu",
    "2026-11-23",
    "Hàn Quốc",
    "Bộ Y tế Hàn Quốc sẽ công bố chi phí dịch vụ phụ của trung tâm ở cữ",
    "Bộ Y tế sẽ công bố chi phí dịch vụ phụ của trung tâm ở cữ.",
    [],
    "2026-11-22T08:00:00+09:00",
)
NAGOYA = story(
    "jp-nagoya",
    "ho_tro_sinh_san",
    "2026-11-23",
    "Nhật Bản",
    "Nagoya hỗ trợ chi phí điều trị hiếm muộn bằng y tế tiên tiến",
    "Nagoya trợ cấp 70% chi phí y tế tiên tiến không được bảo hiểm, tối đa 50.000 yên.",
    [
        {
            "kind": "policy",
            "entity": "Thành phố Nagoya",
            "value": "trợ cấp y tế tiên tiến không được bảo hiểm",
            "unit": MISSING,
            "as_of": MISSING,
        },
        {
            "kind": "price",
            "entity": "Y tế tiên tiến trong điều trị hiếm muộn",
            "value": "70% chi phí, tối đa 50.000 yên",
            "unit": "yên",
            "as_of": MISSING,
        },
    ],
    "2026-11-22T08:00:00+09:00",
)
IVF_KR = story(
    "kr-ivf",
    "ho_tro_sinh_san",
    "2026-11-23",
    "Hàn Quốc",
    "Hàn Quốc mở rộng hỗ trợ chi phí điều trị hiếm muộn",
    "Hàn Quốc mở rộng hỗ trợ.",
    [
        {
            "kind": "policy",
            "entity": "Chính sách hỗ trợ điều trị hiếm muộn",
            "value": "không giới hạn thu nhập",
            "unit": MISSING,
            "as_of": "2026",
        },
        {
            "kind": "policy",
            "entity": "Hàn Quốc - thời điểm nộp hồ sơ",
            "value": "trước khi điều trị",
            "unit": MISSING,
            "as_of": "2026",
        },
    ],
    "2026-11-22T08:00:00+09:00",
)
SEOUL = story(
    "kr-seoul",
    "o_cu",
    "2026-11-23",
    "Hàn Quốc",
    "Seoul mở rộng dự án ở cữ và hỗ trợ sinh con",
    "Seoul sẽ tăng trung tâm ở cữ an tâm lên 11 nơi vào năm 2030.",
    [
        {
            "kind": "service",
            "entity": "trung tâm ở cữ công lập kiểu Seoul",
            "value": "11",
            "unit": "nơi",
            "as_of": "năm 2030",
        }
    ],
    "2026-11-22T08:00:00+09:00",
)
POLICY_KR = story(
    "kr-policy",
    "o_cu",
    "2026-11-23",
    "Hàn Quốc",
    "Tổng hợp 10 khoản hỗ trợ sinh con năm 2026",
    "Các khoản hỗ trợ sinh con.",
    [
        {
            "kind": "policy",
            "entity": "hỗ trợ chi phí khám thai và sinh nở",
            "value": "1.000.000",
            "unit": "won",
            "as_of": "2026",
        }
    ],
    "2026-11-22T08:00:00+09:00",
)

LUNA_QUESTION = (
    "Thông báo Night Nanny Luna ghi đơn vị khai trương, khung giờ đặt và bảng giá "
    "một đêm kèm phí đi lại ra sao?"
)


def route(*domains: str) -> Route:
    return Route(
        intent="article",
        domain_ids=list(domains),
        weeks=[],
        countries=[],
        search_query="",
        remember=[],
    )


def test_named_story_scope_beats_a_price_topic_alias() -> None:
    config = load_config()
    rows = [LUNA, NANNY_CN, FEE_KR]
    # Before the fix the alias "bảng giá" of an o_cu topic replaced the named story's scope.
    _, guessed = resolve_context(
        rows, route("cham_soc_sau_sinh"), ChatContext(), LUNA_QUESTION, config, NOW
    )
    assert guessed.domains == ("o_cu",)
    scoped, resolved = resolve_context(
        rows,
        route("cham_soc_sau_sinh"),
        ChatContext(),
        LUNA_QUESTION,
        config,
        NOW,
        entity_scopes=("cham_soc_sau_sinh",),
    )
    assert resolved.domains == ("cham_soc_sau_sinh",)
    assert [row["story_id"] for row in scoped] == ["jp-luna"]


def test_topic_alias_still_applies_inside_the_named_scope() -> None:
    config = load_config()
    _, resolved = resolve_context(
        [NANNY_CN, FEE_KR],
        route("o_cu"),
        ChatContext(),
        "Bảng giá thuê bảo mẫu ở cữ hiện nay?",
        config,
        NOW,
        entity_scopes=("o_cu",),
    )
    assert resolved.domains == ("o_cu",)
    assert resolved.topic_id == "o_cu/gia_goi_dich_vu"


def test_single_price_note_never_comes_from_a_lower_ranked_story() -> None:
    config = load_config()
    corpus = PublishedCorpus([FEE_KR, NANNY_CN], config)
    question = "Bộ Y tế Hàn Quốc công bố chi phí dịch vụ phụ của trung tâm ở cữ thế nào?"
    context = ChatContext(domains=("o_cu",))
    records = initial_records(corpus, question, "", context)
    assert records[0].sources[0]["story_id"] == "kr-fee"
    assert readout(corpus, question, context, records) == []


def test_fact_lookup_keeps_the_named_fact_of_another_kind() -> None:
    config = load_config()
    question = (
        "Theo bản tin Nagoya, khoản hỗ trợ y tế tiên tiến trong điều trị hiếm muộn "
        "chi trả tỷ lệ nào và tối đa bao nhiêu?"
    )
    lines, stories = fact_lookup([IVF_KR, NAGOYA], config, question)
    assert "70% chi phí, tối đa 50.000 yên" in lines[0]
    assert stories[0]["story_id"] == "jp-nagoya"


def test_fact_lookup_prefers_entity_overlap_over_the_guessed_kind() -> None:
    config = load_config()
    question = (
        "Trong tin Seoul mở rộng dự án hỗ trợ sinh con, nguồn ghi bao nhiêu nơi cho "
        "trung tâm ở cữ công lập kiểu Seoul?"
    )
    lines, stories = fact_lookup([POLICY_KR, SEOUL], config, question)
    assert "trung tâm ở cữ công lập kiểu Seoul: 11 nơi" in lines[0]
    assert stories[0]["story_id"] == "kr-seoul"


def test_named_story_question_goes_to_the_writer_not_the_price_shortcut() -> None:
    config = load_config()
    corpus = PublishedCorpus([LUNA, NANNY_CN, FEE_KR], config)
    context = ChatContext(domains=("cham_soc_sau_sinh",))
    records = initial_records(corpus, LUNA_QUESTION, "", context)
    assert [record.sources[0]["story_id"] for record in records if record.story] == ["jp-luna"]
    # The story card still reaches the writer with the hours and the price.
    assert readout(corpus, LUNA_QUESTION, context, records) == []


def test_price_comparison_across_countries_keeps_the_shortcut() -> None:
    config = load_config()
    other = story(
        "kr-nanny",
        "o_cu",
        "2026-11-23",
        "Hàn Quốc",
        "Giá thuê bảo mẫu ở cữ tại Hàn Quốc",
        "Thuê bảo mẫu ở cữ tại Hàn Quốc.",
        [
            {
                "kind": "price",
                "entity": "Thuê bảo mẫu ở cữ",
                "value": "3.000.000",
                "unit": "won",
                "as_of": "2026-11",
            }
        ],
        "2026-11-22T08:00:00+09:00",
    )
    corpus = PublishedCorpus([NANNY_CN, other], config)
    question = "So sánh giá thuê bảo mẫu ở cữ giữa Trung Quốc và Hàn Quốc."
    context = ChatContext(domains=("o_cu",), countries=("Hàn Quốc", "Trung Quốc"))
    records = initial_records(corpus, question, "", context)
    notes = readout(corpus, question, context, records)
    text = " ".join(record.data for record in notes if isinstance(record.data, str))
    assert "Hàn Quốc" in text and "Trung Quốc" in text


def test_provider_name_from_a_published_title_is_not_untranslated_text() -> None:
    from bc02.chat.guard import sentence_problems

    config = load_config()
    settings = config.pipeline.chatbot
    terms = config.pipeline.translation.foreign_terms
    card = "[s1] Tin đã xuất bản\nTiêu đề: ss-consul ra mắt dịch vụ chăm sóc sau sinh ban đêm"
    named = [{"text": "Dịch vụ Night Nanny Luna do ss-consul khai trương.", "citations": ["s1"]}]
    assert sentence_problems(named, {"s1": card}, settings, 0.1, terms) == []
    # Words absent from the cited title are still untranslated text.
    english = [{"text": "Dịch vụ do ss-consul cung cấp theo gói night care.", "citations": ["s1"]}]
    assert sentence_problems(english, {"s1": card}, settings, 0.1, terms)


def test_provider_name_from_a_published_summary_or_fact_line_is_a_name() -> None:
    # Live L26 (26/11/2026): the cited card named ss-consul only in its summary and fact lines.
    from bc02.chat.guard import sentence_problems

    config = load_config()
    settings = config.pipeline.chatbot
    terms = config.pipeline.translation.foreign_terms
    card = (
        "[s1] Tin đã xuất bản\nTiêu đề: Dịch vụ chăm sóc sau sinh ban đêm tại nhà ra mắt ở Nhật Bản"
        "\nTóm tắt: ss-consul ra mắt dịch vụ ban đêm.\nSố liệu · ss-consul · service: ban đêm"
    )
    named = [{"text": "ss-consul ra mắt dịch vụ ban đêm tại nhà.", "citations": ["s1"]}]
    assert sentence_problems(named, {"s1": card}, settings, 0.1, terms) == []
    # Latin words of an original-language chunk are not published fields: still blocked.
    chunk = "[c1] Đoạn bài gốc · https://x.invalid · ngôn ngữ en\nWe offer night care at home."
    english = [{"text": "ss-consul cung cấp night care at home.", "citations": ["s1", "c1"]}]
    assert sentence_problems(english, {"s1": card, "c1": chunk}, settings, 0.1, terms)


def test_uncited_numbers_get_the_item_that_states_them() -> None:
    from bc02.chat.guard import complete_citations

    items = {
        "s1": "IVF 3.0: tối đa 150.000 Đài tệ cho người dưới 40 tuổi.",
        "s2": "Xét nghiệm di truyền: hỗ trợ tăng từ 5.000 lên 7.000 Đài tệ.",
        "c1": "Năm 2026 có 40 cơ sở tham gia.",
    }
    row = {"text": "IVF 3.0 tối đa 150.000 Đài tệ; xét nghiệm 7.000 Đài tệ.", "citations": ["s1"]}
    complete_citations([row], items)
    assert row["citations"] == ["s1", "s2"]
    # Numbers no item states are left for the number check to reject.
    odd = {"text": "Mức 999.000 Đài tệ.", "citations": ["s1"]}
    complete_citations([odd], items)
    assert odd["citations"] == ["s1"]


def test_one_story_answer_gets_published_context_with_new_figures() -> None:
    from bc02.chat.assistant import Item, compose

    config = load_config()
    row = dict(NAGOYA)
    row["claims"] = [
        {"field": "title", "text": row["title"], "source_url": row["links"][0]},
        {
            "field": "summary",
            "text": "Nagoya trợ cấp 70% chi phí y tế tiên tiến, tối đa 50.000 yên.",
            "source_url": row["links"][0],
        },
        {
            "field": "summary",
            "text": "Chương trình áp dụng cho người điều trị từ tháng 4 và nhận đơn từ ngày 1/12.",
            "source_url": row["links"][0],
        },
        {
            "field": "summary",
            "text": "Đây là biện pháp giảm gánh nặng cho các gia đình.",
            "source_url": row["links"][0],
        },
    ]
    items = {"s1": Item("s1", "story", "[s1] card", row=row)}
    draft = {
        "sentences": [
            {"text": "Nagoya chi trả 70% chi phí, tối đa 50.000 yên.", "citations": ["s1"]}
        ],
        "contradictions": [],
    }
    text, sources = compose(draft, items, [row], config, model_sentences=1)
    # 26/11/2026: copied sentences continue the answer paragraph, with no machine label.
    assert "Chi tiết khác trong tin" not in text
    lead = text.split("\n\n")[0]
    assert "Nagoya chi trả" in lead
    assert "Chương trình áp dụng cho người điều trị từ tháng 4" in lead
    # The repeated figure and the sentence without a figure are not added.
    assert text.count("50.000") == 1
    assert "gánh nặng" not in text
    assert len(sources) == 1


def test_one_story_answer_ends_with_publication_metadata() -> None:
    # Audit 26/11/2026: answers never said when a story was published or how many sources
    # carried it. The closing sentence comes from snapshot metadata, never from the model.
    from bc02.chat.assistant import Item, compose

    config = load_config()
    row = dict(NAGOYA) | {"independent_sources": 3}
    items = {"s1": Item("s1", "story", "[s1] card", row=row)}
    said = {"text": "Nagoya chi trả 70% chi phí, tối đa 50.000 yên.", "citations": ["s1"]}
    text, _ = compose({"sentences": [said], "contradictions": []}, items, [row], config)
    date = row["published_date"]
    shown = f"{date[8:10]}/{date[5:7]}/{date[:4]}"
    assert text.endswith(f"Tin đăng ngày {shown}, có 3 nguồn độc lập đưa tin. [1]")
    assert "Cần kiểm tra" not in text

    # A date the answer already states is not repeated; a flag the answer omits gets its reason.
    flagged = row | {"flags": ["number"], "flag_reasons": ["Số liệu thiếu thông tin"]}
    items = {"s1": Item("s1", "story", "[s1] card", row=flagged)}
    dated = {"text": f"Ngày {shown}, Nagoya chi trả 70% chi phí.", "citations": ["s1"]}
    text, _ = compose({"sentences": [dated], "contradictions": []}, items, [flagged], config)
    assert text.count(shown) == 1
    assert text.endswith("Có 3 nguồn độc lập đưa tin. Cần kiểm tra: Số liệu thiếu thông tin. [1]")

    # Answers that cite several stories get no closing sentence; the flag turns it off.
    other = dict(FEE_KR)
    items = {"s1": Item("s1", "story", "", row=row), "s2": Item("s2", "story", "", row=other)}
    both = {"sentences": [{"text": "Hai tin.", "citations": ["s1", "s2"]}], "contradictions": []}
    assert "nguồn độc lập" not in compose(both, items, [row, other], config)[0]
    config.pipeline.chatbot.companion.provenance = False
    single = {"sentences": [said], "contradictions": []}
    assert "nguồn độc lập" not in compose(single, {"s1": items["s1"]}, [row], config)[0]


def test_context_is_not_added_when_the_answer_cites_several_stories() -> None:
    from bc02.chat.assistant import Item, compose

    config = load_config()
    first, second = dict(NAGOYA), dict(IVF_KR)
    first["claims"] = [{"field": "summary", "text": "Nhận đơn từ ngày 1/12.", "source_url": "x"}]
    items = {
        "s1": Item("s1", "story", "[s1] card", row=first),
        "s2": Item("s2", "story", "[s2] card", row=second),
    }
    draft = {
        "sentences": [{"text": "Hai nơi có hỗ trợ.", "citations": ["s1", "s2"]}],
        "contradictions": [],
    }
    text, _ = compose(draft, items, [first, second], config)
    assert "Chi tiết khác" not in text


def test_duplicate_copies_of_one_announcement_add_the_provider_name() -> None:
    from bc02.chat.assistant import Item, compose

    config = load_config()
    first, copy = dict(LUNA), dict(LUNA)
    copy["story_id"] = "jp-luna-copy"
    first["claims"] = [
        {
            "field": "summary",
            "text": "ss-consul bắt đầu dịch vụ Night Nanny Luna.",
            "source_url": "x",
        },
        {
            "field": "summary",
            "text": "Dịch vụ từ 22:00 đến 7:00, giá 66.000 yên.",
            "source_url": "x",
        },
    ]
    items = {
        "s1": Item("s1", "story", "[s1] card", row=first),
        "s2": Item("s2", "story", "[s2] card", row=copy),
    }
    draft = {
        "sentences": [
            {"text": "Dịch vụ hoạt động từ 22:00 đến 7:00.", "citations": ["s1", "s2"]},
            {"text": "Giá từ 66.000 yên mỗi đêm.", "citations": ["s1", "s2"]},
        ],
        "contradictions": [],
    }
    text, _ = compose(draft, items, [first, copy], config, model_sentences=2)
    assert "ss-consul bắt đầu dịch vụ Night Nanny Luna. [1]" in text
    assert "Chi tiết khác trong tin" not in text
    assert text.count("66.000") == 1


def test_context_skips_sentences_that_mostly_repeat_the_answer_numbers() -> None:
    from bc02.chat.assistant import Item, compose

    config = load_config()
    row = dict(NAGOYA)
    row["claims"] = [
        {
            "field": "summary",
            "text": "Từ năm 2027, cư trú được nới từ 1 năm xuống 6 tháng.",
            "source_url": "x",
        }
    ]
    items = {"s1": Item("s1", "story", "[s1] card", row=row)}
    draft = {
        "sentences": [
            {"text": "Điều kiện cư trú được nới từ 1 năm xuống 6 tháng.", "citations": ["s1"]}
        ],
        "contradictions": [],
    }
    text, _ = compose(draft, items, [row], config)
    assert "Chi tiết khác" not in text


def test_context_with_only_repeated_figures_is_skipped_even_with_a_name() -> None:
    from bc02.chat.assistant import Item, compose

    config = load_config()
    row = dict(NAGOYA)
    row["claims"] = [
        {"field": "summary", "text": "Hội viên Korail được giảm 40% vé KTX.", "source_url": "x"}
    ]
    items = {"s1": Item("s1", "story", "[s1] card", row=row)}
    draft = {
        "sentences": [{"text": "Thai phụ được giảm 40% giá vé.", "citations": ["s1"]}],
        "contradictions": [],
    }
    text, _ = compose(draft, items, [row], config)
    assert "Chi tiết khác" not in text


def test_flagged_sources_keep_their_flags_without_a_trailing_note() -> None:
    from bc02.chat.assistant import Item, compose

    config = load_config()
    row = dict(NAGOYA, flags=True, flag_reasons=["Số liệu thiếu thông tin"], claims=[])
    items = {"s1": Item("s1", "story", "[s1] card", row=row)}
    draft = {
        "sentences": [{"text": "Nagoya chi trả 70% chi phí.", "citations": ["s1"]}],
        "contradictions": [],
    }
    text, sources = compose(draft, items, [row], config)
    assert "gắn cờ" not in text and "Đã bỏ" not in text
    # The source card still shows why the story needs review.
    assert sources[0]["flags"] == ["Số liệu thiếu thông tin"]


ITALK = story(
    "kr-italk",
    "thai_san",
    "2026-11-23",
    "Hàn Quốc",
    "Italk tích hợp đăng ký trung tâm ở cữ công lập vùng Jeonnam",
    "Italk liên kết thủ tục đăng ký và giảm phí.",
    [],
    "2026-11-22T08:00:00+09:00",
)
ITALK_QUESTION = "Bản tin Jeonnam nói iTalk gộp thủ tục nào ở trung tâm ở cữ công lập?"


def test_a_named_story_outside_the_phrase_scope_stays_searchable() -> None:
    config = load_config()
    rows = [ITALK, FEE_KR]
    scoped, resolved = resolve_context(
        rows, route("o_cu"), ChatContext(), ITALK_QUESTION, config, NOW
    )
    assert set(resolved.domains) == {"o_cu", "thai_san"}
    assert {row["story_id"] for row in scoped} == {"kr-italk", "kr-fee"}
    # Turning the limit off restores the narrow scope.
    config.pipeline.chatbot.named_story_limit = 0
    scoped, resolved = resolve_context(
        rows, route("o_cu"), ChatContext(), ITALK_QUESTION, config, NOW
    )
    assert resolved.domains == ("o_cu",) and [row["story_id"] for row in scoped] == ["kr-fee"]


@pytest.mark.parametrize(
    "question",
    [
        "Trong phạm vi Ở cữ, Italk gộp thủ tục nào?",
        # The scope already publishes the name, so nothing is widened.
        "Tin Italk về trung tâm ở cữ nói gì?",
    ],
)
def test_a_stated_or_matching_scope_is_not_widened(question) -> None:
    config = load_config()
    rows = [ITALK, FEE_KR]
    if "phạm vi" not in question:
        rows.append(dict(ITALK, story_id="kr-italk-o-cu", domain_id="o_cu"))
    _, resolved = resolve_context(rows, route("o_cu"), ChatContext(), question, config, NOW)
    assert resolved.domains == ("o_cu",)


def test_a_common_name_does_not_widen_the_scope() -> None:
    config = load_config()
    config.pipeline.chatbot.named_story_limit = 1
    rows = [ITALK, dict(ITALK, story_id="kr-italk-2"), FEE_KR]
    _, resolved = resolve_context(rows, route("o_cu"), ChatContext(), ITALK_QUESTION, config, NOW)
    assert resolved.domains == ("o_cu",)


def test_a_short_scope_name_after_the_word_scope_is_recognized() -> None:
    config = load_config()
    _, resolved = resolve_context(
        [ITALK, FEE_KR],
        route(),
        ChatContext(),
        "Trong kỳ này, scope Thai sản có bao nhiêu tin?",
        config,
        NOW,
    )
    assert resolved.domains == ("thai_san",)
    # Maternity leave is not the scope.
    _, resolved = resolve_context(
        [ITALK, FEE_KR], route(), ChatContext(), "Chính sách nghỉ thai sản?", config, NOW
    )
    assert resolved.domains == ()


@pytest.mark.parametrize(
    ("question", "matches"),
    [
        ("Đối chiếu mức hai tuần với bình quân cả nước trong cùng bản tin.", True),
        ("So hai mức giá trong cùng một tin.", True),
        ("So sánh tin tuần này với tuần trước.", False),
        ("Trong bản tin tuần này có gì khác tuần trước?", False),
    ],
)
def test_same_story_comparisons_are_not_period_comparisons(question, matches) -> None:
    from bc02.chat.assistant import SAME_STORY
    from bc02.pipeline.insights import plain

    assert bool(SAME_STORY.search(plain(question))) is matches


@pytest.mark.parametrize(
    "commentary",
    [
        "Việc mở rộng được đặt trong bối cảnh yêu cầu từ năm 2025.",
        "Chi phí được mô tả là thuộc nhóm thấp nhất, khoảng 90 triệu.",
        "Nhu cầu điều trị tại khu vực tăng 30% trong năm.",
        "Báo cáo nêu xu hướng bệnh nhân trẻ hơn từ năm 2022.",
    ],
)
def test_context_skips_commentary_and_background(commentary) -> None:
    from bc02.chat.assistant import Item, compose

    config = load_config()
    row = dict(NAGOYA)
    row["claims"] = [
        {"field": "summary", "text": commentary, "source_url": "x"},
        {"field": "summary", "text": "Nhận đơn từ ngày 1/12.", "source_url": "x"},
    ]
    items = {"s1": Item("s1", "story", "[s1] card", row=row)}
    draft = {
        "sentences": [{"text": "Nagoya chi trả 70% chi phí.", "citations": ["s1"]}],
        "contradictions": [],
    }
    text, _ = compose(draft, items, [row], config, model_sentences=1)
    assert commentary not in text
    assert "Nagoya chi trả 70% chi phí. [1] Nhận đơn từ ngày 1/12. [1]" in text


def test_a_superseded_snapshot_does_not_block_the_widening() -> None:
    config = load_config()
    # The older run published the story in o_cu; the newer run of that week no longer does.
    old = dict(
        ITALK,
        domain_id="o_cu",
        run_id="run-old",
        period_at="2026-11-23T00:00:00+07:00",
        current=False,
    )
    newer = dict(FEE_KR, run_id="run-new", period_at="2026-11-24T00:00:00+07:00")
    scoped, resolved = resolve_context(
        [old, ITALK, newer], route("o_cu"), ChatContext(), ITALK_QUESTION, config, NOW
    )
    assert set(resolved.domains) == {"o_cu", "thai_san"}
    assert "kr-italk" in {row["story_id"] for row in scoped}


def test_latin_name_inside_a_japanese_passage_of_the_cited_story_is_a_name() -> None:
    # Live L26 (26/11/2026): the card had no ss-consul; the Japanese passage of the story did.
    from bc02.chat.guard import sentence_problems

    config = load_config()
    settings = config.pipeline.chatbot
    terms = config.pipeline.translation.foreign_terms
    card = "[s1] Tin đã xuất bản\nTiêu đề: Dịch vụ chăm sóc sau sinh ban đêm ra mắt ở Nhật Bản"
    passage = "[c1] Đoạn bài gốc · https://x.invalid · ngôn ngữ ja · thuộc tin s1\nss-consulは開始"
    named = [{"text": "ss-consul ra mắt dịch vụ ban đêm tại nhà.", "citations": ["s1"]}]
    context = {"s1": card, "c1": passage}
    assert sentence_problems(named, context, settings, 0.1, terms) == []
    # A passage of another story, or an English one, does not make the word a name.
    other = {"s1": card, "c1": passage.replace("thuộc tin s1", "thuộc tin s2")}
    assert sentence_problems(named, other, settings, 0.1, terms)
    english = {"s1": card, "c1": passage.replace("ngôn ngữ ja", "ngôn ngữ en")}
    assert sentence_problems(named, english, settings, 0.1, terms)
