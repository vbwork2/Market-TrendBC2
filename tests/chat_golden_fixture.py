"""Shared synthetic inputs for the chatbot tests and evaluation runner."""

import json
from pathlib import Path
from typing import Any

FIXTURE = Path(__file__).parent / "fixtures" / "chat_golden" / "v1"
SNAPSHOT = json.loads((FIXTURE / "snapshot.json").read_text(encoding="utf-8"))
CASES = [
    json.loads(line)
    for line in (FIXTURE / "dataset.jsonl").read_text(encoding="utf-8").splitlines()
]
FOLLOW_UPS = [
    json.loads(line)
    for line in (FIXTURE / "follow_ups.jsonl").read_text(encoding="utf-8").splitlines()
]
PARAPHRASES = [
    json.loads(line)
    for line in (FIXTURE / "paraphrases.jsonl").read_text(encoding="utf-8").splitlines()
]
VISUALS = [
    json.loads(line)
    for line in (FIXTURE / "visuals.jsonl").read_text(encoding="utf-8").splitlines()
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
        "flag_reasons": [],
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
