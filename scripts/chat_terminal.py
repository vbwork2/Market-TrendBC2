"""Ask the Trợ lý questions in a terminal, with the same answer path as the dashboard.

Usage (from the project root, Docker postgres and bge-m3 running):
    .venv\\Scripts\\python.exe scripts\\chat_terminal.py
    .venv\\Scripts\\python.exe scripts\\chat_terminal.py --file questions.txt

Every answer calls the real chat model (about 0.01-0.03 USD). The database connection is
read-only and answer logs and memory writes are skipped, so testing here leaves no trace on
the dashboard. Each answer is appended to data/chat-terminal/<start time>.jsonl with the
settings it used, so variants can be compared before one is applied to config/pipeline.yaml.

Commands inside the prompt:
    /new                 start a new conversation (forget follow-up context)
    /again               ask the last question again, to see how much answers vary
    /set name=value      change a chatbot setting for this session only, e.g.
                         /set brief_layout=false  or  /set story_context_facts=0
    /show                list the settings that /set can change and their values
    /sources             show the sources of the last answer in full
    /quit                leave

Model options (this session only; .env and the dashboard keep their model):
    --chat-model NAME    every chatbot stage (route, relevance, answer, verification)
    --writer NAME        only the answer writer; the other stages keep OPENAI_CHAT_MODEL
Prices come from KNOWN_PRICES or --price IN,OUT (USD per 1M tokens) so the caps still hold.
"""

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from time import perf_counter
from typing import Any
from unittest.mock import patch

# Run from any folder, also when the venv lacks the editable install of bc02.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.chdir(ROOT)

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from bc02.adapters.clients import embedding_client  # noqa: E402
from bc02.adapters.openai import Pricing  # noqa: E402
from bc02.chat import assistant, store  # noqa: E402
from bc02.chat.commands import STATUS as COMMAND_STATUS  # noqa: E402
from bc02.chat.conversation import TurnState  # noqa: E402
from bc02.chat.guard import mask_pii  # noqa: E402
from bc02.config import load_config  # noqa: E402
from bc02.dashboard.repository import published_rows, with_trails  # noqa: E402
from bc02.environment import load_environment  # noqa: E402

USER = "terminal-test"
# Standard prices per 1M input and output tokens, checked on developers.openai.com 26/11/2026.
KNOWN_PRICES = {"gpt-5.5": (5.0, 30.0), "gpt-5.4": (2.5, 15.0), "gpt-5.4-mini": (0.75, 4.5)}
OUTPUT = Path("data/chat-terminal")


def settings_of(config: Any) -> dict[str, Any]:
    """Scalar chatbot and companion settings that /set may change."""
    chat = config.pipeline.chatbot
    found: dict[str, Any] = {}
    for owner, prefix in (
        (chat, ""),
        (chat.companion, ""),
        (chat.adaptive, "adaptive."),
        (chat.plan, "plan."),
        (chat.agent, "agent."),
    ):
        for name, value in owner:
            if isinstance(value, bool | int | float | str) and f"{prefix}{name}" not in found:
                found[f"{prefix}{name}"] = value
    return found


def set_setting(config: Any, assignment: str) -> str:
    name, _, raw = assignment.partition("=")
    name, raw = name.strip(), raw.strip()
    chat = config.pipeline.chatbot
    owner_name, _, field = name.rpartition(".")
    owners = [getattr(chat, owner_name)] if owner_name else [chat.companion, chat]
    for owner in owners:
        if field in type(owner).model_fields:
            current = getattr(owner, field)
            if isinstance(current, bool):
                value: Any = raw.lower() in {"1", "true", "on", "yes"}
            elif isinstance(current, int):
                value = int(raw)
            elif isinstance(current, float):
                value = float(raw)
            else:
                value = raw
            setattr(owner, field, value)
            return f"{name} = {value!r}"
    return f"Không có setting {name}. Gõ /show để xem danh sách."


def source_line(source: dict[str, Any]) -> str:
    if source["kind"] == "fact":
        return f"[{source['n']}] {source['title']}: {str(source.get('text', ''))[:160]}"
    details = [
        str(source.get("published_date") or ""),
        "Cần kiểm tra: " + "; ".join(source["flags"]) if source.get("flags") else "",
        str(source.get("url") or ""),
    ]
    return f"[{source['n']}] {source['title']} · " + " · ".join(item for item in details if item)


def snapshot_digest(rows: list[dict[str, Any]]) -> str:
    """Identify the published content used in a run independently of database row order."""
    hashes = sorted(
        hashlib.sha256(json.dumps(row, sort_keys=True, default=str).encode()).digest()
        for row in rows
    )
    return hashlib.sha256(b"".join(hashes)).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--file", type=Path, help="one question per line; # starts a comment")
    parser.add_argument("--cap", type=float, default=0.50, help="stop after this many USD")
    parser.add_argument("--chat-model", help="model for every chatbot stage")
    parser.add_argument("--writer", help="model for the answer writer only")
    parser.add_argument("--price", help="IN,OUT USD per 1M tokens for a model not in the table")
    args = parser.parse_args()
    if args.chat_model and args.writer:
        parser.error("Chọn một trong --chat-model hoặc --writer")
    chosen = args.chat_model or args.writer
    price: tuple[float, float] | None = None
    if chosen:
        if args.price:
            first, _, second = args.price.partition(",")
            price = (float(first), float(second))
        elif chosen in KNOWN_PRICES:
            price = KNOWN_PRICES[chosen]
        else:
            parser.error(f"Không có giá cho {chosen}; thêm --price IN,OUT")
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    load_environment()
    if args.chat_model and price:
        # live_chat_model reads these when it builds each client.
        os.environ["OPENAI_CHAT_MODEL"] = args.chat_model
        os.environ["OPENAI_CHAT_INPUT_USD_PER_MILLION"] = str(price[0])
        os.environ["OPENAI_CHAT_OUTPUT_USD_PER_MILLION"] = str(price[1])
    if (cert := os.environ.get("SSL_CERT_FILE")) and not Path(cert).is_file():
        os.environ.pop("SSL_CERT_FILE")
    os.environ["LANGFUSE_TRACING_ENABLED"] = "false"
    if not os.environ.get("BGE_M3_URL"):
        os.environ["BGE_M3_URL"] = "http://127.0.0.1:8080"
    # The .env URL names the compose host; the same database is published on localhost.
    url = make_url(os.environ["DATABASE_URL"]).set(host="127.0.0.1", port=5432)
    engine = create_engine(
        url, connect_args={"options": "-c default_transaction_read_only=on", "connect_timeout": 5}
    )
    config = load_config()
    embedding = embedding_client()
    if embedding.__class__.__name__ != "BGEClient":
        raise SystemExit("Cần EMBEDDING_PROVIDER=bge_m3 và container bge-m3 đang chạy.")
    print("Đang nạp tin đã xuất bản...", flush=True)
    started = perf_counter()
    rows = with_trails(engine, published_rows(engine, False, include_history=True, evidence=True))
    print(f"Đã nạp {len(rows)} dòng tin trong {perf_counter() - started:.1f} giây.")
    snapshot = snapshot_digest(rows)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    log_path = OUTPUT / f"{datetime.now():%Y%m%d-%H%M%S}.jsonl"
    print(f"Ghi kết quả vào {log_path}. Gõ /quit để thoát, /show để xem setting.\n")

    queued = (
        [
            line.strip()
            for line in args.file.read_text(encoding="utf-8-sig").splitlines()
            if line.strip() and not line.startswith("#")
        ]
        if args.file
        else None
    )
    messages: list[tuple[str, str]] = []
    previous_turn: TurnState | None = None
    focus: list[tuple[str, str, str]] = []
    last_question = ""
    before: tuple[list[tuple[str, str]], TurnState | None, list[tuple[str, str, str]]] = (
        [],
        None,
        [],
    )
    last_sources: list[dict[str, Any]] = []
    spent = 0.0
    number = 0
    with (
        patch.object(store, "purge", return_value=0),
        patch.object(store, "remember", return_value=[]),
        patch.object(store, "log_answer", return_value=None) as answer_log,
    ):
        while True:
            if queued is not None:
                if not queued:
                    break
                text = queued.pop(0)
                print(f"\nBạn: {text}")
            else:
                try:
                    text = input("\nBạn: ").strip()
                except (EOFError, KeyboardInterrupt):
                    break
            if not text:
                continue
            if text == "/quit":
                break
            if text == "/new":
                messages, previous_turn, focus = [], None, []
                print("Đã bắt đầu cuộc trò chuyện mới.")
                continue
            if text == "/show":
                for name, value in settings_of(config).items():
                    print(f"  {name} = {value!r}")
                continue
            if text.startswith("/set "):
                print(set_setting(config, text[5:]))
                continue
            if text == "/sources":
                for source in last_sources:
                    print(json.dumps(source, ensure_ascii=False, default=str, indent=2))
                continue
            if text == "/again":
                if not last_question:
                    continue
                text = last_question
                # Ask it as the same turn again, not as a follow-up to the answer just shown.
                messages, previous_turn, focus = before
            if spent >= args.cap:
                print(f"Đã dùng {spent:.3f} USD, chạm mức --cap {args.cap}. Dừng.")
                break
            before = (messages, previous_turn, focus)
            begin = perf_counter()
            # The stage before the first model call covers guard, routing rules and loading.
            stages: list[tuple[str, float]] = [("chuẩn bị", begin)]
            number += 1
            chat_model = assistant.live_chat_model(config, remaining_budget=args.cap - spent)
            if args.writer and price:
                chat_model.chat_writer = (
                    args.writer,
                    Pricing(input_per_million=price[0], output_per_million=price[1]),
                )
            answer_log.reset_mock()
            reply = assistant.ask(
                engine,
                config,
                chat_model,
                embedding,
                USER,
                f"terminal-{number}",
                text,
                on_stage=lambda stage, marks=stages: marks.append((stage, perf_counter())),
                turns=messages,
                previous_turn=previous_turn,
                focus=focus,
                reader_rows=rows,
            )
            metadata = answer_log.call_args.args[2] if answer_log.call_args else {}
            retrieval = {
                key: metadata[key]
                for key in (
                    "subject_candidates",
                    "subject_matched",
                    "limited_answer",
                    "relevance_rejected",
                    "supplemental_searches",
                    "missing_part_count",
                    "fallback_reason",
                )
                if key in metadata
            }
            total = perf_counter() - begin
            spent += reply.cost
            marks = [*stages, ("done", begin + total)]
            timing = " · ".join(
                f"{stage.removeprefix('chat_')} {end - start:.1f}s"
                for (stage, start), (_, end) in zip(marks, marks[1:], strict=False)
            )
            print(f"\nTrợ lý:\n{reply.text}\n")
            for source in reply.sources:
                print("  " + source_line(source))
            # Proposed buttons (follow, watch, register, report); the terminal never saves them.
            for action in reply.actions:
                place = f" · {action.country}" if action.country else ""
                print(f"  [Nút đề xuất] {action.operation} {action.kind}: {action.label}{place}")
            print(
                f"\n  [{reply.status} · {reply.intent} · {total:.1f}s ({timing}) · "
                f"{reply.cost:.4f} USD · tổng {spent:.3f} USD]"
            )
            masked = mask_pii(text)
            messages = [*messages, ("user", masked), ("assistant", reply.text)]
            if reply.turn:
                previous_turn = reply.turn
            elif not config.pipeline.chatbot.plan.enabled:
                previous_turn = None
            cited = [tuple(s["story"]) for s in reply.sources if s.get("story")]
            if reply.status != COMMAND_STATUS and cited:
                focus = cited
            last_question, last_sources = text, reply.sources
            with log_path.open("a", encoding="utf-8") as log:
                log.write(
                    json.dumps(
                        {
                            "snapshot_sha256": snapshot,
                            "model": chat_model.chat_model,
                            "writer": args.writer or chat_model.chat_model,
                            "model_calls": chat_model.calls,
                            "retrieval": retrieval,
                            "question": masked,
                            "answer": reply.text,
                            "status": reply.status,
                            "intent": reply.intent,
                            "seconds": round(total, 2),
                            "timing": timing,
                            "cost": reply.cost,
                            "version": assistant.answer_version(config.pipeline.chatbot),
                            "settings": settings_of(config),
                            "sources": reply.sources,
                            "problems": reply.problems,
                        },
                        ensure_ascii=False,
                        default=str,
                    )
                    + "\n"
                )
    print(f"\nĐã dùng {spent:.3f} USD cho {number} câu. Kết quả ở {log_path}.")


if __name__ == "__main__":
    main()
