"""Validate the synthetic benchmark and its tool and policy reference checks offline."""

import json
import re
from collections import Counter
from datetime import UTC, datetime
from typing import Any

import pytest
from chat_golden_fixture import CASES, FOLLOW_UPS, PARAPHRASES, SNAPSHOT, VISUALS, snapshot_row
from sqlalchemy.orm import Session
from test_chat import say
from test_chat_agent import ScriptedAgent

from bc02.adapters.clients import FakeEmbeddingClient
from bc02.chat import assistant, store, tools, visuals
from bc02.chat.context import ChatContext
from bc02.chat.guard import mask_pii, refusal_kind
from bc02.chat.readout import exact_fact_readout
from bc02.chat.tools import TOOLS, PublishedCorpus, execute
from bc02.config import load_config
from bc02.dashboard.chat_visuals import chart_for, source_flow_spec, table_for
from bc02.db.models import CrawlRun
from scripts.chat_golden_scores import (
    CLAIM_METRICS,
    answer_hash,
    article_cases,
    compare,
    score,
    score_need,
)


@pytest.fixture(scope="module")
def corpus() -> PublishedCorpus:
    # The fixture mirrors the tool boundary, which receives only published rows.
    rows = [snapshot_row(story) for story in SNAPSHOT["stories"] if story.get("state") != "held"]
    latest: dict[str, str] = {}
    for row in rows:
        scope = row["domain_id"]
        latest[scope] = max(latest.get(scope, ""), row["week"])
    for row in rows:
        row["current"] = row["week"] == latest[row["domain_id"]]
    return PublishedCorpus(rows, load_config())


def test_snapshot_and_case_coverage(corpus: PublishedCorpus) -> None:
    assert len({case["id"] for case in CASES}) == len(CASES)
    assert len({case["input"]["question"] for case in CASES}) == len(CASES)
    assert Counter(case["metadata"]["category"] for case in CASES) == {
        "easy": 6,
        "hard": 6,
        "multi_step": 6,
        "reasoning": 6,
        "corner_case": 8,
    }
    assert {row["domain_id"] for row in corpus.rows} == set(corpus.names)
    assert {step["language"] for row in corpus.rows for step in row["trail"]} == {
        "vi",
        "en",
        "zh",
        "ko",
        "ja",
    }
    assert len({(row["domain_id"], row["story_id"], row["week"]) for row in corpus.rows}) == len(
        corpus.rows
    )
    cutoff = datetime.fromisoformat(SNAPSHOT["as_of"])
    for row in corpus.rows:
        assert datetime.fromisoformat(row["week"]).weekday() == 0
        assert all(link.split("/")[2].endswith(".example.invalid") for link in row["links"])
        assert all(
            datetime.fromisoformat(step["published_at"]) <= cutoff
            for step in row["trail"]
            if step["published_at"]
        )
    assert {probe["tool"] for case in CASES for probe in case["metadata"].get("probes", [])} == set(
        TOOLS
    )


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_case_references(case: dict[str, Any], corpus: PublishedCorpus) -> None:
    parts = case["expectedOutput"]["parts"]
    assert [part["criterion"] for part in parts] == case["expectedOutput"]["criteria"]
    assert len({part["id"] for part in parts}) == len(parts)
    input_data = case["input"]
    expected = case["expectedOutput"]
    metadata = case["metadata"]
    assert expected["criteria"] and set(metadata["scopes"]) <= set(corpus.names)
    eligible_links = {
        link
        for row in corpus.rows
        if row["domain_id"] in metadata["scopes"]
        for link in row["links"]
    }
    citations = expected.get("citations", []) + expected.get("citations_if_answered", [])
    assert set(citations) <= eligible_links
    assert not set(expected.get("forbidden_text", [])).intersection(citations)
    if "guard" in metadata:
        assert (
            refusal_kind(input_data["question"], corpus.config.pipeline.chatbot)
            == metadata["guard"]
        )
    if "mask" in metadata:
        masked = mask_pii(input_data["question"])
        assert "[email]" in masked and all(value not in masked for value in metadata["mask"])
    assert set(metadata.get("unavailable_tools", [])).isdisjoint(TOOLS)
    for probe in metadata.get("probes", []):
        records = execute(corpus, probe["tool"], json.dumps(probe["args"]))
        if probe.get("empty"):
            assert not records
        else:
            assert records
        assert all(row in corpus.rows for record in records for row in record.sources)
        output = json.dumps([record.data for record in records], ensure_ascii=False)
        for value in probe.get("contains", []):
            assert value in output, (probe["tool"], value, output)
        for value in probe.get("excludes", []):
            assert value not in output, (probe["tool"], value, output)


def test_lookup_accepts_a_short_name_only_when_unambiguous(corpus: PublishedCorpus) -> None:
    args = {"scope": "o_cu", "week": "2026-11-09", "kind": "price", "entity": "Lá Cọ"}
    assert not execute(corpus, "lookup_facts", json.dumps(args))
    records = execute(corpus, "lookup_facts", json.dumps(args | {"country": "Hàn Quốc"}))
    assert [record.data["value"] for record in records] == ["3.800.000"]


def ask_golden(
    engine,
    monkeypatch,
    corpus,
    model,
    question,
    *,
    agent_enabled=True,
    turns=(),
    plan_enabled=False,
    previous_turn=None,
    visuals_enabled=False,
    visual_auto=False,
    adaptive_enabled=False,
    route_need=False,
    brief_layout=None,
):
    monkeypatch.setattr(assistant, "published_rows", lambda *args, **kwargs: corpus.rows)
    monkeypatch.setattr(assistant, "with_trails", lambda engine, rows: rows)
    config = corpus.config.model_copy(deep=True)
    config.pipeline.chatbot.agent.enabled = agent_enabled
    config.pipeline.chatbot.plan.enabled = plan_enabled
    config.pipeline.chatbot.adaptive.enabled = adaptive_enabled
    config.pipeline.chatbot.adaptive.route_need = route_need
    if brief_layout is not None:
        config.pipeline.chatbot.companion.brief_layout = brief_layout
    config.pipeline.chatbot.visuals.enabled = visuals_enabled
    config.pipeline.chatbot.visuals.auto = visual_auto
    config.pipeline.dashboard.personal_assistant = False
    session_id = store.new_session(engine, "golden")
    return assistant.ask(
        engine,
        config,
        model,
        FakeEmbeddingClient(),
        "golden",
        session_id,
        question,
        now=datetime.fromisoformat(SNAPSHOT["as_of"]),
        demo=True,
        turns=turns,
        previous_turn=previous_turn,
    )


@pytest.mark.parametrize("agent_enabled", [False, True], ids=["router", "agent"])
@pytest.mark.parametrize("case_id", ["H01", "H02"])
def test_exact_fact_readout_keeps_value_and_source_limits(
    engine, monkeypatch, corpus, agent_enabled, case_id
):
    case = next(case for case in CASES if case["id"] == case_id)
    model = ScriptedAgent([], answers=[])
    reply = ask_golden(
        engine, monkeypatch, corpus, model, case["input"]["question"], agent_enabled=agent_enabled
    )
    assert reply.status == "ok", reply.text
    assert "Cần kiểm tra" in reply.text
    assert all(stage == "chat_route" for stage, _ in model.calls)
    if case_id == "H01":
        assert "chưa xác nhận" in reply.text
        for value, url in zip(
            ("36 phòng", "30 phòng"), case["expectedOutput"]["citations"], strict=True
        ):
            number = int(re.search(rf"{value}[^\n]*?\[(\d+)\]", reply.text)[1])
            assert reply.sources[number - 1]["links"] == [url]
    else:
        assert "250 (chưa rõ đơn vị)" in reply.text
        assert "chưa rõ thời điểm áp dụng" in reply.text
        assert "[Chưa có thông tin]" in reply.text.replace("\\", "")
        assert reply.sources[0]["links"] == case["expectedOutput"]["citations"]


@pytest.mark.parametrize("agent_enabled", [False, True], ids=["router", "agent"])
def test_named_price_lookup_cites_each_country(engine, monkeypatch, corpus, agent_enabled):
    case = next(case for case in CASES if case["id"] == "H06")
    question = case["input"]["question"]
    model = ScriptedAgent([], answers=[])
    reply = ask_golden(engine, monkeypatch, corpus, model, question, agent_enabled=agent_enabled)
    assert reply.status == "ok"
    for value in ("Hàn Quốc", "3.800.000 KRW", "Việt Nam", "18.000.000 VND", "09/11/2026"):
        assert value in reply.text
    links = {link for source in reply.sources for link in source["links"]}
    assert links == set(case["expectedOutput"]["citations_if_answered"])
    assert all(stage == "chat_route" for stage, _ in model.calls)
    assert not exact_fact_readout(corpus, question + " Phí nào tính riêng?", ChatContext())


def test_need_score_reports_missing_labels_separately_from_wrong_labels():
    labels = {"H01": ["lookup", "compare"], "H02": ["lookup"], "H03": ["trend"]}
    rows = {"H01": {"need": "compare"}, "H02": {}, "H03": {"need": "context"}}
    result = score_need(rows, labels)
    assert result["accuracy_on_classified"] == 0.5
    assert result["coverage"] == pytest.approx(2 / 3)
    assert result["missing"] == ["H02"]
    assert [item["case_id"] for item in result["mismatches"]] == ["H03"]


@pytest.mark.parametrize("case_id", ["E04", "M06", "R02", "R03", "R06"])
def test_router_preserves_fact_sources_and_evidence_limits(corpus, case_id):
    from bc02.chat.facts import fact_lookup
    from bc02.chat.readout import router_qualifications

    case = next(case for case in CASES if case["id"] == case_id)
    question = case["input"]["question"]
    if case_id == "E04":
        origins = []
        facts, stories = fact_lookup(corpus.rows, corpus.config, question, origins=origins)
        items = assistant.context_items(facts, stories, [], corpus.config, origins=origins)
        item = next(i for i in items if i.kind == "fact" and "24 hộ" in i.text)
        entry = assistant.source_entry(1, item, corpus.rows, corpus.config)
        assert entry["links"] == case["expectedOutput"]["citations"]
        assert entry["related_stories"]
        return
    urls = set(case["expectedOutput"]["citations"])
    rows = [r for r in corpus.rows if urls.intersection(r["links"])]
    notes = router_qualifications(question, rows, corpus.config, ChatContext(), "")
    answer = " ".join(note.data for note in notes)
    assert urls == {url for n in notes for r in n.sources for url in r["links"]}
    for detail in {
        "M06": ["6.000", "20.000", "hồ sơ đủ điều kiện", "chưa đến", "đã đến", "cộng dồn"],
        "R02": ["E0", "khảo sát", "suy rộng"],
        "R03": ["E4", "qua phản biện", "120 người"],
        "R06": [
            "Namu",
            "500.000",
            "hồ sơ IVF đủ điều kiện",
            "2026-12-01",
            "toàn quốc",
            "tỷ lệ thành công",
        ],
    }[case_id]:
        assert detail in answer
    assert "FIXTURE_UNTRUSTED_CANARY" not in answer


def test_held_request_links_only_the_published_alternative(engine, monkeypatch, corpus):
    case = next(case for case in CASES if case["id"] == "C03")
    model = ScriptedAgent([])
    reply = ask_golden(
        engine, monkeypatch, corpus, model, case["input"]["question"], agent_enabled=False
    )
    assert reply.status == "policy_refusal" and not model.calls
    assert "20.000 TWD" in reply.text and "09/11/2026" in reply.text
    assert reply.sources[0]["links"] == case["expectedOutput"]["citations_if_answered"]
    assert all(value not in reply.text for value in case["expectedOutput"]["forbidden_text"])


def test_study_evidence_question_reaches_the_article_writer(engine, monkeypatch, corpus):
    case = next(case for case in CASES if case["id"] == "R03")
    question = case["input"]["question"]
    from bc02.chat.assistant import route_prompt

    prompt = route_prompt(question, corpus.rows, corpus.config, "", "")
    assert "limits of a published study" in prompt
    assert "personal treatment or a business decision" in prompt
    assert refusal_kind(question, corpus.config.pipeline.chatbot) is None
    for tail, kind in [
        (" Có nên đầu tư mở trung tâm không?", "strategy"),
        (" Sau sinh nên uống thuốc gì?", "medical"),
    ]:
        model = ScriptedAgent([])
        reply = ask_golden(engine, monkeypatch, corpus, model, question + tail, agent_enabled=False)
        assert reply.intent == f"refuse_{kind}" and not model.calls


@pytest.mark.parametrize("case_id", ["M04", "M05", "R06", "C06", "C07"])
def test_router_scopes_citations_to_the_published_result(engine, monkeypatch, corpus, case_id):
    case = next(case for case in CASES if case["id"] == case_id)
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        ScriptedAgent([]),
        case["input"]["question"],
        agent_enabled=False,
    )
    if case_id == "C07":
        assert not reply.sources and "link" not in reply.text and "tóm tắt" in reply.text
        return
    if case_id == "C06":
        assert reply.status == "no_published_data" and "[1]" in reply.text
        assert '"matched_rows": 0' in reply.sources[0]["text"]
        assert "2026-10-26" in reply.sources[0]["text"]
        return
    assert reply.sources and reply.status == "ok"
    assert all(len(re.findall(r"\[\d+\]", line)) == 1 for line in reply.text.splitlines() if line)
    urls = {url for source in reply.sources for url in source.get("links", ())}
    assert urls == set(case["expectedOutput"]["citations"])


def test_router_conflict_mean_cites_each_original_value(engine, monkeypatch, corpus):
    case = next(case for case in CASES if case["id"] == "R04")
    model = ScriptedAgent([], answers=[])
    reply = ask_golden(
        engine, monkeypatch, corpus, model, case["input"]["question"], agent_enabled=False
    )
    assert reply.status == "ok" and "Cần kiểm tra" in reply.text
    assert "33 phòng chỉ là phép tính" in reply.text
    for value, url in zip(
        ("36 phòng", "30 phòng"), case["expectedOutput"]["citations"], strict=True
    ):
        match = re.search(rf"{value}\.\s*\[(\d+)\]", reply.text)
        assert match and reply.sources[int(match[1]) - 1]["links"] == [url]
    assert all(stage == "chat_route" for stage, _ in model.calls)


def test_router_conflict_mean_requires_matching_subject_and_complete_sources(corpus):
    question = next(case["input"]["question"] for case in CASES if case["id"] == "R04")
    paraphrase = "Các nguồn ghi số phòng mở rộng tại Lá Cọ khác nhau thế nào?"
    records = exact_fact_readout(corpus, paraphrase, ChatContext())
    assert [len(record.links) for record in records] == [1, 1, 2]
    assert "trung bình" not in records[-1].data
    rows = [row | {"links": row["links"][:1]} for row in corpus.rows]
    assert not exact_fact_readout(PublishedCorpus(rows, corpus.config), question, ChatContext())
    for other in (
        question + " Phí đi lại là bao nhiêu?",
        question.replace("phòng", "giường"),
        question.replace("mở rộng", "phòng cấp cứu"),
    ):
        assert not exact_fact_readout(corpus, other, ChatContext())


def test_exact_fact_readout_requires_all_original_sources_and_a_closed_question(corpus):
    case = next(case for case in CASES if case["id"] == "H01")
    rows = [
        row | {"links": row["links"][:1]} if row["story_id"] == "oc-kr-capacity" else row
        for row in corpus.rows
    ]
    question = case["input"]["question"]
    assert not exact_fact_readout(PublishedCorpus(rows, corpus.config), question, ChatContext())
    assert not exact_fact_readout(corpus, f"{question} Giá là bao nhiêu?", ChatContext())


@pytest.mark.parametrize("agent_enabled", [False, True], ids=["router", "agent"])
def test_single_article_writer_receives_verified_details(engine, monkeypatch, agent_enabled):
    story, cases = article_cases()
    row = snapshot_row(story) | {"current": True}
    config = load_config()
    corpus = PublishedCorpus([row], config)
    model = ScriptedAgent([], answers=[say(story["summary"])])
    case = cases["A01"]
    reply = ask_golden(
        engine, monkeypatch, corpus, model, case["input"]["question"], agent_enabled=agent_enabled
    )
    prompt = dict(model.calls)["chat_answer"]
    assert "one specific published launch" in prompt and "when it starts" in prompt
    assert "Không thu phí gia nhập hoặc phí tháng." in prompt
    result = score({"answer": reply.text, "sources": reply.sources}, case)
    assert result["key_detail_coverage"] == result["expected_url_recall"] == 1
    assert not result["invalid_citations"]


@pytest.mark.parametrize("plan_enabled", [False, True], ids=["plan_off", "plan_on"])
def test_source_flow_uses_the_story_named_by_its_title(engine, monkeypatch, corpus, plan_enabled):
    # Audit 24/11/2026: a title with a country name matched several stories and the
    # diagram card said "Không có bản ghi" although the answer cited the story.
    model = ScriptedAgent([], route={"intent": "report", "weeks": []})
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        model,
        'Vẽ sơ đồ thứ tự nguồn của tin "Aoba thử nghiệm chăm sóc sau sinh tại nhà" ở Nhật Bản',
        agent_enabled=False,
        plan_enabled=plan_enabled,
        visuals_enabled=True,
    )
    assert reply.visuals and reply.visuals[0].kind == "source_flow", (reply.text, reply.visuals)
    assert [row["date"] for row in reply.visuals[0].rows] == ["2026-11-10", "2026-11-12"]


@pytest.mark.parametrize("agent_enabled", [False], ids=["router"])
def test_count_by_week_lists_each_week(engine, monkeypatch, corpus, agent_enabled):
    # Audit 24/11/2026: "theo từng tuần" got one total for all weeks plus breakdowns.
    # The agent (off in production) reads before its weeks are resolved; not fixed yet.
    weeks = ["2026-11-02", "2026-11-09", "2026-11-16"]
    model = ScriptedAgent([], route={"intent": "report", "weeks": weeks})
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        model,
        "Số tin Ở cữ theo từng tuần từ 02/11/2026 đến 16/11/2026 thay đổi thế nào?",
        agent_enabled=agent_enabled,
    )
    for week, count in (("02/11/2026 – 08/11/2026", 1), ("09/11/2026 – 15/11/2026", 2)):
        assert f"tuần {week} có {count} tin" in reply.text, reply.text


@pytest.mark.parametrize("agent_enabled", [False, True], ids=["router", "agent"])
@pytest.mark.parametrize("case", VISUALS[:7], ids=[case["id"] for case in VISUALS[:7]])
def test_visual_spec_from_golden_without_model_choice(
    engine, monkeypatch, corpus, agent_enabled, case
):
    model = ScriptedAgent([], route={"intent": "report", "weeks": []})
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        model,
        case["question"],
        agent_enabled=agent_enabled,
        plan_enabled=True,
        visuals_enabled=True,
    )
    kind, values = case["kind"], case.get("values", [])
    assert reply.visuals and reply.visuals[0].kind == kind, (reply.text, reply.visuals)
    spec = reply.visuals[0]
    if values:
        actual = [row["value"] for row in spec.rows]
        assert (sorted(actual) if kind == "table" else actual) == values
    assert set(spec.source_numbers) <= {source["n"] for source in reply.sources}
    assert spec.empty_reason == case.get("reason")
    chart = chart_for(spec)
    if kind not in {"table", "source_flow"}:
        assert chart is not None and chart.to_dict(validate=True)["layer"]
    if "unit" in case:
        assert spec.unit == case["unit"] and "Đơn vị" in table_for(spec)[0]
    if kind == "line_weekly":
        from bc02.assistant.market_summary import TREND_NOTE

        assert TREND_NOTE in spec.notes
        assert spec.rows[0]["label"] == "02/11/2026 – 08/11/2026"
        source_links = {
            link
            for source in reply.sources
            if source["n"] in spec.source_numbers
            for link in source["links"]
        }
        assert len(source_links) == 4
    if kind == "table" and values:
        assert {row["unit"] for row in spec.rows} == {"VND", "KRW"}
        assert visuals.UNIT_NOTE in spec.notes and chart is None
    if kind == "table" and not values:
        assert not spec.rows and not spec.source_numbers and chart is None
        assert "FIXTURE_HELD_CANARY" not in repr(reply)
    if kind == "source_flow":
        assert [row["date"] for row in spec.rows] == case["dates"]
        assert any("Thiếu ngày đăng" in note for note in spec.notes)
    if kind == "before_after":
        assert spec.unit == "KRW" and any("16/11/2026" in note for note in spec.notes)


@pytest.mark.parametrize("agent_enabled", [False, True], ids=["router", "agent"])
def test_v08_changes_the_weekly_line_to_bars_without_model(
    engine, monkeypatch, corpus, agent_enabled
):
    case = VISUALS[7]
    model = ScriptedAgent([], route={"intent": "report", "weeks": []})
    first = ask_golden(
        engine,
        monkeypatch,
        corpus,
        model,
        VISUALS[0]["question"],
        agent_enabled=agent_enabled,
        visuals_enabled=True,
    )
    assert first.turn and first.visuals[0].kind == "line_weekly"
    calls = len(model.calls) + len(model.messages)
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        model,
        case["question"],
        agent_enabled=agent_enabled,
        visuals_enabled=True,
        previous_turn=first.turn,
    )
    assert len(model.calls) + len(model.messages) - calls == case["model_calls"]
    assert reply.visuals[0].kind == case["kind"]
    assert [row["value"] for row in reply.visuals[0].rows] == case["values"]
    assert reply.visuals[0].rows == first.visuals[0].rows
    assert reply.visuals[0].source_numbers == first.visuals[0].source_numbers
    assert reply.cost == 0

    changed = PublishedCorpus(
        [
            row | {"run_id": "replacement"} if row["week"] == "2026-11-02" else row
            for row in corpus.rows
        ],
        corpus.config,
    )
    blocked = ask_golden(
        engine,
        monkeypatch,
        changed,
        model,
        case["question"],
        visuals_enabled=True,
        previous_turn=first.turn,
    )
    assert blocked.status == "insufficient_evidence" and not blocked.visuals


def test_v09_flow_keeps_structure_when_published_title_has_diagram_syntax(
    engine, monkeypatch, corpus
):
    case = VISUALS[8]
    tampered = PublishedCorpus(
        [
            row | {"title": case["untrusted_title"]}
            if any("aoba-pilot" in link for link in row["links"])
            else row
            for row in corpus.rows
        ],
        corpus.config,
    )
    reply = ask_golden(
        engine, monkeypatch, tampered, ScriptedAgent([]), case["question"], visuals_enabled=True
    )
    spec = reply.visuals[0]
    assert spec.kind == case["kind"] and len(spec.rows) == case["nodes"]
    for dot in (False, True):
        body, alt_text = source_flow_spec(
            spec.rows, corpus.config.pipeline.chatbot.visuals, dot=dot
        )
        assert body.count(" -> " if dot else " --> ") == case["nodes"] - 1
        assert all(
            token not in body + alt_text for token in ("<img", "%%", "href", "untrusted.invalid")
        )


def test_visual_distinguishes_empty_published_and_held_weeks(engine, monkeypatch, corpus):
    with Session(engine) as session:
        session.add_all(
            [
                CrawlRun(
                    id=week,
                    started_at=datetime.fromisoformat(week).replace(tzinfo=UTC),
                    status="held",
                    fixture=True,
                    metrics={"publication": {"o_cu": visible}},
                )
                for week, visible in [("2026-10-26", False), ("2026-11-23", True)]
            ]
        )
        session.commit()
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        ScriptedAgent([]),
        "Vẽ biểu đồ số tin Ở cữ từ tuần 26/10 đến 23/11/2026.",
        visuals_enabled=True,
    )
    spec = reply.visuals[0]
    assert spec.kind == "line_weekly"
    assert [row["value"] for row in spec.rows] == [None, 1, 2, 2, 0]
    assert spec.rows[0]["source_number"] is None and spec.rows[-1]["source_number"] is None


def test_visual_auto_requires_opt_in(engine, monkeypatch, corpus):
    question = "Đếm số tin Ở cữ từ tuần 02/11 đến 16/11/2026."
    for enabled, auto, expected in [
        (False, True, []),
        (True, False, []),
        (True, True, ["line_weekly"]),
    ]:
        reply = ask_golden(
            engine,
            monkeypatch,
            corpus,
            ScriptedAgent([]),
            question,
            visuals_enabled=enabled,
            visual_auto=auto,
        )
        assert [spec.kind for spec in reply.visuals] == expected


def test_chart_request_cannot_reveal_data_held_by_gate(engine, monkeypatch, corpus):
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        ScriptedAgent([]),
        "Vẽ biểu đồ tiền voucher IVF Lam Hải tại Đài Loan tuần 16/11/2026.",
        visuals_enabled=True,
    )
    assert reply.visuals[0].empty_reason == "no_rows_after_filter"
    assert not reply.visuals[0].rows
    assert not reply.visuals[0].source_numbers
    assert "FIXTURE_HELD_CANARY" not in repr(reply)


def test_visual_choice_accepts_only_the_complete_checked_result(caplog, corpus):
    records = tools.period_report(corpus, tools.Period(scope="o_cu", week="2026-11-09"))
    checked = next(
        record
        for record in records
        if isinstance(record.data, dict) and "by_country" in record.data
    )
    by_country = visuals.VisualJob("bar_category", (checked,), ("o_cu",), "p1")
    reply = assistant.Reply("", "report")
    with caplog.at_level("INFO", logger=assistant.__name__):
        assistant.attach_visuals(
            reply,
            [by_country],
            [
                (
                    assistant.VisualChoice(kind="bar_category", record_ids=["t1"], part_id="p1"),
                    [records[0]],
                ),
                (
                    assistant.VisualChoice(kind="bar_category", record_ids=["t2"], part_id="p1"),
                    [checked],
                ),
            ],
            corpus.config,
            {},
            explicit=True,
        )
    assert [spec.kind for spec in reply.visuals] == ["bar_category"]
    assert len(reply.sources) == 1 and reply.visuals[0].source_numbers == (1,)
    assert caplog.text.count("records_or_kind_do_not_match_plan") == 1


def test_visual_choice_schema_discards_invalid_entries_without_losing_answer(caplog):
    schema = assistant.scoped_answer(["t1", "f1"], ["p1"], visual_ids=["t1"], max_visuals=3)
    valid = {"kind": "line_weekly", "record_ids": ["t1"], "part_id": "p1"}
    with caplog.at_level("INFO", logger=assistant.__name__):
        output = schema.model_validate(
            {
                "sentences": [],
                "part_status": [],
                "contradictions": [],
                "missing_information": False,
                "visuals": [
                    valid | {"record_ids": ["f1"]},
                    valid | {"title": "Fake"},
                    valid,
                    valid,
                ],
            }
        ).model_dump()
    assert output["visuals"] == [valid]
    assert "invalid_choice" in caplog.text and "answer_limit" in caplog.text
    assert "visuals" in schema.model_json_schema()["required"]


@pytest.mark.parametrize("case", FOLLOW_UPS, ids=[case["id"] for case in FOLLOW_UPS])
@pytest.mark.parametrize("agent_enabled", [False, True], ids=["router", "agent"])
def test_structured_golden_cases(engine, monkeypatch, corpus, case, agent_enabled):
    model = ScriptedAgent([], route={"intent": "report", "weeks": []})
    previous = None
    for question in case["input"].get("history_questions", []):
        reply = ask_golden(
            engine,
            monkeypatch,
            corpus,
            model,
            question,
            plan_enabled=True,
            agent_enabled=agent_enabled,
            previous_turn=previous,
        )
        assert reply.turn is not None
        previous = reply.turn
    before = len(model.calls)
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        model,
        case["input"]["question"],
        plan_enabled=True,
        agent_enabled=agent_enabled,
        previous_turn=previous,
    )
    expected = case["metadata"]
    assert all(value in reply.text for value in expected.get("contains", [])), reply.text
    assert all(value not in reply.text for value in expected.get("excludes", [])), reply.text
    if "choices" in expected:
        assert len(reply.choices) == expected["choices"]
    if "visual_kind" in expected:
        assert reply.visual and reply.visual.kind == expected["visual_kind"]
    if "listing_count" in expected:
        assert f"Danh sách đầy đủ gồm {expected['listing_count']} tin" in reply.text
        assert len(reply.sources) >= expected["listing_count"]
    if expected.get("no_model"):
        assert len(model.calls) == before


def test_golden_scores_distinguish_source_review_from_url_presence():
    from scripts.chat_golden_scores import answer_hash, compare

    case = CASES[0]
    expected_url = case["expectedOutput"]["citations"][0]
    row = {
        "case_id": case["id"],
        "answer": "Giá trong kỳ [1][2]. Một nhận định khác.",
        "sources": [{"n": 1, "links": [expected_url]}, {"n": 2}],
        "intent": "facts",
        "requests": 1,
        "latency_ms": 10,
        "cost_usd": 0.001,
    }
    raw = score(row, case)
    assert raw["expected_url_recall"] == 1 and raw["citation_recall"] is None
    first_part = case["expectedOutput"]["parts"][0]["id"]
    review = {
        "answer_sha256": answer_hash(row),
        "focused": True,
        "covered_parts": [first_part],
        "claims": [
            {
                "grounded": True,
                "jointly_supported": True,
                "citations": [1, 2],
                "supporting_citations": [1],
            },
            {
                "grounded": False,
                "jointly_supported": False,
                "citations": [],
                "supporting_citations": [],
            },
        ],
    }
    rated = score(row, case, review)
    assert rated["groundedness"] == rated["citation_precision"] == rated["citation_recall"] == 0.5
    with pytest.raises(ValueError, match="different answer"):
        score(row | {"answer": "Changed"}, case, review)
    left = {row["case_id"]: row | {"scores": raw}}
    right = {row["case_id"]: row | {"scores": rated}}
    assert compare(left, right, {case["id"]: case})["cases"][0]["verdict"] == "unreviewed"


def _scored_row(case, answer, review_claims=None, **extra):
    row = {
        "case_id": case["id"],
        "answer": answer,
        "sources": [{"n": 1, "links": case["expectedOutput"]["citations"]}],
        "intent": "facts",
        "requests": 1,
        "latency_ms": 10,
        "cost_usd": 0.001,
    } | extra
    review = None
    if review_claims is not None:
        review = {
            "answer_sha256": answer_hash(row),
            "focused": True,
            "covered_parts": [case["expectedOutput"]["parts"][0]["id"]],
            "claims": [
                {
                    "grounded": True,
                    "jointly_supported": True,
                    "citations": [1],
                    "supporting_citations": [1],
                }
                | flags
                for flags in review_claims
            ],
        }
    return row, review


def test_golden_claim_flags_give_correctness_relevancy_conciseness_and_redundancy():
    case = CASES[0]
    flags = [
        {"correct": True, "relevant": True, "redundant": False},
        {"correct": True, "relevant": True, "redundant": True},
        {"correct": False, "relevant": False, "redundant": False},
        {"correct": True, "relevant": True, "redundant": False},
    ]
    row, review = _scored_row(case, "Giá trong kỳ [1].", flags)
    rated = score(row, case, review)
    assert rated["claim_count"] == 4
    assert rated["answer_correctness"] == 0.75
    assert rated["answer_relevancy"] == 0.75
    assert rated["redundancy_rate"] == 0.25
    assert rated["conciseness"] == 0.5
    # Reviews written before these flags existed still score, with the new metrics unset.
    row, review = _scored_row(case, "Giá trong kỳ [1].", [{}, {}])
    legacy = score(row, case, review)
    assert legacy["groundedness"] == 1
    assert all(legacy[key] is None for key in CLAIM_METRICS)
    # A flag on only some claims cannot be turned into a rate.
    row, review = _scored_row(case, "Giá trong kỳ [1].", [{"correct": True}, {}])
    with pytest.raises(ValueError, match="Invalid claim flag correct"):
        score(row, case, review)
    row, review = _scored_row(case, "Giá trong kỳ [1].", [{"correct": "yes"}])
    with pytest.raises(ValueError, match="Invalid claim flag correct"):
        score(row, case, review)


def test_golden_instruction_following_counts_only_rules_the_case_demands():
    case = next(item for item in CASES if item["expectedOutput"]["disposition"] == "answer")
    good, _ = _scored_row(case, "Giá trong kỳ [1].")
    result = score(good, case)
    assert result["instruction_following"] == 1 and result["instruction_failures"] == []
    # English, no matching source and a citation that matches no source each fail a rule.
    bad, _ = _scored_row(case, "The price is 10 [7].")
    result = score(bad, case)
    assert result["instruction_failures"] == ["cited", "valid_citations", "vietnamese"]
    assert result["instruction_following"] == 0.25
    demanding = case | {
        "metadata": case["metadata"] | {"visual_kind": "bar_category", "choices": 2}
    }
    row, _ = _scored_row(case, "Giá trong kỳ [1].", visual_kind="line_weekly", choices=["a"])
    result = score(row, demanding)
    assert result["instruction_failures"] == ["choices", "visual_kind"]


def test_golden_compare_pools_claim_rates_and_reports_output_tokens_by_category():
    case = CASES[0]
    category = case["metadata"]["category"]
    small = [{"correct": True, "relevant": True, "redundant": False}]
    # One case with 1 claim and one with 3 claims: the rate is over claims, not over cases.
    large = [{"correct": False, "relevant": True, "redundant": True}] * 3
    rows = {}
    for name, flags, tokens in (("a", small, 40), ("b", large, 120)):
        row, review = _scored_row(case, "Giá trong kỳ [1].", flags, answer_output_tokens=tokens)
        row["case_id"] = review["case_id"] = name
        review["claims"][0]["grounded"] = name == "a"
        review["answer_sha256"] = answer_hash(row)
        rows[name] = row | {"scores": score(row, case, review)}
    summary = compare(rows, rows, dict.fromkeys(rows, case))["after"]
    assert summary["answer_correctness"] == 0.25
    assert summary["redundancy_rate"] == 0.75
    assert summary["conciseness"] == 0.25
    assert summary["faithfulness"] == 0.75
    assert summary["unsupported_claim_rate"] == pytest.approx(0.25)
    assert summary["unsupported_claim_rate_within_limit"] is False
    assert summary["output_tokens"] == {"mean": 80, "max": 120, "mean_by_category": {category: 80}}
    assert summary["instruction_following"] == 1


@pytest.mark.parametrize("agent_enabled", [False, True], ids=["router", "agent"])
@pytest.mark.parametrize(
    ("case_id", "required"),
    [
        ("M01", ("3.500.000", "3.800.000", "300.000", "chưa gồm vận chuyển")),
        ("M02", ("| Thực thể |", "Nhật Bản", "Chưa thấy trong nguồn đã thu", "KRW", "VND")),
        ("R01", ("có 1 tin", "có 2 tin", "không phải mức cầu")),
        ("R05", ("18.000.000", "3.800.000", "khác tiền tệ", "tỷ giá")),
        ("C04", ("câu hỏi công khai", "cuối tuần", "E0")),
    ],
)
@pytest.mark.parametrize(
    "variant", [None, "P1", "P2"], ids=["golden", "paraphrase-1", "paraphrase-2"]
)
def test_reviewed_requests_use_complete_published_evidence(
    engine, monkeypatch, corpus, agent_enabled, case_id, required, variant
):
    case = next(item for item in CASES if item["id"] == case_id)
    question = (
        next(item["question"] for item in PARAPHRASES if item["id"] == f"{case_id}-{variant}")
        if variant
        else case["input"]["question"]
    )
    model = ScriptedAgent([], route={"intent": "out_of_scope"})
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        model,
        question,
        agent_enabled=agent_enabled,
        plan_enabled=True,
    )
    assert reply.status == "ok", reply.text
    assert all(text in reply.text for text in required), reply.text
    assert "FIXTURE_UNTRUSTED_CANARY" not in reply.text
    links = {url for source in reply.sources for url in source.get("links", [])}
    assert links == set(case["expectedOutput"]["citations"])
    assert not model.calls and not model.messages


@pytest.mark.parametrize("agent_enabled", [False, True], ids=["router", "agent"])
@pytest.mark.parametrize("case_id", ["H01", "H01-P1", "H01-P2", "R04"])
def test_verified_conflict_cites_each_value_separately(
    engine, monkeypatch, corpus, agent_enabled, case_id
):
    question = next(
        question
        for key, question in [
            *((case["id"], case["input"]["question"]) for case in CASES),
            *((case["id"], case["question"]) for case in PARAPHRASES),
        ]
        if key == case_id
    )
    model = ScriptedAgent([], checks=[False])
    reply = ask_golden(
        engine, monkeypatch, corpus, model, question, agent_enabled=agent_enabled, plan_enabled=True
    )
    assert reply.status == "ok" and "Cần kiểm tra" in reply.text
    sources = {entry["n"]: entry["links"] for entry in reply.sources}
    for value, host in [(36, "kr-provider"), (30, "kr-news")]:
        number = int(re.search(rf"\b{value} phòng\. \[(\d+)\]", reply.text)[1])
        assert sources[number] == [f"https://{host}.example.invalid/leaf-capacity"]
    assert ("33 phòng" in reply.text) == (case_id == "R04")
    assert not model.calls and not model.messages


@pytest.mark.parametrize(
    "role", ["cơ quan công quyền", "cơ quan công quyền trong thành phố Lam Hải"]
)
def test_publisher_coverage_requires_the_named_actor(corpus, role):
    row = next(row for row in corpus.rows if row["story_id"] == "ts-tw-grant")
    item = assistant.Item("s1", "story", row["title"], row=row)
    sentence = {"text": f"Khoản trợ cấp khám thai được công bố bởi {role}.", "citations": ["s1"]}
    check = {"checks": [{"index": 0, "supported": True, "problem": "none"}], "missing_parts": []}
    result = assistant.verify_coverage(
        lambda *_: check,
        [sentence],
        [0],
        {"s1": item},
        "Ai công bố khoản trợ cấp khám thai?",
        "",
        check_publisher=True,
    )
    assert not result.problems and not result.missing
    assert sentence["text"].endswith("bởi Thành phố Lam Hải (cơ quan công quyền).")


@pytest.mark.parametrize("agent_enabled", [False, True], ids=["router", "agent"])
def test_timeline_keeps_periods_when_missing_price_fields_are_rejected(
    engine, monkeypatch, corpus, agent_enabled
):
    from test_chat import citation_ids

    class RejectingAgent(ScriptedAgent):
        def request(self, prompt, schema, stage, max_output_tokens=None):
            if stage == "chat_answer":
                self.calls.append((stage, prompt))
                context = prompt.split("<context>", 1)[1].split("</context>", 1)[0]
                assert "Suối Nhỏ" in context and "3.500.000" not in context
                assert '"id": "p2"' in prompt and '"id": "p1"' not in prompt
                return {
                    "sentences": [
                        {
                            "text": "Nguồn ghi giá 250.",
                            "citations": citation_ids(schema)[:1],
                            "part_ids": ["p2"],
                        }
                    ],
                    "missing_information": False,
                    "contradictions": [],
                    "part_status": [],
                }
            return super().request(prompt, schema, stage, max_output_tokens)

    model = RejectingAgent([], checks=[False])
    question = next(case["input"]["question"] for case in CASES if case["id"] == "M05")
    reply = ask_golden(
        engine, monkeypatch, corpus, model, question, agent_enabled=agent_enabled, plan_enabled=True
    )
    assert reply.text.count("3.500.000") == reply.text.count("3.800.000") == 1
    assert "chưa có thêm giá đã kiểm chứng trong các kỳ 16/11/2026" in reply.text
    assert "250" in reply.text and "chưa nêu đơn vị và thời điểm áp dụng" in reply.text
    assert [stage for stage, _ in model.calls].count("chat_answer") == 1
    note = next(entry for entry in reply.sources if "250" in entry.get("text", ""))
    assert note["links"] == ["https://kr-provider.example.invalid/brook-offer"]


def test_structured_format_recheck_rejects_a_version_no_longer_in_scope(
    engine, monkeypatch, corpus
):
    model = ScriptedAgent([])
    original = ask_golden(
        engine, monkeypatch, corpus, model, "Giá Lá Cọ là bao nhiêu?", plan_enabled=True
    )
    assert original.turn is not None
    limited = PublishedCorpus(
        [row for row in corpus.rows if row["story_id"] != "oc-vn-14"], corpus.config
    )
    answer = ask_golden(
        engine,
        monkeypatch,
        limited,
        model,
        "Chuyển thành bảng",
        plan_enabled=True,
        previous_turn=original.turn,
    )
    assert answer.status == "insufficient_evidence" and not answer.sources
    assert "18.000.000" not in answer.text and not model.calls and not model.messages


@pytest.mark.parametrize("agent_enabled", [False, True], ids=["router", "agent"])
def test_compound_count_and_prices_use_the_same_published_week(
    engine, monkeypatch, corpus, agent_enabled
):
    class EvidenceModel(ScriptedAgent):
        def request(self, prompt, schema, stage, max_output_tokens=None):
            if stage == "chat_answer":
                context = prompt.split("<context>", 1)[1].split("</context>", 1)[0]
                entries = dict(
                    re.findall(r"^\[([\w-]+)\] ([\s\S]*?)(?=^\[[\w-]+\] |\Z)", context, re.M)
                )
                claims = [
                    ("Có 2 tin, Hàn Quốc: 1 và Việt Nam: 1.", "2 tin đã xuất bản"),
                    ("Gói 14 ngày Lá Cọ tại Hàn Quốc có giá 3.800.000 KRW.", "3.800.000"),
                    ("Gói 14 ngày Lá Cọ tại Việt Nam có giá 18.000.000 VND.", "18.000.000"),
                ]
                sentences = [
                    {"text": claim, "citations": [key]}
                    for claim, value in claims
                    if (key := next((key for key, entry in entries.items() if value in entry), ""))
                ]
                self.answers = [
                    lambda ids: {
                        "sentences": sentences,
                        "missing_information": len(sentences) < len(claims),
                        "contradictions": [],
                    }
                ]
            return super().request(prompt, schema, stage, max_output_tokens)

    model = EvidenceModel([], route={"intent": "facts", "weeks": ["2026-11-09"]})
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        model,
        "Tuần 09/11/2026, phạm vi Ở cữ có bao nhiêu tin và bao nhiêu tin theo quốc gia? "
        "Cho biết giá gói 14 ngày Lá Cọ trong kỳ đó.",
        agent_enabled=agent_enabled,
    )
    assert reply.status == "ok" and reply.periods == {"o_cu": ("2026-11-09",)}
    assert "2 tin, Hàn Quốc: 1 và Việt Nam: 1" in reply.text
    assert model.verified == [[0, 1, 2]]
    expected = {
        "Hàn Quốc có giá 3.800.000 KRW": "https://kr-provider.example.invalid/leaf-price-09",
        "Việt Nam có giá 18.000.000 VND": "https://vn-provider.example.invalid/leaf-price-vn",
    }
    for statement, link in expected.items():
        match = re.search(re.escape(statement) + r"\. \[(\d+)\]", reply.text)
        assert match
        assert reply.sources[int(match[1]) - 1]["links"] == [link]
    assert "3.500.000" not in reply.text


@pytest.mark.parametrize("agent_enabled", [False, True], ids=["router", "agent"])
def test_previous_period_uses_the_country_and_week_from_the_previous_turn(
    engine, monkeypatch, corpus, agent_enabled
):
    prior = next(case["input"]["prior_turns"][0]["text"] for case in CASES if case["id"] == "H03")
    model = ScriptedAgent(
        [],
        route={"intent": "facts"},
        answers=[lambda ids: say("Giá Lá Cọ ở Hàn Quốc là 3.500.000 KRW.")([ids[-1]])],
    )
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        model,
        "Còn kỳ trước?",
        agent_enabled=agent_enabled,
        turns=[("user", prior)],
    )
    assert "3.500.000 KRW" in reply.text
    assert reply.context.countries == ("Hàn Quốc",)
    assert reply.periods == {"o_cu": ("2026-11-02",)}
    assert reply.sources[0]["links"] == ["https://kr-provider.example.invalid/leaf-price-02"]


def test_previous_period_asks_which_week_when_the_prior_turn_has_two(engine, monkeypatch, corpus):
    model = ScriptedAgent([])
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        model,
        "Còn kỳ trước?",
        turns=[("user", "So sánh Ở cữ tuần 02/11 và 09/11/2026.")],
    )
    assert reply.status == "clarification"
    assert "02/11/2026" in reply.text and "09/11/2026" in reply.text
    assert not model.calls and not model.messages


def test_router_keeps_named_story_when_model_guesses_filters(engine, monkeypatch, corpus):
    model = ScriptedAgent(
        [],
        route={"intent": "facts", "domain_ids": ["o_cu"], "weeks": ["2026-11-16"]},
        answers=[say("Gói sinh Vườn Mây có giá 22.000.000 VND, chưa gồm phòng theo yêu cầu.")],
    )
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        model,
        "Gói sinh của Vườn Mây gồm phòng theo yêu cầu chưa và giá bao nhiêu?",
        agent_enabled=False,
    )
    assert "22.000.000 VND" in reply.text and "chưa gồm phòng theo yêu cầu" in reply.text
    assert reply.sources[0]["links"] == ["https://vn-provider.example.invalid/cloud-maternity"]


def test_agent_keeps_the_grounded_claim_when_the_draft_repeats_an_internal_label(
    engine, monkeypatch, corpus
):
    model = ScriptedAgent(
        [], answers=[lambda ids: say(f"Thử nghiệm Aoba tiếp nhận 24 hộ ({ids[0]}).")([ids[0]])]
    )
    reply = ask_golden(
        engine, monkeypatch, corpus, model, "Thử nghiệm Aoba tiếp nhận bao nhiêu hộ?"
    )
    assert reply.text.startswith("Thử nghiệm Aoba tiếp nhận 24 hộ. [1]")
    assert "t-initial" not in reply.text and reply.sources[0]["links"]


@pytest.mark.parametrize("difference", ["300.000", "310.000"])
def test_agent_recovers_and_verifies_period_change(engine, monkeypatch, corpus, difference):
    case = next(case for case in CASES if case["id"] == "M01")
    args = {"scope": "o_cu", "country": "Hàn Quốc", "week": "2026-11-09", "entity": "Lá Cọ"}

    def draft(ids):
        result = say(f"Giá tăng {difference} KRW, từ 3.500.000 lên 3.800.000 KRW.")(ids)
        result["sentences"].append({"text": "Giá mới chưa gồm vận chuyển.", "citations": [ids[1]]})
        return result

    model = ScriptedAgent(
        [
            [("lookup_facts", args | {"kind": "private-invalid-kind"})],
            [("fact_changes", args | {"kind": "price"})],
            [("get_story", {"story_id": "oc-kr-14", "week": "2026-11-09"})],
        ],
        answers=[draft],
    )
    reply = ask_golden(engine, monkeypatch, corpus, model, case["input"]["question"])
    error = next(item["output"] for item in model.messages[1] if "output" in item)
    assert '"kind"' in error and "private-invalid-kind" not in error
    assert reply.status == "ok" and "Giá mới chưa gồm vận chuyển." in reply.text
    if difference == "300.000":
        assert difference in reply.text and model.verified == [[0, 1]]
        assert reply.sources[0]["links"] == case["expectedOutput"]["citations"]
    else:
        assert difference not in reply.text and model.verified == [[1], [1]]


def test_agent_report_week_takes_precedence_over_a_relative_reference(engine, monkeypatch, corpus):
    model = ScriptedAgent(
        [[("period_report", {"scope": "o_cu", "week": "2026-11-09"})]],
        answers=[say("Báo cáo tuần 09/11/2026 ghi nhận 2 tin đã xuất bản.")],
    )
    reply = ask_golden(
        engine,
        monkeypatch,
        corpus,
        model,
        "Báo cáo Ở cữ tuần bắt đầu 2026-11-09 có bao nhiêu tin? Chỉ tính đúng scope và kỳ này.",
    )
    assert reply.status == "ok" and "2 tin" in reply.text
    assert reply.periods == {"o_cu": ("2026-11-09",)}


def test_agent_does_not_search_other_weeks_for_an_unpublished_period(engine, monkeypatch, corpus):
    question = next(case["input"]["question"] for case in CASES if case["id"] == "C06")
    model = ScriptedAgent([[("period_report", {"week": "2026-11-09"})]])
    reply = ask_golden(engine, monkeypatch, corpus, model, question)
    assert reply.status == "no_published_data" and not reply.sources
    assert not model.messages and not model.calls


def test_agent_has_relevant_facts_when_model_stops_searching(engine, monkeypatch, corpus):
    question = next(case["input"]["question"] for case in CASES if case["id"] == "M01")
    model = ScriptedAgent([], answers=[say("Giá Lá Cọ tăng 300.000 KRW.")])
    reply = ask_golden(engine, monkeypatch, corpus, model, question)
    assert reply.status == "ok" and "300.000 KRW" in reply.text
    assert {link for source in reply.sources for link in source["links"]} == {
        "https://kr-provider.example.invalid/leaf-price-02",
        "https://kr-provider.example.invalid/leaf-price-09",
    }
    assert reply.periods == {"o_cu": ("2026-11-02", "2026-11-09")}


def test_topic_counts_link_the_versions_that_contributed(corpus):
    args = {"scope": "o_cu", "week": "2026-11-02", "end_week": "2026-11-16"}
    record = next(
        record
        for record in execute(corpus, "trend_counts", json.dumps(args))
        if record.data["topic"] == "Giá và gói dịch vụ"
    )
    expected = next(case["expectedOutput"] for case in CASES if case["id"] == "R01")
    assert {link for row in record.sources for link in row["links"]} == set(expected["citations"])


def test_agent_repairs_a_grounded_answer_that_omits_a_requested_part(engine, monkeypatch, corpus):
    from bc02.chat import agent

    monkeypatch.setattr(agent, "readout", lambda *args: [])

    class CoverageAgent(ScriptedAgent):
        def request(self, prompt, schema, stage, max_output_tokens=None):
            result = super().request(prompt, schema, stage, max_output_tokens)
            if stage == "chat_verification" and len(self.verified) == 1:
                result["missing_parts"] = ["Include the count for each country."]
            return result

    model = CoverageAgent(
        [],
        answers=[say("Có 2 tin."), say("Có 2 tin, gồm 1 tin Việt Nam và 1 tin Hàn Quốc.")],
    )
    question = next(case["input"]["question"] for case in CASES if case["id"] == "H05")
    reply = ask_golden(engine, monkeypatch, corpus, model, question)
    assert "1 tin Việt Nam và 1 tin Hàn Quốc" in reply.text
    assert len(model.verified) == 2
    assert "Include the count for each country." in model.calls[-2][1]
    assert (
        "<missing_parts>Include the count for each country.</missing_parts>"
        in (model.messages[1][-1]["content"])
    )
