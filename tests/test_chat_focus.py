"""Focused search on published synthetic stories, with scripted model calls."""

from datetime import UTC, datetime

import pytest
from chat_golden_fixture import SNAPSHOT, snapshot_row
from test_chat import ScriptedModel, say

from bc02.adapters.clients import FakeEmbeddingClient
from bc02.chat import assistant
from bc02.chat.context import ChatContext
from bc02.chat.intelligence import plan_interaction
from bc02.config import load_config


@pytest.mark.parametrize("phrase", ["so với", "khác gì", "vượt trội ở đâu"])
def test_comparison_phrasing(phrase):
    assert plan_interaction(f"Dịch vụ này {phrase} các nước khác?", focused=True).needs_comparison


DIRECT = {"requested_part": "câu hỏi", "relevance": "direct"}


def story(key, country, text):
    row = snapshot_row(SNAPSHOT["stories"][0])
    return dict(row, story_id=key, title=text, summary=text, country=country, current=False)


def route(**changes):
    return assistant.FocusRoute.model_validate(
        dict(
            intent="article",
            countries=["Nhật Bản"],
            domain_ids=[],
            weeks=[],
            remember=[],
            search_query="cảm biến",
            subject_terms=["cảm biến"],
            open_country_comparison=True,
            time_basis="event",
            standalone_question="",
        )
        | changes
    )


def selected_passages(prompt, *quotes):
    """Scripted selector: return the passages present in the prompt, under their item IDs."""
    items = prompt.split("<items>", 1)[1]
    found = []
    for quote in quotes:
        for entry in items.split("\n\n"):
            if quote in entry:
                found.append(
                    {"item_id": entry.split("]", 1)[0].lstrip("["), "quote": quote, **DIRECT}
                )
    return found


def test_subject_preference_keeps_retrieval_hits():
    rows = [
        story(key, "Mỹ", text)
        for key, text in [
            ("hit", "Nền tảng AI đặt lịch"),
            ("term", "Trí tuệ nhân tạo chấm điểm phôi"),
            ("other", "Khách sạn mở gói lưu trú"),
        ]
    ]
    retrieved = [rows[2], rows[0]]
    ordered = assistant.prefer_subject(retrieved, rows, ["trí tuệ nhân tạo"], "AI", limit=4)
    assert [row["story_id"] for row in ordered] == ["term", "other", "hit"]
    assert assistant.prefer_subject(retrieved, rows, ["không khớp"], "AI", limit=4) == retrieved
    # Matched stories outside the retrieval hits take at most half of the slots.
    limited = assistant.prefer_subject(retrieved, rows, ["trí tuệ nhân tạo"], "AI", limit=2)
    assert [row["story_id"] for row in limited] == ["term", "other"]


def test_subject_terms_do_not_exclude_differently_worded_story(engine):
    # Regression 26/11/2026 (S04): terms that missed the story wording removed every candidate.
    rows = [
        story("ai", "Mỹ", "Phòng khám hỗ trợ sinh sản triển khai nền tảng AI đặt lịch."),
        story("hotel", "Mỹ", "Khách sạn mở gói lưu trú cho mẹ sau sinh."),
    ]
    passage = rows[0]["summary"]

    class Model(ScriptedModel):
        def request(self, prompt, schema, stage, max_output_tokens=None):
            if stage == "chat_relevance":
                self.calls.append((stage, prompt))
                return {"passages": selected_passages(prompt, passage)}
            return super().request(prompt, schema, stage, max_output_tokens)

    config = load_config()
    config.pipeline.chatbot.companion.focused_retrieval = True
    model = Model(
        route=route(
            countries=[],
            subject_terms=["trí tuệ nhân tạo", "học máy"],
            open_country_comparison=False,
            search_query="AI hỗ trợ sinh sản",
        ).model_dump(),
        answers=[say(passage)],
    )
    reply = assistant.ask(
        engine,
        config,
        model,
        FakeEmbeddingClient(),
        "reader",
        "test",
        "Gần đây có công nghệ AI nào mới được triển khai trong hỗ trợ sinh sản?",
        demo=True,
        reader_rows=rows,
    )
    assert passage in reply.text
    assert "Khách sạn" not in reply.text
    assert [source["title"] for source in reply.sources] == [rows[0]["title"]]


def test_follow_up_screens_with_standalone_question(engine):
    # Regression 26/11/2026 (S12): "Ai được hưởng?" took the eligibility of another programme.
    jinju = story("jinju", "Hàn Quốc", "Jinju hỗ trợ các cặp vợ chồng hiếm muộn sống ở Jinju.")
    seoul = story("seoul", "Hàn Quốc", "Seoul tuyển 50 cặp đã nhận hỗ trợ IVF ít nhất một lần.")
    rows = [jinju, seoul]

    class Model(ScriptedModel):
        def request(self, prompt, schema, stage, max_output_tokens=None):
            if stage == "chat_relevance":
                self.calls.append((stage, prompt))
                asked = prompt.split("<question>", 1)[1].split("</question>", 1)[0]
                chosen = jinju if "Jinju" in asked else seoul
                return {"passages": selected_passages(prompt, chosen["summary"])}
            return super().request(prompt, schema, stage, max_output_tokens)

    config = load_config()
    config.pipeline.chatbot.companion.focused_retrieval = True
    model = Model(
        route=route(
            countries=[],
            subject_terms=[],
            open_country_comparison=False,
            search_query="Jinju đối tượng hỗ trợ hiếm muộn",
            standalone_question="Ai được hưởng cơ chế một cửa hỗ trợ hiếm muộn của Jinju?",
        ).model_dump(),
        answers=[
            lambda ids: {
                "sentences": [{"text": jinju["summary"], "citations": [ids[0]]}],
                "missing_information": False,
                "contradictions": [],
            }
        ],
    )
    reply = assistant.ask(
        engine,
        config,
        model,
        FakeEmbeddingClient(),
        "reader",
        "test",
        "Ai được hưởng?",
        demo=True,
        turns=[
            ("user", "Cơ chế một cửa của Jinju gom bao nhiêu chương trình hỗ trợ hiếm muộn?"),
            ("assistant", "Jinju gom 5 chương trình."),
        ],
        reader_rows=rows,
    )
    assert [source["title"] for source in reply.sources] == [jinju["title"]]
    answer_prompt = next(prompt for stage, prompt in model.calls if stage == "chat_answer")
    assert "Jinju?" in answer_prompt.split("</question>", 1)[0]


def test_focus_writer_rules_apply_to_article_answers_only():
    config = load_config()
    config.pipeline.chatbot.companion.focused_retrieval = True
    items = [assistant.Item("s1", "story", "[s1] Tin")]
    focused = assistant.answer_prompt("Câu hỏi", items, config, [], "", "", [], focused=True)
    other = assistant.answer_prompt("Câu hỏi", items, config, [], "", "", [])
    assert "Explain only what addresses" in focused
    assert "Explain only what addresses" not in other
    assert "For an overview or yes/no question" in other


def test_open_comparison_and_event_time():
    rows = [story("a", "Nhật Bản", "Cảm biến"), story("b", "Hàn Quốc", "Cảm biến")]
    config = load_config()
    for wording in ["mới nhất", "gần đây", "mới ra mắt"]:
        selected, _ = assistant.resolve_context(
            rows,
            route(),
            ChatContext(),
            f"Cảm biến {wording} ở Nhật so với các nước khác?",
            config,
            datetime(2026, 11, 26, tzinfo=UTC),
        )
        assert {row["story_id"] for row in selected} == {"a", "b"}
    selected, _ = assistant.resolve_context(
        rows,
        route(time_basis="publication", open_country_comparison=False),
        ChatContext(),
        "Cập nhật mới nhất ở Nhật",
        config,
        datetime(2026, 11, 26, tzinfo=UTC),
    )
    assert selected == []


def test_screen_rejects_unknown_id_and_invented_passage():
    items = [assistant.Item("s1", "story", "Chế độ bảo hiểm mới.")]

    def call(*args):
        return {
            "passages": [
                {"item_id": "s1", "quote": "Không có trong tin", **DIRECT},
                {"item_id": "s9", "quote": "Chế độ bảo hiểm mới.", **DIRECT},
            ]
        }

    assert assistant.direct_evidence(call, "Điều kiện hưởng?", items) == []


def test_missing_lookup_preserves_verified_ids():
    rows = [story("a", "Nhật Bản", "Cảm biến"), story("b", "Hàn Quốc", "Thử nghiệm cảm biến")]
    item = assistant.Item("s5", "story", "Cảm biến", row=rows[0])
    updated = assistant.missing_story_items(
        rows, {"s5": item}, ["thử nghiệm"], [{"citations": ["s5"]}], load_config()
    )
    assert updated["s5"] is item
    assert [entry.row["story_id"] for key, entry in updated.items() if key != "s5"] == ["b"]
    assert not assistant.missing_story_items(
        rows[:1], {"s5": item}, ["thử nghiệm"], [], load_config()
    )


@pytest.mark.parametrize("has_evidence", [False, True])
def test_index_pending_stays_on_subject(engine, has_evidence):
    question = "Nhật Bản đang có công nghệ gì mới nhất so với các nước khác?"
    rows = [story("hotel", "Nhật Bản", "Giá phòng và phí giữ trẻ tại khách sạn.")]
    if has_evidence:
        rows.append(story("sensor", "Nhật Bản", "Cảm biến theo dõi nhiệt độ."))

    class Model(ScriptedModel):
        def request(self, prompt, schema, stage, max_output_tokens=None):
            if stage == "chat_relevance":
                self.calls.append((stage, prompt))
                return {"passages": selected_passages(prompt, "Cảm biến theo dõi nhiệt độ.")}
            return super().request(prompt, schema, stage, max_output_tokens)

    config = load_config()
    config.pipeline.chatbot.companion.focused_retrieval = True
    model = Model(route=route().model_dump(), answers=[say("Cảm biến theo dõi nhiệt độ.")])
    reply = assistant.ask(
        engine,
        config,
        model,
        FakeEmbeddingClient(),
        "reader",
        "test",
        question,
        demo=True,
        reader_rows=rows,
    )
    assert len(model.calls) <= config.pipeline.chatbot.max_calls_per_answer
    assert "khách sạn" not in reply.text
    if has_evidence:
        assert reply.status == "index_pending"
        assert "Cảm biến" in reply.text and reply.sources
    else:
        # No lexical match while indexing: nothing reaches the writer and no source is cited.
        assert reply.status == "index_pending" and not reply.sources
        assert model.stages() == ["chat_route"]


def test_screen_limits_writer_to_selected_evidence():
    item = assistant.Item("s1", "story", "[s1] Nhật Bản\nCảm biến mới. Giá phòng tăng.")

    def screen(*args):
        return {"passages": [{"item_id": "s1", "quote": "Cảm biến mới.", **DIRECT}]}

    selected = assistant.direct_evidence(screen, "Thiết bị nào mới?", [item])
    assert [entry.text for entry in selected] == ["[s1] Nhật Bản\nCảm biến mới."]


def test_screen_keeps_only_passages_labelled_direct():
    # Terminal 26/11/2026 (round 2, S01): the price of a night nanny service was accepted as
    # evidence for a question about new technology in Japan.
    item = assistant.Item(
        "s1", "story", "[s1] Nhật Bản\nGiá từ 66.000 yên/đêm. Cảm biến theo dõi giấc ngủ."
    )

    def screen(*args):
        return {
            "passages": [
                {
                    "item_id": "s1",
                    "quote": "Giá từ 66.000 yên/đêm.",
                    "requested_part": "công nghệ",
                    "relevance": "off_topic",
                },
                {
                    "item_id": "s1",
                    "quote": "Cảm biến theo dõi giấc ngủ.",
                    "requested_part": "công nghệ",
                    "relevance": "direct",
                },
            ]
        }

    kept = assistant.direct_evidence(screen, "Nhật Bản có công nghệ gì mới?", [item])
    assert [entry.text for entry in kept] == ["[s1] Nhật Bản\nCảm biến theo dõi giấc ngủ."]
    assert not assistant.direct_evidence(
        lambda *args: {"passages": [screen()["passages"][0]]}, "Công nghệ?", [item]
    )


def related(item_id, quote):
    return {
        "item_id": item_id,
        "quote": quote,
        "requested_part": "công nghệ",
        "relevance": "related",
    }


def test_screen_marks_related_passages_as_indirect():
    item = assistant.Item("s1", "story", "[s1] Nhật Bản\nKhoảng 1/8 trẻ sinh nhờ IVF.")
    kept = assistant.direct_evidence(
        lambda *args: {"passages": [related("s1", "Khoảng 1/8 trẻ sinh nhờ IVF.")]},
        "Nhật Bản có công nghệ gì mới?",
        [item],
    )
    assert kept[0].indirect
    assert kept[0].text == f"[s1] Nhật Bản\n{assistant.RELATED_MARK}Khoảng 1/8 trẻ sinh nhờ IVF."


def test_overclaim_from_related_evidence_is_rejected_unless_negated():
    items = {
        "s1": assistant.Item("s1", "story", "x", indirect=True),
        "s2": assistant.Item("s2", "story", "y"),
    }
    sentences = [
        {"text": "Nhật Bản vượt trội về IVF.", "citations": ["s1"]},
        {"text": "Tỷ lệ này không chứng minh Nhật Bản vượt trội.", "citations": ["s1"]},
        {"text": "Công ty gọi đây là thiết bị mới nhất.", "citations": ["s2"]},
    ]
    assert [index for index, _ in assistant.overclaim_problems(sentences, items)] == [0]


@pytest.mark.parametrize("has_related", [False, True])
def test_limited_answer_from_related_evidence(engine, has_related):
    # focus-v9: without direct evidence the answer explains related findings and its limits;
    # services stay off topic for a technology question.
    usage = "Khoảng 1/8 trẻ sinh năm 2024 ở Nhật Bản là nhờ IVF."
    rows = [story("hotel", "Nhật Bản", "Khách sạn mở gói chăm sóc sau sinh.")]
    if has_related:
        rows.append(story("ivf", "Nhật Bản", usage))

    class Model(ScriptedModel):
        def request(self, prompt, schema, stage, max_output_tokens=None):
            if stage == "chat_relevance":
                self.calls.append((stage, prompt))
                found = (
                    []
                    if usage not in prompt
                    else [
                        {**entry, "relevance": "related"}
                        for entry in selected_passages(prompt, usage)
                    ]
                )
                return {"passages": found}
            return super().request(prompt, schema, stage, max_output_tokens)

    config = load_config()
    config.pipeline.chatbot.companion.focused_retrieval = True
    config.pipeline.chatbot.companion.brief_layout = False
    sentence = (
        "Khoảng 1/8 trẻ sinh năm 2024 ở Nhật Bản là nhờ IVF, cho thấy mức sử dụng "
        "chứ không chứng minh ưu thế công nghệ."
    )
    model = Model(
        route=route(subject_terms=[], search_query="IVF trẻ sinh khách sạn").model_dump(),
        answers=[say(sentence)],
    )
    reply = assistant.ask(
        engine,
        config,
        model,
        FakeEmbeddingClient(),
        "reader",
        "test",
        "Nhật Bản đang có công nghệ gì mới nhất so với các nước khác?",
        demo=True,
        reader_rows=rows,
    )
    assert "Khách sạn" not in reply.text
    if not has_related:
        assert reply.status in {"insufficient_evidence", "index_pending"} and not reply.sources
        return
    assert reply.status in {"ok", "index_pending"}
    assert "1/8" in reply.text and "**Điều chưa xác minh được:**" in reply.text
    writer = next(prompt for stage, prompt in model.calls if stage == "chat_answer")
    assert "No item directly establishes" in writer
    assert assistant.RELATED_MARK in writer


def test_figure_follow_up_looks_up_the_standalone_question(engine, monkeypatch):
    # Terminal 26/11/2026 (focus-v6, S12): a figure-intent follow-up looked up "Ai được hưởng?"
    # alone and answered about another country.
    asked = []

    def lookup(rows, config, query, **kwargs):
        asked.append(query)
        return [], []

    monkeypatch.setattr(assistant, "fact_lookup", lookup)
    config = load_config()
    config.pipeline.chatbot.companion.focused_retrieval = True
    model = ScriptedModel(
        route=route(
            intent="facts",
            countries=[],
            subject_terms=[],
            open_country_comparison=False,
            standalone_question="Ai được hưởng cơ chế một cửa hỗ trợ hiếm muộn của Jinju?",
        ).model_dump()
    )
    assistant.ask(
        engine,
        config,
        model,
        FakeEmbeddingClient(),
        "reader",
        "test",
        "Ai được hưởng?",
        demo=True,
        turns=[
            ("user", "Cơ chế một cửa của Jinju gom bao nhiêu chương trình?"),
            ("assistant", "5."),
        ],
        reader_rows=[story("jinju", "Hàn Quốc", "Jinju gom 5 chương trình hỗ trợ hiếm muộn.")],
    )
    assert asked and "Jinju" in asked[0]


def test_screen_rejects_passage_copied_from_metadata_header():
    # Terminal 26/11/2026 (S14): a quote of the item header (country, week, date) passed as
    # evidence and the answer described only scope and publication date.
    header = "[s1] Tin đã xuất bản · Chăm sóc sau sinh · Tuần 23/11 · Nhật Bản · ngày đăng 05/11"
    item = assistant.Item("s1", "story", f"{header}\nTiêu đề: Dịch vụ trông trẻ ban đêm.")

    def screen(*args):
        return {"passages": [{"item_id": "s1", "quote": "Nhật Bản · ngày đăng 05/11", **DIRECT}]}

    assert assistant.direct_evidence(screen, "Có robot nào mới ra mắt không?", [item]) == []


def test_screen_keeps_verbatim_passages_of_built_chunk_and_fact_items():
    # Chunks keep the original article text; a Vietnamese subject word cannot match it.
    from bc02.db.models import RagChunk

    quote = "人工知能を使った胚の評価を導入した。"
    chunk = RagChunk(
        story_id="a",
        article_id="x",
        url="https://a.example.invalid/1",
        language="ja",
        heading="技術",
        text=quote,
    )
    fact = "Chủ đề AI: 3 mốc tin riêng biệt"
    items = assistant.context_items([fact], [], [chunk], load_config())
    assert [item.kind for item in items] == ["fact", "chunk"]

    def screen(*args):
        return {
            "passages": [
                {"item_id": "c1", "quote": quote, **DIRECT},
                {"item_id": "f1", "quote": fact, **DIRECT},
                {"item_id": "c1", "quote": "ngôn ngữ ja", **DIRECT},
            ]
        }

    kept = assistant.direct_evidence(screen, "Công nghệ trí tuệ nhân tạo nào mới?", items)
    assert [item.id for item in kept] == ["f1", "c1"]
    assert "ngôn ngữ ja\n" + quote in kept[1].text and kept[1].text.count("ngôn ngữ ja") == 1


def test_digest_detects_content_changes_and_ignores_row_order():
    from scripts.chat_terminal import snapshot_digest

    rows = [{"story": "a", "summary": "before"}, {"story": "b"}]
    assert snapshot_digest(rows) == snapshot_digest(list(reversed(rows)))
    assert snapshot_digest(rows) != snapshot_digest([{**rows[0], "summary": "after"}, rows[1]])


@pytest.mark.parametrize("answers_gap", [False, True])
def test_coverage_retrieves_missing_story_and_keeps_checked_sentence(engine, answers_gap):
    rows = [
        story("first", "Nhật Bản", "Cảm biến dùng để theo dõi nhiệt độ."),
        story("second", "Nhật Bản", "Cảm biến được thử nghiệm tại bệnh viện."),
    ]

    class Model(ScriptedModel):
        def request(self, prompt, schema, stage, max_output_tokens=None):
            if stage == "chat_relevance":
                self.calls.append((stage, prompt))
                key, row = ("r1", rows[1]) if "[r1]" in prompt else ("s1", rows[0])
                return {"passages": [{"item_id": key, "quote": row["summary"], **DIRECT}]}
            result = super().request(prompt, schema, stage, max_output_tokens)
            if stage == "chat_verification" and self.stages().count(stage) == 1:
                result["missing_parts"] = ["Cảm biến được thử nghiệm ở đâu?"]
            return result

    config = load_config()
    config.pipeline.chatbot.companion.focused_retrieval = True
    config.pipeline.chatbot.story_top_k = 1
    config.pipeline.chatbot.companion.brief_layout = False
    model = Model(
        route=route(search_query="theo dõi nhiệt độ", open_country_comparison=False).model_dump(),
        answers=[
            say(rows[0]["summary"]),
            lambda ids: {
                "sentences": [{"text": rows[1]["summary"], "citations": ["r1"]}]
                if answers_gap
                else [],
                "missing_information": False,
                "contradictions": [],
            },
        ],
    )
    reply = assistant.ask(
        engine,
        config,
        model,
        FakeEmbeddingClient(),
        "reader",
        "test",
        "Cảm biến theo dõi gì và thử nghiệm ở đâu?",
        demo=True,
        reader_rows=rows,
    )
    assert model.stages().count("chat_relevance") == 2
    assert len(model.calls) <= config.pipeline.chatbot.max_calls_per_answer
    assert rows[0]["summary"] in reply.text
    assert (rows[1]["summary"] in reply.text) == answers_gap
    assert len(reply.sources) == (2 if answers_gap else 1)
    if not answers_gap:
        assert assistant.MISSING_PART_NOTE in reply.text
