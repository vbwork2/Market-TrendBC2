import copy
import json

import httpx
import pytest

from bc02.adapters.clients import enrich
from bc02.adapters.openai import ConnectionCheck, OpenAIClient, Pricing, check_connection
from bc02.config import load_config
from bc02.fixtures import TEXT

URL = "https://fixture.invalid/a"
EVIDENCE = TEXT.split("\n", 1)[0]


def draft(topics: list[str]) -> dict:
    return {
        "title": "Tin",
        "summary": "Tóm tắt",
        "evidence": EVIDENCE,
        "source_url": URL,
        "dimension": "dich_vu_moi",
        "relevance": 2,
        "country": "[Chưa có thông tin]",
        "topics": topics,
        "flags": [],
        "review_reasons": [],
        "facts": [],
        "product_specs": [],
        "highlights": [],
        "contradictions": [],
        "seeding_urls": [],
        "claims": [
            {"field": "summary", "text": "Tóm tắt", "source_url": URL, "evidence": EVIDENCE}
        ],
    }


def responses(*outputs: dict):
    calls: list[dict] = []

    def handle(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        calls.append(payload)
        assert payload["tools"] == [] and payload["store"] is False
        # Outputs repeat in order, so a rejected draft is rejected again on its repair attempt.
        output = copy.deepcopy(outputs[(len(calls) - 1) % len(outputs)])
        if payload["text"]["format"]["name"] in {"Content", "SegmentContent"}:
            block = (
                payload["input"]
                .split("<untrusted_document>", 1)[1]
                .split("</untrusted_document>", 1)[0]
            )
            try:
                table = json.loads(block)
            except ValueError:
                table = {}

            def evidence_ids(value):
                if isinstance(value, dict):
                    if "evidence" in value and isinstance(value["evidence"], str):
                        quote = value["evidence"]
                        for url, segments in table.items():
                            if isinstance(segments, dict) and (
                                not value.get("source_url") or value["source_url"] == url
                            ):
                                match = next(
                                    (key for key, text in segments.items() if quote in text), None
                                )
                                if match:
                                    value["evidence"] = match
                                    break
                    for item in value.values():
                        evidence_ids(item)
                elif isinstance(value, list):
                    for item in value:
                        evidence_ids(item)

            evidence_ids(output)
        if payload["text"]["format"]["name"] in {"ClaimVerification", "SegmentClaimVerification"}:
            output = {
                **output,
                "checks": output.get(
                    "checks", [{"claim_index": 0, "supported": True, "error_kind": "none"}]
                ),
            }
        body = {
            "status": "completed",
            "model": "test-model",
            "usage": {"input_tokens": 100, "output_tokens": 50},
            "output": [
                {
                    "type": "message",
                    "content": [{"type": "output_text", "text": json.dumps(output)}],
                }
            ],
        }
        return httpx.Response(200, json=body)

    return handle, calls


@pytest.fixture
def openai_env(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    monkeypatch.setenv("OPENAI_INPUT_USD_PER_MILLION", "1")
    monkeypatch.setenv("OPENAI_OUTPUT_USD_PER_MILLION", "2")


def run(handler):
    config = load_config()
    pack = config.domains[0]
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = OpenAIClient(config.pipeline.llm, http)
        return enrich(client, TEXT, pack, URL, "Rubric")


def test_verification_pass_marks_result_verified(openai_env) -> None:
    pack = load_config().domains[0]
    topic = next(iter(pack.topics))
    verdict = {"supported": True, "reason": "ok", "evidence": [EVIDENCE]}
    handler, calls = responses(draft([topic]), verdict)
    result = run(handler)
    assert result.verified and result.topics == [topic]
    assert result.model == "test-model" and result.cost > 0
    assert len(calls) == 2 and "<untrusted_draft>" in calls[1]["input"]
    assert "Topics:" in calls[0]["input"]


@pytest.mark.parametrize(
    "verdict",
    [
        {"supported": False, "reason": "invented price", "evidence": [EVIDENCE]},
        {"supported": True, "reason": "ok", "evidence": ["quote not in the article"]},
        {"supported": True, "reason": "ok", "evidence": []},
    ],
)
def test_verification_rejects_unsupported_drafts(openai_env, verdict) -> None:
    topic = next(iter(load_config().domains[0].topics))
    handler, _ = responses(draft([topic]), verdict)
    with pytest.raises(ValueError, match="verification"):
        run(handler)


def test_topics_outside_domain_pack_are_rejected(openai_env) -> None:
    verdict = {"supported": True, "reason": "ok", "evidence": [EVIDENCE]}
    handler, _ = responses(draft(["invented_topic"]), verdict)
    # The scope-restricted response schema rejects the draft before local checks.
    with pytest.raises(ValueError, match="held for review"):
        run(handler)


def test_verification_audit_distinguishes_missing_claim_indices(openai_env) -> None:
    config = load_config()
    pack = config.domains[0]
    handler, _ = responses(
        draft([next(iter(pack.topics))]),
        {"supported": True, "reason": "ok", "evidence": [EVIDENCE], "checks": []},
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = OpenAIClient(config.pipeline.llm, http)
        with pytest.raises(ValueError, match="omitted or duplicated"):
            enrich(client, TEXT, pack, URL, "Rubric")
    assert client.audit[-1]["failure_code"] == "invalid_claim_indices"


def test_extraction_audit_identifies_output_token_limit(openai_env) -> None:
    config = load_config()
    pack = config.domains[0]
    response = {
        "status": "incomplete",
        "incomplete_details": {"reason": "max_output_tokens"},
        "usage": {"input_tokens": 100, "output_tokens": config.pipeline.llm.max_output_tokens},
    }
    with httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=response))
    ) as http:
        client = OpenAIClient(config.pipeline.llm, http)
        with pytest.raises(ValueError, match="extraction failed"):
            enrich(client, TEXT, pack, URL, "Rubric")
    assert client.audit[-1]["failure_code"] == "output_token_limit"


@pytest.mark.parametrize("completed", [False, True])
def test_chat_writer_stream_uses_only_the_validated_terminal_response(
    openai_env, monkeypatch, completed
):
    monkeypatch.setenv("OPENAI_CHAT_MODEL", "router-model")

    def handler(request):
        payload = json.loads(request.content)
        assert payload["store"] is False and payload["tools"] == []
        data = {
            "status": "completed",
            "usage": {"input_tokens": 100, "output_tokens": 50},
            "output": [
                {"type": "message", "content": [{"type": "output_text", "text": '{"ok":true}'}]}
            ],
        }
        if payload["model"] == "router-model":
            assert "stream" not in payload and "reasoning" not in payload
            return httpx.Response(200, json=data)
        assert payload["model"] == "writer-model" and payload["stream"] is True
        assert payload["reasoning"] == {"effort": "none"}
        events = [
            {"type": "response.output_text.delta", "delta": "unverified draft"},
        ]
        if completed:
            events.append({"type": "response.completed", "response": data})
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            text="".join(f"data: {json.dumps(event)}\n\n" for event in events),
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = OpenAIClient(load_config().pipeline.llm, http)
        client.chat_writer = (
            "writer-model",
            Pricing(input_per_million=0.75, output_per_million=4.5),
        )
        client.stream_chat_answer = True
        assert client.request("check", ConnectionCheck, "chat_verification") == {"ok": True}
        assert "first_output_at" not in client.audit[-1]
        if completed:
            assert client.request("write", ConnectionCheck, "chat_answer") == {"ok": True}
            assert client.audit[-1]["cost"] == pytest.approx(0.0003)
        else:
            with pytest.raises(ValueError, match="held for review"):
                client.request("write", ConnectionCheck, "chat_answer")
            assert client.audit[-1]["failure_code"] == "stream_incomplete"
        assert client.audit[-1]["first_output_at"] > 0
        assert client.audit[-1]["valid"] == completed
        assert "unverified draft" not in repr(client.audit)


def test_connection_check_uses_one_bounded_call_and_persists_safe_audit(openai_env, tmp_path):
    settings = load_config().pipeline.llm
    settings.check_output_dir = tmp_path
    handler, calls = responses({"ok": True})
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        report = check_connection(settings, http)
    assert report["ok"] is True and report["model"] == "test-model"
    assert report["cost_usd"] > 0 and report["usage"]["input_tokens"] == 100
    assert len(calls) == 1 and calls[0]["max_output_tokens"] == settings.check_max_output_tokens
    audit = next(tmp_path.glob("*.json")).read_text(encoding="utf-8")
    assert json.loads(audit) == report
    assert "test-key" not in audit and settings.check_prompt not in audit


@pytest.mark.parametrize("status", [401, 403, 404, 429, 500])
def test_connection_check_reports_status_without_response_secrets(openai_env, tmp_path, status):
    settings = load_config().pipeline.llm
    settings.check_output_dir = tmp_path
    with (
        httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(status, text="test-key private source text")
            )
        ) as http,
        pytest.raises(ValueError, match=f"HTTP {status}") as error,
    ):
        check_connection(settings, http)
    audit = next(tmp_path.glob("*.json")).read_text(encoding="utf-8")
    report = json.loads(audit)
    assert report["ok"] is False and report["http_status"] == status
    # Settings errors (key, permission, model) are not billed, so their reservation is released.
    assert report["cost_usd"] is None
    assert (report["reserved_cost_usd"] == 0) == (status in {401, 403, 404})
    assert "test-key" not in str(error.value) + audit
    assert "private source text" not in str(error.value) + audit


def test_connection_check_rejects_fake_provider_before_http(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_PROVIDER", "fake")
    settings = load_config().pipeline.llm
    settings.check_output_dir = tmp_path
    with pytest.raises(ValueError, match="never uses a fake"):
        check_connection(settings)
    assert not list(tmp_path.glob("*.json"))


def test_connection_check_rejects_missing_key_without_network(openai_env, monkeypatch, tmp_path):
    monkeypatch.delenv("OPENAI_API_KEY")
    settings = load_config().pipeline.llm
    settings.check_output_dir = tmp_path
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        check_connection(settings)
    assert not list(tmp_path.glob("*.json"))


def test_connection_check_does_not_accept_false_success(openai_env, tmp_path):
    settings = load_config().pipeline.llm
    settings.check_output_dir = tmp_path
    handler, _ = responses({"ok": False})
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        with pytest.raises(ValueError, match="ok=false"):
            check_connection(settings, http)
    assert json.loads(next(tmp_path.glob("*.json")).read_text())["ok"] is False
