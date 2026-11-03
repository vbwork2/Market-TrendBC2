import json
import math

import httpx
import pytest

from bc02.adapters.bge import BGEClient, check_connection
from bc02.config import load_config


@pytest.mark.parametrize("payload", [[], {}, [[0.0] * 10], [["invalid"] * 1024]])
def test_embedding_rejects_malformed_vectors(monkeypatch, payload):
    monkeypatch.setenv("BGE_M3_URL", "https://embedding.example.invalid")
    with (
        httpx.Client(
            transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload))
        ) as http,
        pytest.raises(ValueError),
    ):
        BGEClient(http).embed("test")


def test_embedding_rejects_non_finite_values(monkeypatch):
    monkeypatch.setenv("BGE_M3_URL", "https://embedding.example.invalid")
    payload = json.dumps([[math.inf] * 1024])
    with (
        httpx.Client(
            transport=httpx.MockTransport(lambda request: httpx.Response(200, text=payload))
        ) as http,
        pytest.raises(ValueError, match="non-finite"),
    ):
        BGEClient(http).embed("test")


def test_connection_check_uses_real_protocol_and_fixed_input(monkeypatch):
    import bc02.adapters.bge as adapter

    monkeypatch.setenv("EMBEDDING_PROVIDER", "bge_m3")
    monkeypatch.setenv("BGE_M3_URL", "https://embedding.example.invalid")
    requests = []

    def handle(request):
        requests.append(request)
        assert request.url.path == "/embed"
        assert json.loads(request.content) == {"inputs": "BC02 embedding connection check"}
        return httpx.Response(200, json=[[0.0] * 1024])

    client_type = httpx.Client

    class OfflineHTTP(client_type):
        def __init__(self, **kwargs):
            super().__init__(transport=httpx.MockTransport(handle))

    monkeypatch.setattr(adapter.httpx, "Client", OfflineHTTP)
    assert check_connection(load_config()) == {
        "ok": True,
        "model": "BAAI/bge-m3",
        "dimensions": 1024,
    }
    assert len(requests) == 1


def test_connection_check_does_not_use_fake_provider(monkeypatch):
    monkeypatch.setenv("EMBEDDING_PROVIDER", "fake")
    with pytest.raises(ValueError, match="bge_m3"):
        check_connection(load_config())
