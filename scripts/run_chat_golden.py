"""Measure the router and agent with the approved model and only synthetic published rows."""

import argparse
import json
import math
import os
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from chat_golden_scores import article_cases, paraphrase_cases, read_jsonl, score
from sqlalchemy import create_engine

from bc02.adapters.clients import FakeEmbeddingClient
from bc02.adapters.openai import OpenAIClient, Pricing
from bc02.chat import assistant, index, store
from bc02.config import load_config
from bc02.db.models import Base
from bc02.environment import load_environment


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=("router", "agent"), required=True)
    parser.add_argument("--ids", nargs="+")
    suite = parser.add_mutually_exclusive_group()
    suite.add_argument("--include-follow-ups", action="store_true")
    suite.add_argument("--paraphrases", action="store_true")
    suite.add_argument("--article-details", action="store_true")
    parser.add_argument("--config-dir", type=Path, default=Path("config"))
    parser.add_argument("--max-spend-usd", type=float)
    parser.add_argument("--temperature", type=float, choices=(0, 0.2))
    parser.add_argument("--adaptive", action="store_true", help="Enable adaptive writing")
    parser.add_argument("--route-need", action="store_true", help="Record router need labels")
    parser.add_argument(
        "--behavior", action="store_true", help="Enable the shared assistant behaviour contract"
    )
    parser.add_argument(
        "--article-focus",
        action="store_true",
        help="Keep selected article as primary context with labelled related stories",
    )
    parser.add_argument("--stream-answer", action="store_true", help="Measure private draft TTFT")
    parser.add_argument("--writer", choices=("gpt-5.4-mini-2026-03-17",))
    parser.add_argument(
        "--model",
        choices=("gpt-4o-mini-2024-07-18", "gpt-5.4-mini", "gpt-5.4-mini-2026-03-17"),
        default="gpt-4o-mini-2024-07-18",
        help="Chat model for every stage; set matching OPENAI_CHAT prices",
    )
    parser.add_argument(
        "--plan", choices=("on", "off"), help="Override chatbot.plan.enabled for a paired run"
    )
    args = parser.parse_args()
    load_environment(args.env_file)
    os.environ["OPENAI_CHAT_MODEL"] = args.model
    os.environ["LANGFUSE_TRACING_ENABLED"] = "false"

    sys.path.insert(0, str(Path("tests").resolve()))
    from chat_golden_fixture import CASES, FIXTURE, SNAPSHOT, snapshot_row

    stories = SNAPSHOT["stories"]
    suite_name = "golden"
    cases = {case["id"]: case for case in CASES}
    if args.include_follow_ups:
        cases |= {case["id"]: case for case in read_jsonl(FIXTURE / "follow_ups.jsonl")}
    if args.paraphrases:
        cases = paraphrase_cases(cases)
        suite_name = "paraphrases"
    if args.article_details:
        story, cases = article_cases()
        stories = [*stories, story]
        suite_name = "article_details"
    if args.ids and set(args.ids) - cases.keys():
        parser.error("Unknown golden case ID")
    ids = list(dict.fromkeys(args.ids or cases))
    rows = [snapshot_row(story) for story in stories if story.get("state") != "held"]
    latest = {
        scope: max(r["week"] for r in rows if r["domain_id"] == scope)
        for scope in {r["domain_id"] for r in rows}
    }
    for row in rows:
        row["current"] = row["week"] == latest[row["domain_id"]]
        row["flag_reasons"] = []
        row["snapshot_published_at"] = (
            datetime.fromisoformat(row["period_at"]) + timedelta(days=6)
        ).isoformat()

    config = load_config(args.config_dir)
    config.pipeline.dashboard.personal_assistant = False
    settings = config.pipeline.chatbot
    settings.agent.enabled = args.mode == "agent"
    if args.plan:
        settings.plan.enabled = args.plan == "on"
    if args.temperature is not None:
        settings.temperature = args.temperature
    if args.adaptive:
        settings.adaptive.enabled = True
    if args.route_need:
        settings.adaptive.route_need = True
    if args.behavior:
        settings.companion.behavior_enabled = True
    if args.article_focus:
        settings.companion.article_focus = True
    version = assistant.answer_version(settings)
    now = datetime.fromisoformat(SNAPSHOT["as_of"])

    def new_client() -> OpenAIClient:
        client = assistant.live_chat_model(config)
        if args.writer:
            client.chat_writer = (
                args.writer,
                Pricing(input_per_million=0.75, output_per_million=4.50),
            )
        client.stream_chat_answer = args.stream_answer
        return client

    model = new_client()
    if not model.chat_pricing.input_per_million or not model.chat_pricing.output_per_million:
        parser.error("Chat model pricing is required to measure and enforce the configured cap")

    embedding = FakeEmbeddingClient()

    def evaluate(case_id: str, db: Path) -> dict:
        engine = create_engine(f"sqlite:///{db.as_posix()}")
        case = cases[case_id]
        item = case["input"]
        session_id = store.new_session(engine, "golden")
        turns = [(turn["role"], turn["text"]) for turn in item.get("prior_turns", [])]
        previous = None
        warmup_cost = 0.0
        try:
            for question in item.get("history_questions", []):
                client = new_client()
                prior = assistant.ask(
                    engine,
                    config,
                    client,
                    embedding,
                    "golden",
                    session_id,
                    question,
                    now=now,
                    demo=True,
                    turns=turns,
                    previous_turn=previous,
                )
                previous = prior.turn or previous
                warmup_cost += prior.cost
                turns.extend((("user", question), ("assistant", prior.text)))
            client = new_client()
            started = perf_counter()
            reply = assistant.ask(
                engine,
                config,
                client,
                embedding,
                "golden",
                session_id,
                item["question"],
                now=now,
                demo=True,
                turns=turns,
                previous_turn=previous,
            )
            latency = perf_counter() - started
            logs = store.answer_logs(engine, session_id)
        finally:
            engine.dispose()
        payload = logs[0].payload if logs else {}
        audit = client.audit
        writing = [event for event in audit if event.get("stage") == "chat_answer"]
        first_output = next(
            (event["first_output_at"] for event in writing if "first_output_at" in event),
            None,
        )
        result = {
            "case_id": case_id,
            "mode": args.mode,
            "prompt_version": version,
            "model": client.chat_model,
            "status": reply.status,
            "intent": reply.intent,
            "need": payload.get("need"),
            "answer": reply.text,
            "sources": reply.sources,
            "periods": reply.periods,
            "latency_ms": round(latency * 1000, 2),
            "draft_ttft_ms": round((first_output - started) * 1000, 2)
            if first_output is not None
            else None,
            "stages": payload.get("stages", []),
            "plan_parts": payload.get("plan_parts"),
            "readout": payload.get("readout", False),
            "tools": payload.get("tools", []),
            "tool_errors": payload.get("tool_errors", []),
            "part_status": payload.get("part_status"),
            "coverage_checks": payload.get("coverage_checks", []),
            "cost_usd": reply.cost,
            # Output tokens of the answer-writing stage only; fake clients report no usage.
            "answer_output_tokens": sum(
                int(event["usage"]["output_tokens"]) for event in writing if "usage" in event
            )
            or None,
            "warmup_cost_usd": warmup_cost,
            "requests": len(audit),
            "choices": list(reply.choices),
            "visual_kind": reply.visual.kind if reply.visual else None,
            "provider_failures": [
                event.get("failure_code", "invalid")
                for event in audit
                if not event.get("valid", True)
            ],
            "provider_failure_stages": [
                event["stage"] for event in audit if not event.get("valid", True)
            ],
        }
        return result | {"scores": score(result, case)}

    metadata = {
        "mode": args.mode,
        "plan": settings.plan.enabled,
        "prompt_version": version,
        "model": model.chat_model,
        "writer_model": args.writer or model.chat_model,
        "stream_answer": args.stream_answer,
        "adaptive": settings.adaptive.enabled,
        "route_need": settings.adaptive.route_need,
        "behavior": settings.companion.behavior_enabled,
        "article_focus": settings.companion.article_focus,
        "as_of": now.isoformat(),
        "case_ids": ids,
        "suite": suite_name,
        "temperature": getattr(settings, "temperature", None),
        "embedding": {"model": embedding.model, "index": "story_docs", "dimensions": 1024},
        "workers": 4,
        "hashes": {
            p: sha256((FIXTURE / p).read_bytes()).hexdigest()
            for p in (
                "dataset.jsonl",
                "snapshot.json",
                "follow_ups.jsonl",
                "paraphrases.jsonl",
                "article_details.json",
            )
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    spent = 0.0
    spend_limit = min(
        settings.max_cost_usd_per_day, args.max_spend_usd or settings.max_cost_usd_per_day
    )
    measured: list[dict] = []
    with (
        args.output.open("x", encoding="utf-8") as output,
        TemporaryDirectory(prefix="golden-", dir=args.output.parent) as directory,
        ThreadPoolExecutor(max_workers=4) as pool,
        patch.object(assistant, "published_rows", return_value=rows),
        patch.object(assistant, "with_trails", side_effect=lambda engine, rows: rows),
        patch.object(index, "published_rows", return_value=rows),
    ):
        template = Path(directory) / "index.db"
        engine = create_engine(f"sqlite:///{template.as_posix()}")
        try:
            Base.metadata.create_all(engine)
            indexed = index.build_index(engine, config, embedding, demo=True)
        finally:
            engine.dispose()
        if indexed["story_docs"] != len({index.story_key(row) for row in rows}):
            raise SystemExit("Evaluation index is incomplete")
        metadata["embedding"]["story_docs"] = indexed["story_docs"]
        output.write(json.dumps({"run": metadata}, ensure_ascii=False) + "\n")
        for offset in range(0, len(ids), 4):
            batch = ids[offset : offset + 4]
            turns_in_batch = sum(
                1 + len(cases[case_id]["input"].get("history_questions", [])) for case_id in batch
            )
            if spent + turns_in_batch * settings.max_cost_usd_per_answer > spend_limit:
                raise SystemExit("Evaluation cost cap reached")
            databases = [Path(directory) / f"{case_id}.db" for case_id in batch]
            for database in databases:
                copyfile(template, database)
            results = list(pool.map(evaluate, batch, databases))
            for result in results:
                spent += result["cost_usd"] + result["warmup_cost_usd"]
                output.write(json.dumps(result, ensure_ascii=False) + "\n")
                print(result["case_id"], result["status"], flush=True)
            output.flush()
            calls = sum(result["requests"] for result in results)
            failures = sum(len(result["provider_failures"]) for result in results)
            if calls and failures == calls:
                raise SystemExit("Provider failed for the entire batch")
            measured.extend(results)
    print(json.dumps(summary(measured), ensure_ascii=False))


def percentile(values: list[float], share: float) -> float:
    """Nearest-rank percentile, so p95 of a small run is an observed latency."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)]


def summary(results: list[dict]) -> dict:
    latency = [result["latency_ms"] for result in results]
    return {
        "answers": len(results),
        "p50_ms": percentile(latency, 0.5) if latency else None,
        "p95_ms": percentile(latency, 0.95) if latency else None,
        "cost_usd": round(sum(result["cost_usd"] for result in results), 6),
        "mean_requests": round(sum(result["requests"] for result in results) / len(results), 2)
        if results
        else None,
        "status": dict(Counter(result["status"] for result in results)),
        "tool_calls": sum(len(result.get("tools", [])) for result in results),
        "tool_errors": sum(len(result.get("tool_errors", [])) for result in results),
    }


if __name__ == "__main__":
    main()
