"""Compound questions split into requested parts with evidence for each part (TODO 7.1 A)."""

import json
import re

import pytest
from chat_golden_fixture import PARAPHRASES
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_chat import say
from test_chat_agent import ScriptedAgent
from test_chat_golden import CASES, ask_golden, corpus  # noqa: F401

from bc02.adapters.clients import MISSING
from bc02.chat.assistant import scoped_answer
from bc02.chat.context import ChatContext
from bc02.chat.plan import (
    PlanPart,
    answer_sections,
    checked_parts,
    code_plan,
    interleave,
    part_records,
    part_states,
    part_table,
    plan_text,
    with_parts,
)
from bc02.chat.tools import MISSING_CELL, Found, Record
from bc02.db.models import ChatMessage

COMPOUND = (
    "Tuần 09/11/2026, phạm vi Ở cữ có bao nhiêu tin và bao nhiêu tin theo quốc gia? "
    "Cho biết giá gói 14 ngày Lá Cọ trong kỳ đó."
)
QUESTIONS = {case["id"]: case["input"]["question"] for case in CASES}


def part(**fields) -> PlanPart:
    values = {
        "label": "Giá gói",
        "kind": "fact",
        "required": True,
        "domain_ids": [],
        "weeks": [],
        "countries": [],
        "entities": [],
        "format": "text",
    }
    return PlanPart(**(values | fields))


def tagged(*texts: str, parts=("p1", "p2")):
    """An answer whose sentences say which plan parts they answer."""

    def answer(ids):
        result = say(*texts)(ids)
        for sentence in result["sentences"]:
            sentence["part_ids"] = list(parts)
        return {**result, "part_status": []}

    return answer


def ask_logged(engine, *args, **kwargs):
    """Ask once and return the reply with the single answer log it wrote."""
    with Session(engine) as session:
        before = set(session.scalars(select(ChatMessage.id)))
    reply = ask_golden(engine, *args, **kwargs)
    with Session(engine) as session:
        (log,) = session.scalars(select(ChatMessage).where(ChatMessage.id.not_in(before)))
    return reply, log


class PartCheckingAgent(ScriptedAgent):
    def request(self, prompt, schema, stage, max_output_tokens=None):
        result = super().request(prompt, schema, stage, max_output_tokens)
        if "<plan>" not in prompt:
            return result
        active = {
            part["id"] for part in json.loads(prompt.split("<plan>", 1)[1].split("</plan>", 1)[0])
        }
        if stage == "chat_answer" and "part_status" in schema.model_fields:
            result["sentences"] = [
                sentence
                for sentence in result["sentences"]
                if set(sentence.get("part_ids", [])) <= active
            ]
        if stage == "chat_verification" and "parts" in schema.model_fields:
            sentences = json.loads(prompt.split("<sentences>", 1)[1].split("</sentences>", 1)[0])
            supported = {item["index"] for item in result["checks"] if item["supported"]}
            covered = {
                key
                for sentence in sentences
                if sentence["index"] in supported
                for key in sentence.get("part_ids", [])
            }
            result["parts"] = [
                {"part_id": key, "status": "covered", "gap": ""} for key in sorted(active & covered)
            ]
        return result


def kinds(question: str, corpus) -> list[str]:  # noqa: F811
    return [item.kind for item in code_plan(question, corpus)]


def test_code_plan_splits_separate_requests_only(corpus):  # noqa: F811
    assert kinds(COMPOUND, corpus) == ["count", "fact"]
    # A count with its breakdown by country is one published count line.
    assert kinds(QUESTIONS["H05"], corpus) == ["count"]
    # A topic name containing "và" stays whole, and "có thể kết luận" asks for a check.
    assert kinds(QUESTIONS["R01"], corpus) == ["count", "verify"]
    assert kinds(QUESTIONS["E04"], corpus) == []
    table = code_plan(QUESTIONS["M02"], corpus)
    assert [item.kind for item in table] == ["compare"] and table[0].format == "table"
    assert table[0].countries == ["Hàn Quốc", "Nhật Bản", "Việt Nam"]
    assert len(code_plan(QUESTIONS["M01"], corpus)) <= corpus.config.pipeline.chatbot.plan.max_parts


def test_checked_parts_keep_published_filters_and_mask_text(corpus):  # noqa: F811
    parts = checked_parts(
        [
            part(
                label="Giá  gói, gửi a@example.invalid",
                domain_ids=["o_cu", "bogus"],
                weeks=["2026-11-09", "2026-12-07"],
                countries=["Hàn Quốc", "Atlantis"],
                entities=["Lá Cọ", " ", *(f"E{index}" for index in range(10))],
            ),
            *(part() for _ in range(6)),
        ],
        corpus,
        "Giá gói",
    )
    assert len(parts) == corpus.config.pipeline.chatbot.plan.max_parts
    first = parts[0]
    assert first.label == "Giá gói, gửi [email]"
    assert first.domain_ids == ["o_cu"] and first.weeks == ["2026-11-09"]
    assert first.countries == ["Hàn Quốc"]
    assert first.entities[0] == "Lá Cọ" and len(first.entities) <= 6
    assert plan_text([]) == "" and '"id": "p2"' in plan_text(parts)


def test_part_records_read_each_part_with_its_tool(corpus):  # noqa: F811
    context = ChatContext(domains=("o_cu",), weeks=("2026-11-09",))
    count, fact = code_plan(COMPOUND, corpus)
    lines = [record.data for record in part_records(corpus, count, context)]
    assert len(lines) == 1 and "2 tin đã xuất bản" in lines[0]
    values = {record.data["value"] for record in part_records(corpus, fact, context)}
    assert {"3.800.000", "18.000.000"} <= values
    # A filter the snapshot cannot satisfy leaves the part empty instead of failing.
    assert part_records(corpus, part(domain_ids=["bogus"]), ChatContext(domains=("bogus",))) == []


def test_interleave_alternates_parts_without_duplicates():
    first, second, third, fourth = (Record(text) for text in "abcd")
    assert interleave([[first, second, third], [fourth, first]]) == [first, fourth, second, third]
    # Part records come after the unplanned evidence, so they never displace it.
    assert with_parts([third], [[first, third], [fourth]]) == [third, first, fourth]


def test_agent_plan_prefetches_every_part_without_extra_requests(
    engine,
    monkeypatch,
    corpus,  # noqa: F811
):
    def ask(plan_enabled):
        model = PartCheckingAgent([], answers=[tagged("Có 2 tin đã xuất bản.")])
        reply, log = ask_logged(
            engine, monkeypatch, corpus, model, COMPOUND, plan_enabled=plan_enabled
        )
        return model, reply, log

    model, reply, log = ask(True)
    first = model.messages[0][0]["content"]
    assert "<plan>" in first and '"kind_label"' in first
    assert "3.800.000" in first and "18.000.000" in first
    assert "<plan>" in dict(model.calls)["chat_answer"]
    assert "<plan>" in dict(model.calls)["chat_verification"]
    assert log.payload["stages"] == ["chat_agent_tools", "chat_answer", "chat_verification"]
    assert log.payload["plan_parts"] == 2 and log.payload["plan_source"] == "code"
    assert log.prompt_version.endswith("+plan-v6.1") and reply.status == "ok"

    model, _, log = ask(False)
    assert "<plan>" not in model.messages[0][0]["content"]
    assert "plan_parts" not in log.payload and "+plan" not in log.prompt_version


def test_agent_single_part_question_keeps_the_previous_flow(
    engine,
    monkeypatch,
    corpus,  # noqa: F811
):
    model = ScriptedAgent([], answers=[say("Thử nghiệm Aoba tiếp nhận 24 hộ.")])
    _, log = ask_logged(engine, monkeypatch, corpus, model, QUESTIONS["E04"], plan_enabled=True)
    assert log.payload["plan_parts"] == 0 and "plan_source" not in log.payload
    assert "<plan>" not in str(model.messages) + str(model.calls)


def test_router_uses_checked_router_parts_in_the_same_request(
    engine,
    monkeypatch,
    corpus,  # noqa: F811
):
    parts = [
        {
            "label": "Số tin Ở cữ tuần này",
            "kind": "count",
            "required": True,
            "domain_ids": ["o_cu", "bogus"],
            "weeks": ["2026-11-09"],
            "countries": [],
            "entities": [],
            "format": "text",
        },
        {
            "label": "Giá gói 14 ngày Lá Cọ",
            "kind": "fact",
            "required": True,
            "domain_ids": [],
            "weeks": ["2026-11-09"],
            "countries": ["Atlantis"],
            "entities": ["Lá Cọ"],
            "format": "table",
        },
    ]
    model = PartCheckingAgent(
        [],
        route={"intent": "facts", "weeks": ["2026-11-09"], "parts": parts},
        answers=[tagged("Có 2 tin đã xuất bản.")],
    )
    _, log = ask_logged(
        engine, monkeypatch, corpus, model, COMPOUND, agent_enabled=False, plan_enabled=True
    )
    calls = dict(model.calls)
    assert "parts: when the question asks" in calls["chat_route"]
    plan = calls["chat_answer"].split("<plan>", 1)[1].split("</plan>", 1)[0]
    assert "Lá Cọ" in plan and "bogus" not in plan and "Atlantis" not in plan
    assert "18.000.000" in calls["chat_answer"]
    assert log.payload["plan_parts"] == 2 and log.payload["plan_source"] == "llm"
    assert log.payload["stages"] == ["chat_route", "chat_answer", "chat_verification"]


def test_router_route_has_no_parts_for_a_single_request_or_when_disabled(
    engine,
    monkeypatch,
    corpus,  # noqa: F811
):
    for question, enabled in ((QUESTIONS["E04"], True), (COMPOUND, False)):
        model = ScriptedAgent([], answers=[say("Có 2 tin đã xuất bản.")])
        ask_golden(
            engine, monkeypatch, corpus, model, question, agent_enabled=False, plan_enabled=enabled
        )
        calls = dict(model.calls)
        assert "parts: when the question asks" not in calls["chat_route"]
        assert "<plan>" not in str(model.calls)


def test_answer_schema_limits_part_ids_to_the_plan():
    schema = scoped_answer(["t1"], ["p1", "p2"])
    sentence = {"text": "Có 2 tin.", "citations": ["t1"], "part_ids": ["p1"]}
    answer = {"sentences": [sentence], "missing_information": False, "contradictions": []}
    report = {"part_id": "p2", "status": "no_data", "gap": ""}
    assert schema.model_validate(answer | {"part_status": [report]})
    for bad in (
        answer | {"sentences": [sentence | {"part_ids": ["p3"]}], "part_status": []},
        answer | {"part_status": [report | {"part_id": "p9"}]},
    ):
        with pytest.raises(ValueError):
            schema.model_validate(bad)
    assert (
        "part_ids"
        not in scoped_answer(["t1"]).model_json_schema()["$defs"]["Sentence"]["properties"]
    )


def test_part_states_follow_the_code_rule():
    parts = [part(label="Số tin"), part(label="Giá gói"), part(label="Bảng giá", format="table")]
    empty = Found()
    empty.empty_reason = {"code": "no_snapshot_for_week", "text": "Chưa có kỳ đã xuất bản."}
    sentences = [{"text": "Có 2 tin.", "citations": ["t1"], "part_ids": ["p1"]}]
    # The writer may lower a status but never mark an unanswered part as covered.
    verifier = {"p1": ("no_data", "giá 3.800.000 tuần 09/11")}
    groups = [Found(), empty, Found()]
    writer = {"p2": ("covered", "")}
    states = part_states(parts, groups, sentences, writer, verifier, ["p3"], "09/11")
    assert [(state.status, state.gap) for state in states] == [
        ("partial", "giá tuần 09/11"),
        ("no_data", "Chưa có kỳ đã xuất bản."),
        ("covered", ""),
    ]
    sections = answer_sections(sentences, [], states, {})
    text = " ".join(f"{section.label}|{section.note}" for section in sections)
    # A partial status reported by the model is logged, not shown.
    assert "Số tin| " in f"{text} " and "Chưa đủ bằng chứng" not in text
    assert f"Giá gói|{MISSING}, chưa có kỳ đã xuất bản. Cần kiểm tra." in text


@pytest.mark.parametrize(
    ("no_match", "shared_citation"),
    [(False, False), (True, False), (False, True)],
    ids=["with_records", "no_match", "shared_citation"],
)
def test_untagged_sentences_answer_parts_by_citation_or_verifier(no_match, shared_citation):
    parts = [part(label="Số tin"), part(label="Giá gói"), part(label="Kết luận")]
    conclusion = Found([Record("Chưa đủ căn cứ xếp giá.")] if not no_match else [])
    if no_match:
        conclusion.empty_reason = {
            "code": "no_match",
            "text": "Không có bản ghi đã xuất bản khớp yêu cầu.",
        }
    groups = [Found(), Found(), conclusion]
    sentences = [
        {"text": "Có 2 tin.", "citations": ["t1"], "part_ids": []},
        {"text": "Câu dẫn thứ hai.", "citations": ["t9"], "part_ids": []},
        {"text": "Giá 3.800.000 KRW.", "citations": ["t2"], "part_ids": []},
    ]
    # A citation can place a sentence, but only coverage review can confirm the part.
    evidence = {"p1": {"t1"}, "p2": {"t2"}, "p3": {"t1"} if shared_citation else set()}
    states = part_states(parts, groups, sentences, {}, {"p3": ("covered", "")}, [], "", evidence)
    assert [state.status for state in states] == ["partial", "partial", "covered"]
    states = part_states(
        parts, groups, sentences, {}, dict.fromkeys(evidence, ("covered", "")), [], "", evidence
    )
    assert [state.status for state in states] == ["covered", "covered", "covered"]
    assert not any(section.note for section in answer_sections(sentences, [], states, {}, evidence))
    review = {"p3": ("no_data", "")} if shared_citation else {}
    states = part_states(
        parts, groups, sentences, {"p3": ("covered", "")}, review, [], "", evidence
    )
    assert [state.status for state in states] == [
        "partial",
        "partial",
        "partial" if shared_citation else "no_data",
    ]
    # The first two untagged sentences stay as the direct answer; the price moves to p2.
    sections = answer_sections(sentences, [], states, {}, evidence)
    assert [item["text"] for item in sections[0].sentences] == ["Có 2 tin.", "Câu dẫn thứ hai."]
    placed = {section.label: section for section in sections if section.label}
    assert [item["text"] for item in placed["Giá gói"].sentences] == ["Giá 3.800.000 KRW."]
    assert placed["Số tin"].note == "Câu trả lời chưa nêu phần này. Cần kiểm tra."
    assert placed["Kết luận"].note == "Câu trả lời chưa nêu phần này. Cần kiểm tra."
    assert [state.empty for state in states] == [False, False, False]


def test_decimal_comma_does_not_split_a_clause(corpus):  # noqa: F811
    question = "Việt Nam 18 triệu còn Hàn Quốc 3,8 triệu, có thể kết luận nơi nào đắt hơn không?"
    labels = [item.label for item in code_plan(question, corpus)]
    assert any("3,8 triệu" in label for label in labels)
    assert not any("3, 8" in label for label in labels)


def test_part_table_marks_missing_cells_and_keeps_units():
    records = [
        Record(
            {
                "entity": "Lá Cọ",
                "country": "Hàn Quốc",
                "value": "3.800.000",
                "unit": "KRW",
                "week": "2026-11-09",
            }
        ),
        Record({"entity": "Lá Cọ", "country": "Nhật Bản", "value": MISSING_CELL}),
    ]
    header, rows = part_table(part(kind="compare", format="table"), records)
    assert header[:5] == ("Thực thể", "Quốc gia", "Loại", "Giá trị", "Đơn vị")
    first, second = (cells for cells, _ in rows)
    assert first[3:6] == ["3.800.000", "KRW", "09/11/2026 – 15/11/2026"]
    assert second[2:] == [MISSING_CELL] * 5
    assert part_table(part(kind="compare"), records) == ((), [])


def test_router_names_a_missing_part_with_its_tool_reason(engine, monkeypatch, corpus):  # noqa: F811
    question = COMPOUND.replace("Cho biết giá gói 14 ngày Lá Cọ", "Cho biết số giường của Lá Cọ")
    model = PartCheckingAgent([], answers=[tagged("Có 2 tin đã xuất bản.", parts=("p1",))])
    reply, log = ask_logged(
        engine, monkeypatch, corpus, model, question, agent_enabled=False, plan_enabled=True
    )
    assert "**Cho biết số giường của Lá Cọ trong kỳ đó**: " in reply.text
    assert (
        f"{MISSING}, kỳ đã xuất bản không có bản ghi khớp loại số liệu được hỏi. Cần kiểm tra."
        in reply.text
    )
    assert "Còn phần chưa đủ bằng chứng" not in reply.text
    assert [item["status"] for item in log.payload["part_status"]] == ["covered", "no_data"]
    assert log.payload["incomplete_part_count"] == 1 and log.payload["covered_part_count"] == 1
    # The repair is told which part is missing, by ID.
    assert (
        "part p2 is no_data"
        in [prompt for stage, prompt in model.calls if stage == "chat_answer"][-1]
    )


def test_router_builds_the_requested_table_from_part_records(engine, monkeypatch, corpus):  # noqa: F811
    question = "Tuần 09/11/2026, phạm vi Ở cữ có bao nhiêu tin? Lập bảng giá gói 14 ngày Lá Cọ."
    model = PartCheckingAgent([], answers=[tagged("Có 2 tin đã xuất bản.", parts=("p1",))])
    reply, log = ask_logged(
        engine, monkeypatch, corpus, model, question, agent_enabled=False, plan_enabled=True
    )
    assert "| Thực thể | Quốc gia | Loại | Giá trị | Đơn vị | Kỳ | Áp dụng | Nguồn |" in reply.text
    row = next(line for line in reply.text.splitlines() if "3.800.000" in line)
    number = int(re.search(r"\[(\d+)\] \|$", row)[1])
    assert reply.sources[number - 1]["links"] == [
        "https://kr-provider.example.invalid/leaf-price-09"
    ]
    assert "18.000.000" in reply.text and "VND" in reply.text
    assert [item["status"] for item in log.payload["part_status"]] == ["covered", "covered"]


def test_agent_skips_calls_already_read_with_the_same_arguments(engine, monkeypatch, corpus):  # noqa: F811
    prefetched = {
        "scope": "o_cu",
        "country": None,
        "week": "2026-11-09",
        "kind": None,
        "entity": None,
    }
    search = {"query": "Lá Cọ", "scope": "o_cu", "country": None, "week": None}
    model = ScriptedAgent(
        [
            [("lookup_facts", prefetched)],
            [("search_stories", search), ("search_stories", search | {"query": "lá cọ "})],
        ],
        answers=[tagged("Có 2 tin đã xuất bản.")],
    )
    _, log = ask_logged(engine, monkeypatch, corpus, model, COMPOUND, plan_enabled=True)
    # The last tool request carries every earlier call output, in order.
    outputs = [
        item["output"] for item in model.messages[-1] if item.get("type") == "function_call_output"
    ]
    assert ["Repeated call" in output for output in outputs] == [True, False, True]
    assert log.payload["repeated_calls"] == 2
    assert log.payload["tools"] == ["lookup_facts", "search_stories", "search_stories"]


def test_gaps_are_vietnamese_and_tool_reasons_stay_whole():
    parts = [part(label="Phí vận chuyển"), part(label="Suối Nhỏ")]
    empty = Found()
    text = "Chưa có kỳ đã xuất bản cho tuần 16/11/2026 – 22/11/2026 trong phạm vi được tra."
    empty.empty_reason = {"code": "no_snapshot_for_week", "text": text}
    sentences = [{"text": "Có giá mới.", "citations": ["t1"], "part_ids": ["p1"]}]
    verifier = {"p1": ("partial", "unknown shipping fee for new price"), "p2": ("no_data", "")}
    states = part_states(parts, [Found(), empty], sentences, {}, verifier, [], "16/11")
    assert [(state.status, state.gap) for state in states] == [("partial", ""), ("no_data", text)]


def test_timeline_and_missing_price_fields_have_short_labels(corpus):  # noqa: F811
    timeline, limits = code_plan(QUESTIONS["M05"], corpus)
    assert timeline.label == "Dòng thời gian giá · Lá Cọ"
    assert limits.label == "Thông tin giá cần bổ sung · Suối Nhỏ"
    assert limits.format == "text" and limits.entities == ["Gói Suối Nhỏ"]


@pytest.mark.parametrize("agent_enabled", [False, True], ids=["router", "agent"])
@pytest.mark.parametrize(
    "question",
    [QUESTIONS["M04"], *(item["question"] for item in PARAPHRASES if item["case_id"] == "M04")],
    ids=["golden", "paraphrase-1", "paraphrase-2"],
)
def test_package_plan_preserves_each_price_and_exclusion(
    engine,
    monkeypatch,
    corpus,  # noqa: F811
    agent_enabled,
    question,
):
    class PackageAgent(PartCheckingAgent):
        def request(self, prompt, schema, stage, max_output_tokens=None):
            if stage == "chat_answer":
                assert max_output_tokens == 2100
                assert "3.800.000" in prompt and "chưa gồm vận chuyển" in prompt
                assert "22.000.000" in prompt and "không gồm phòng theo yêu cầu" in prompt
                assert "18.000.000" not in prompt
            return super().request(prompt, schema, stage, max_output_tokens)

    model = PackageAgent([], answers=[tagged("Gói 14 ngày Lá Cọ cập nhật giá.")])
    _, log = ask_logged(
        engine, monkeypatch, corpus, model, question, agent_enabled=agent_enabled, plan_enabled=True
    )
    assert log.payload["plan_parts"] == 2
    assert any(stage == "chat_answer" for stage, _ in model.calls)
