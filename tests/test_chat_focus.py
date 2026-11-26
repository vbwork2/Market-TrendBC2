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
        )
        | changes
    )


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
                {"item_id": "s1", "quote": "Không có trong tin"},
                {"item_id": "s9", "quote": "Chế độ bảo hiểm mới."},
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
                assert "Giá phòng" not in prompt
                self.calls.append((stage, prompt))
                return {"passages": [{"item_id": "s1", "quote": "Cảm biến theo dõi nhiệt độ."}]}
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
        assert reply.status == "insufficient_evidence" and not reply.sources
        assert model.stages() == ["chat_route"]


def test_screen_limits_writer_to_selected_evidence():
    item = assistant.Item("s1", "story", "[s1] Nhật Bản\nCảm biến mới. Giá phòng tăng.")

    def screen(*args):
        return {
            "passages": [
                {"item_id": "s1", "quote": "Cảm biến mới."},
                {"item_id": "s1", "quote": "Giá phòng tăng."},
            ]
        }

    selected = assistant.direct_evidence(screen, "Thiết bị nào mới?", [item], ["cảm biến"])
    assert [entry.text for entry in selected] == ["[s1] Nhật Bản\nCảm biến mới."]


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
                return {"passages": [{"item_id": key, "quote": row["summary"]}]}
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
