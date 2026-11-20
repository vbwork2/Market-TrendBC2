"""Validate the synthetic benchmark and its tool and policy reference checks offline."""

import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from test_chat import say
from test_chat_agent import ScriptedAgent

from bc02.adapters.clients import FakeEmbeddingClient
from bc02.chat import assistant, store
from bc02.chat.guard import mask_pii, refusal_kind
from bc02.chat.tools import TOOLS, PublishedCorpus, execute
from bc02.config import load_config

FIXTURE = Path(__file__).parent / "fixtures" / "chat_golden" / "v1"
SNAPSHOT = json.loads((FIXTURE / "snapshot.json").read_text(encoding="utf-8"))
CASES = [
    json.loads(line)
    for line in (FIXTURE / "dataset.jsonl").read_text(encoding="utf-8").splitlines()
]


def snapshot_row(story: dict[str, Any]) -> dict[str, Any]:
    fields = story.copy()
    trail = []
    for host, slug, role, language, published in fields.pop("sources"):
        host = f"{host}.example.invalid"
        trail.append(
            {
                "host": host,
                "source": host,
                "url": f"https://{host}/{slug}",
                "role": role,
                "language": language,
                "stream": "social_community" if role == "community" else "web_crawl",
                "published_at": published,
            }
        )
    links = [step["url"] for step in trail]
    claim_texts = fields.pop("claim_texts", [])
    contradiction = fields.pop("contradiction", None)
    week = story["week"]
    published_date = next(
        step["published_at"][:10] for step in trail if step["published_at"] is not None
    )
    return {
        "run_id": f"gold-{week}",
        "period_at": f"{week}T00:00:00+07:00",
        "period_executed_at": f"{week}T00:00:00+07:00",
        "published_date": published_date,
        "collected_date": published_date,
        "links": links,
        "trail": trail,
        "language": trail[0]["language"],
        "dimension": "thi_truong_chuyen_mon",
        "independent_sources": 1,
        "flags": [],
        "topics": [],
        "facts": [],
        "highlights": [],
        "product_specs": [],
        "selected": True,
        "score": 0.5,
        "claims": [
            {"field": "Số phòng mở rộng", "text": claim, "source_url": link}
            for claim, link in zip(claim_texts, links, strict=bool(claim_texts))
        ],
        "contradictions": []
        if contradiction is None
        else [
            {
                "field": contradiction[0],
                "values": [
                    {"value": value, "source_url": link}
                    for value, link in zip(contradiction[1], links, strict=True)
                ],
            }
        ],
    } | fields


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


def ask_golden(engine, monkeypatch, corpus, model, question):
    monkeypatch.setattr(assistant, "published_rows", lambda *args, **kwargs: corpus.rows)
    monkeypatch.setattr(assistant, "with_trails", lambda engine, rows: rows)
    config = corpus.config.model_copy(deep=True)
    config.pipeline.chatbot.agent.enabled = True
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
    )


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
