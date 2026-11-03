import json

import httpx
import pytest

from bc02.adapters.clients import enrich
from bc02.adapters.openai import OpenAIClient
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
    }


def responses(*outputs: dict):
    calls: list[dict] = []

    def handle(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        calls.append(payload)
        assert payload["tools"] == [] and payload["store"] is False
        body = {
            "status": "completed",
            "model": "test-model",
            "usage": {"input_tokens": 100, "output_tokens": 50},
            "output": [
                {
                    "type": "message",
                    "content": [
                        {"type": "output_text", "text": json.dumps(outputs[len(calls) - 1])}
                    ],
                }
            ],
        }
        return httpx.Response(200, json=body)

    return handle, calls


@pytest.fixture
def openai_env(monkeypatch) -> None:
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
    with pytest.raises(ValueError, match="Topics"):
        run(handler)
