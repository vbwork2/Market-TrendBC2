"""Self-hosted BGE-M3 using the Text Embeddings Inference /embed endpoint."""

import math
import os
from typing import Any

import httpx

from bc02.config import Configuration
from bc02.observability import observation


class BGEClient:
    model = "BAAI/bge-m3"

    def __init__(self, http: httpx.Client | None = None) -> None:
        self.url = os.getenv("BGE_M3_URL", "")
        if not self.url:
            raise ValueError("BGE_M3_URL is required for live embeddings")
        self.http = http

    def embed(self, text: str) -> list[float]:
        with observation("bge-m3.embed", kind="embedding", model=self.model) as embedding:
            vector = self._embed(text)
            embedding.update(output={"dimensions": len(vector)})
            return vector

    def _embed(self, text: str) -> list[float]:
        if self.http is None:
            with httpx.Client(timeout=120) as http:
                response = http.post(self.url.rstrip("/") + "/embed", json={"inputs": text})
        else:
            response = self.http.post(self.url.rstrip("/") + "/embed", json={"inputs": text})
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, list) or len(payload) != 1 or not isinstance(payload[0], list):
            raise ValueError("BGE-M3 must return one vector")
        try:
            vector = [float(value) for value in payload[0]]
        except (TypeError, ValueError):
            raise ValueError("BGE-M3 returned invalid vector values") from None
        if len(vector) != 1024:
            raise ValueError("BGE-M3 must return 1024 dimensions")
        if not all(math.isfinite(value) for value in vector):
            raise ValueError("BGE-M3 returned non-finite values")
        return vector


def check_connection(config: Configuration) -> dict[str, Any]:
    """Use a short, fixed input to validate the configured real embedding service."""
    if os.getenv("EMBEDDING_PROVIDER") != "bge_m3":
        raise ValueError("Set EMBEDDING_PROVIDER=bge_m3")
    vector = BGEClient().embed("BC02 embedding connection check")
    dimensions = config.pipeline.embedding["dimensions"]
    if len(vector) != dimensions:
        raise ValueError("Embedding dimension mismatch")
    return {"ok": True, "model": BGEClient.model, "dimensions": len(vector)}
