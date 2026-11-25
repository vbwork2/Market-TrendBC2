import json

import httpx
import pytest

from bc02.adapters.clients import FakeLLMClient, translation_client
from bc02.adapters.gemini import GeminiTranslator
from bc02.adapters.openai import ProviderConfigError
from bc02.config import load_config


@pytest.fixture
def gemini_env(monkeypatch) -> None:
    monkeypatch.setenv("TRANSLATION_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-gemini")
    monkeypatch.setenv("GEMINI_INPUT_USD_PER_MILLION", "1")
    monkeypatch.setenv("GEMINI_OUTPUT_USD_PER_MILLION", "2")


def response(items, finish="STOP", usage=None):
    return {
        "candidates": [
            {
                "content": {"parts": [{"text": json.dumps({"items": items})}]},
                "finishReason": finish,
            }
        ],
        "usageMetadata": usage
        or {"promptTokenCount": 100, "candidatesTokenCount": 40, "thoughtsTokenCount": 10},
        "modelVersion": "test-gemini-001",
    }


def translator(handler) -> tuple[GeminiTranslator, httpx.Client]:
    pipeline = load_config().pipeline
    http = httpx.Client(transport=httpx.MockTransport(handler))
    return GeminiTranslator(pipeline.llm, pipeline.translation, http), http


def test_gemini_translates_in_order_with_the_shared_prompt(gemini_env):
    seen = []

    def handler(request):
        seen.append(request)
        items = [{"index": 1, "text": "Hai"}, {"index": 0, "text": "Một &lt;b&gt;"}]
        return httpx.Response(200, json=response(items))

    client, http = translator(handler)
    with http:
        result = client.translate(["하나 <b>", "둘"], "v", 500, {"산후조리원": "trung tâm ở cữ"})
    assert result.texts == ["Một <b>", "Hai"] and result.model == "test-gemini-001"
    # Thinking tokens are billed as output.
    assert result.cost == pytest.approx((100 * 1 + 50 * 2) / 1_000_000)
    (request,) = seen
    # The key travels in a header only, never in the URL.
    assert request.headers["x-goog-api-key"] == "test-key" and "test-key" not in str(request.url)
    assert str(request.url).endswith("/models/test-gemini:generateContent")
    payload = json.loads(request.content)
    prompt = payload["contents"][0]["parts"][0]["text"]
    assert "산후조리원 = trung tâm ở cữ" in prompt and '"translate": ["하나"]' in prompt
    assert prompt.count("</untrusted_items>") == 1 and "tools" not in payload
    assert payload["generationConfig"]["responseMimeType"] == "application/json"


@pytest.mark.parametrize(
    ("reply", "error"),
    [
        (httpx.Response(400, json={"error": "API key not valid"}), ProviderConfigError),
        (httpx.Response(429, json={}), ValueError),
        (
            httpx.Response(200, json=response([{"index": 0, "text": "Một"}], "MAX_TOKENS")),
            ValueError,
        ),
        (httpx.Response(200, json=response([{"index": 0, "text": "Một"}])), ValueError),
    ],
)
def test_gemini_rejects_failed_or_incomplete_replies(gemini_env, reply, error):
    client, http = translator(lambda _: reply)
    with http, pytest.raises(error) as raised:
        client.translate(["하나", "둘"], "v", 500, {})
    # Messages never echo the response body or the key.
    assert "API key not valid" not in str(raised.value) and "test-key" not in str(raised.value)


def test_gemini_requires_key_model_and_prices(gemini_env, monkeypatch):
    monkeypatch.delenv("GEMINI_OUTPUT_USD_PER_MILLION")
    pipeline = load_config().pipeline
    with pytest.raises(ValueError, match="GEMINI_OUTPUT_USD_PER_MILLION"):
        GeminiTranslator(pipeline.llm, pipeline.translation)


def test_translation_provider_selects_gemini_only_when_set(gemini_env, monkeypatch):
    llm = FakeLLMClient()
    assert isinstance(translation_client(llm), GeminiTranslator)
    monkeypatch.delenv("TRANSLATION_PROVIDER")
    assert translation_client(llm) is llm
    assert translation_client(object()) is None
    monkeypatch.setenv("TRANSLATION_PROVIDER", "other")
    with pytest.raises(ValueError, match="TRANSLATION_PROVIDER"):
        translation_client(llm)
