import json
from hashlib import sha256
from uuid import uuid4

import httpx
import pytest
from langfuse import Langfuse
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from test_chat import published  # noqa: F401
from test_openai import (
    EVIDENCE,
    draft,
    openai_env,  # noqa: F401
    responses,
    run,
)

from bc02 import observability
from bc02.adapters.bge import BGEClient
from bc02.adapters.clients import FakeEmbeddingClient
from bc02.adapters.openai import OpenAIClient, ProviderConfigError
from bc02.chat import store
from bc02.chat.assistant import Route, ask
from bc02.config import load_config


@pytest.fixture
def traces(monkeypatch):
    monkeypatch.setenv("LANGFUSE_TRACING_ENABLED", "true")
    monkeypatch.setenv("LANGFUSE_SAMPLE_RATE", "1")
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    client = Langfuse(
        public_key=f"pk-lf-fixture-{uuid4()}",
        secret_key="sk-lf-fixture",
        base_url="http://langfuse.invalid",
        tracer_provider=provider,
        span_exporter=exporter,
        should_export_span=observability.export_bc02_span,
        tracing_enabled=True,
    )
    monkeypatch.setattr(observability, "_client", lambda: client)
    try:
        yield client, exporter, provider
    finally:
        client.shutdown()
        provider.shutdown()


def test_chat_turn_exports_nested_metadata_without_conversation_content(
    openai_env,  # noqa: F811
    published,  # noqa: F811
    traces,
    monkeypatch,
):
    client, exporter, provider = traces
    monkeypatch.setenv("OPENAI_CHAT_INPUT_USD_PER_MILLION", "3")
    monkeypatch.setenv("OPENAI_CHAT_OUTPUT_USD_PER_MILLION", "4")
    question, user = "Cụm từ riêng tư về ở cữ", "private-user-name"
    response_text = "private-route-result"

    def respond(request):
        assert question in json.loads(request.content)["input"]
        route = Route(
            intent="out_of_scope",
            domain_ids=[],
            weeks=[],
            countries=[],
            search_query=response_text,
            remember=[],
        )
        return httpx.Response(
            200,
            json={
                "model": "fixture-model-revision",
                "status": "completed",
                "usage": {"input_tokens": 120, "output_tokens": 80},
                "output": [
                    {
                        "type": "message",
                        "content": [
                            {"type": "output_text", "text": route.model_dump_json()},
                        ],
                    }
                ],
            },
        )

    config = load_config()
    version = config.pipeline.chatbot.prompt_version
    settings = config.pipeline.llm.model_copy(update={"prompt_version": version})
    session = store.new_session(published, user)
    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        reply = ask(
            published,
            config,
            OpenAIClient(settings, http),
            FakeEmbeddingClient(),
            user,
            session,
            question,
        )
    with provider.get_tracer("other-library").start_as_current_span("bc02.unrelated"):
        pass
    client.flush()

    assert reply.status == "policy_refusal"
    spans = {span.name: span for span in exporter.get_finished_spans()}
    assert set(spans) == {"bc02.chat.turn", "bc02.openai.chat_route"}
    root, generation = spans["bc02.chat.turn"], spans["bc02.openai.chat_route"]
    assert generation.parent.span_id == root.context.span_id
    assert (
        root.attributes["session.id"]
        == generation.attributes["session.id"]
        == sha256(session.encode()).hexdigest()
    )
    assert generation.attributes["langfuse.observation.type"] == "generation"
    assert generation.attributes["langfuse.observation.model.name"] == "fixture-model-revision"
    assert generation.attributes["langfuse.version"] == version
    assert json.loads(generation.attributes["langfuse.observation.usage_details"]) == {
        "input": 120,
        "output": 80,
    }
    assert json.loads(generation.attributes["langfuse.observation.cost_details"])[
        "total"
    ] == pytest.approx(0.00068)
    wire = "\n".join(span.to_json() for span in spans.values())
    for secret in (question, response_text, user, session, "test-key", "Authorization"):
        assert secret not in wire
    assert all("langfuse.observation.input" not in span.attributes for span in spans.values())


def test_provider_errors_export_codes_and_preserve_application_errors(
    openai_env,  # noqa: F811
    traces,
    monkeypatch,
):
    client, exporter, _ = traces
    monkeypatch.setenv("BGE_M3_URL", "https://private-embedding.invalid")

    def reject(request):
        if request.url.host == "api.openai.com":
            return httpx.Response(401, text="private-provider-body")
        raise httpx.ConnectError("private-embedding-error")

    with httpx.Client(transport=httpx.MockTransport(reject)) as http:
        model = OpenAIClient(load_config().pipeline.llm, http)
        with pytest.raises(ProviderConfigError, match="HTTP 401"):
            model.request("private-prompt", Route, "chat_route")
        with pytest.raises(httpx.ConnectError, match="private-embedding-error"):
            BGEClient(http).embed("private-embedding-input")
    client.flush()

    spans = {span.name: span for span in exporter.get_finished_spans()}
    assert (
        spans["bc02.openai.chat_route"].attributes["langfuse.observation.status_message"]
        == "http_401"
    )
    embedding = spans["bc02.bge-m3.embed"]
    assert embedding.attributes["langfuse.observation.type"] == "embedding"
    assert embedding.attributes["langfuse.observation.level"] == "ERROR"
    assert all(not span.events and "private-" not in span.to_json() for span in spans.values())


def test_enrichment_traces_semantic_rejections_by_scope_without_draft_text(
    openai_env,  # noqa: F811
    traces,
):
    client, exporter, _ = traces
    pack = load_config().domains[0]
    candidate = draft(list(pack.topics)[:1])
    rejection = {
        "supported": False,
        "reason": "private-verifier-reason",
        "evidence": [EVIDENCE],
        "checks": [{"claim_index": 0, "supported": False, "error_kind": "number"}],
    }
    handler, _ = responses(candidate, rejection)
    with pytest.raises(ValueError, match="verification rejected"):
        run(handler)
    client.flush()

    spans = exporter.get_finished_spans()
    attempts = [span for span in spans if span.name == "bc02.pipeline.enrichment_attempt"]
    assert len(attempts) == 2
    for attempt, span in enumerate(attempts):
        assert json.loads(span.attributes["langfuse.observation.metadata.scope"]) == pack.domain_id
        assert json.loads(span.attributes["langfuse.observation.metadata.attempt"]) == attempt
        assert span.attributes["langfuse.observation.status_message"] == "verification_rejected"
    assert sum(span.name == "bc02.openai.verification" for span in spans) == 2
    assert all("private-verifier-reason" not in span.to_json() for span in spans)
    assert all("langfuse.observation.input" not in span.attributes for span in spans)


def test_tracing_is_opt_in_and_fails_open(monkeypatch):
    def unexpected_client():
        pytest.fail("Tracing initialized while disabled")

    monkeypatch.setattr(observability, "_client", unexpected_client)
    with observability.observation("disabled") as disabled:
        assert disabled.span is None

    class UnavailableClient:
        def start_as_current_observation(self, **kwargs):
            raise RuntimeError("exporter unavailable")

    monkeypatch.setenv("LANGFUSE_TRACING_ENABLED", "true")
    monkeypatch.setattr(observability, "_client", lambda: UnavailableClient())
    with observability.observation("unavailable") as unavailable:
        assert unavailable.span is None
        unavailable.update(output={"ok": True})
