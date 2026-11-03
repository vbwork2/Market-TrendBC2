"""Self-hosted BGE-M3 using the Text Embeddings Inference /embed endpoint."""

import os

import httpx


class BGEClient:
    model = "BAAI/bge-m3"

    def __init__(self, http: httpx.Client | None = None) -> None:
        self.url = os.getenv("BGE_M3_URL", "")
        if not self.url:
            raise ValueError("BGE_M3_URL is required for live embeddings")
        self.http = http

    def embed(self, text: str) -> list[float]:
        if self.http is None:
            with httpx.Client(timeout=120) as http:
                response = http.post(self.url.rstrip("/") + "/embed", json={"inputs": text})
        else:
            response = self.http.post(self.url.rstrip("/") + "/embed", json={"inputs": text})
        response.raise_for_status()
        vector = [float(value) for value in response.json()[0]]
        if len(vector) != 1024:
            raise ValueError("BGE-M3 must return 1024 dimensions")
        return vector
