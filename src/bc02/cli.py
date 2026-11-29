"""Entry points: fixture checks, live collection (one poll or continuous), processing, report."""

import argparse
import json
import logging
import os
import subprocess
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import cast
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import Engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from bc02.adapters.clients import Translator, llm_client, translation_client
from bc02.config import Configuration, load_config
from bc02.db.locks import LockBusy
from bc02.db.models import CrawlRun
from bc02.db.session import database_url, engine_for, fixture_database_url, migrate
from bc02.delivery.job import deliver_week, delivery_status
from bc02.delivery.mail import OutboxTransport, mail_transport, recipients
from bc02.environment import load_environment
from bc02.logging import JsonFormatter
from bc02.pipeline.collect import frontier_status, run_collection
from bc02.pipeline.filtering import run_filtering
from bc02.pipeline.process import run_processing
from bc02.pipeline.runner import aware, run_fixture
from bc02.pipeline.translation import translate_published, translation_audit
from bc02.policy.gate import live_http_client

logger = logging.getLogger(__name__)


def dry_run(url: str | None = None) -> None:
    from bc02.assistant.market_summary import summarize_market
    from bc02.assistant.summaries import summarize_topics
    from bc02.fixtures import FixtureSummaryModel

    config = load_config()
    config.pipeline.delivery.extra_sections = True
    config.pipeline.delivery.market_summary.enabled = True
    config.pipeline.assistant.summary.enabled = True
    target = fixture_database_url(url)
    migrate(target)
    engine = engine_for(target)
    try:
        run_id = run_fixture(engine, config)
        with Session(engine) as session:
            run = session.scalar(select(CrawlRun).where(CrawlRun.id == run_id))
            assert run is not None
            print(json.dumps({"run_id": run_id, "status": run.status, **run.metrics}))
            if run.status != "published":
                raise RuntimeError("Fixture publish gate failed")
        print(
            json.dumps(
                summarize_topics(engine, config, FixtureSummaryModel(), run_id, followed=set())
            )
        )
        market = summarize_market(engine, config, FixtureSummaryModel(), run_id)
        if market is None or market.payload.get("error"):
            raise RuntimeError("Fixture market summary failed")
        # The fixture email lands in the local outbox; nothing is sent.
        outbox = OutboxTransport(config.pipeline.delivery.outbox_dir)
        print(json.dumps(deliver_week(engine, config, True, outbox, recipients(True))))
    finally:
        engine.dispose()


def report(demo: bool) -> None:
    """FR-07: weekly Excel and email from published periods; at most one email per week."""
    config = load_config()
    url = database_url()
    migrate(url)
    engine = engine_for(url)
    try:
        transport = mail_transport(demo, config)
        dashboard = config.pipeline.dashboard
        profiles = engine if dashboard.topic_workspace and dashboard.personal_assistant else None
        to = recipients(demo, required=transport.name == "smtp", profiles=profiles)
        print(json.dumps(deliver_week(engine, config, demo, transport, to)))
    finally:
        engine.dispose()


def report_status() -> None:
    """Inspect the live delivery ledger without migrating, writing or sending anything."""
    from bc02.pipeline.eda import readonly_engine

    engine = readonly_engine(database_url())
    try:
        print(json.dumps(delivery_status(engine), ensure_ascii=False))
    finally:
        engine.dispose()


def print_run(engine: Engine, run_id: str) -> None:
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None
        print(json.dumps({"run_id": run_id, "status": run.status, **run.metrics}))


def crawl(backfill_days: int | None = None) -> None:
    config = load_config()
    url = database_url()
    migrate(url)
    engine = engine_for(url)
    with live_http_client(config.pipeline.crawler) as http:
        run_id = run_collection(engine, config, http, backfill_days=backfill_days)
    print_run(engine, run_id)


def period_reference(monday: date, config: Configuration) -> datetime:
    """Reference time of a weekly period: Monday 01:00 local, when the weekly job runs."""
    return datetime.combine(monday, time(1), ZoneInfo(config.pipeline.timezone))


def backfill_periods(weeks: int) -> None:
    """Rebuild past weekly periods oldest first. No email: reports are never sent here."""
    config = load_config()
    url = database_url()
    migrate(url)
    engine = engine_for(url)
    today = datetime.now(ZoneInfo(config.pipeline.timezone)).date()
    this_monday = today - timedelta(days=today.weekday())
    with Session(engine) as session:
        done = {
            aware(run.started_at)
            for run in session.scalars(select(CrawlRun).where(CrawlRun.fixture.is_(False)))
            # Held or failed periods are rebuilt; only a published period is final.
            if run.metrics.get("backfill") and run.status == "published"
        }
    for offset in range(weeks, 0, -1):
        monday = this_monday - timedelta(weeks=offset)
        reference = period_reference(monday, config)
        if reference in done:
            logger.info("Period %s already rebuilt; skipped", monday)
            continue
        run_id = run_processing(engine, config, as_of=reference)
        with Session(engine) as session:
            run = session.get(CrawlRun, run_id)
            assert run is not None
            print(
                json.dumps(
                    {
                        "period": monday.isoformat(),
                        "run_id": run_id,
                        "status": run.status,
                        "publication": run.metrics.get("publication"),
                        "llm_cost": run.metrics.get("llm_cost"),
                        "gate": run.metrics.get("gate"),
                    },
                    # ASCII output: a redirected Windows console (cp1252) cannot encode Vietnamese.
                )
            )


def poll() -> None:
    """One scheduled poll; an overlapping poll is skipped rather than queued."""
    try:
        crawl()
    except LockBusy:
        logger.warning("Collection poll skipped: previous poll still running")


def crawl_status() -> None:
    url = database_url()
    migrate(url)
    summary: dict[str, dict[str, int]] = {}
    for source_id, status, links in frontier_status(engine_for(url)):
        summary.setdefault(source_id, {})[status] = links
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def process(as_of: date | None = None) -> None:
    # Unverified (fake) LLM output never publishes, so a live run needs the approved provider.
    config = load_config()
    url = database_url()
    migrate(url)
    engine = engine_for(url)
    reference = period_reference(as_of, config) if as_of else None
    print_run(engine, run_processing(engine, config, as_of=reference))


def translate(preview: bool = False) -> None:
    """Translate foreign text of already published periods into Vietnamese; safe to rerun."""
    if preview:
        from bc02.pipeline.eda import readonly_engine

        try:
            engine = readonly_engine(database_url(), connect_timeout=5)
            try:
                audit = translation_audit(engine, load_config())
            finally:
                engine.dispose()
        except (SQLAlchemyError, ValueError) as exc:
            raise SystemExit(
                f"Chưa đọc được kho bản tin đã xuất bản ({type(exc).__name__})."
            ) from None
        print(json.dumps(audit, ensure_ascii=False, indent=2))
        return
    gemini = os.getenv("TRANSLATION_PROVIDER", "").strip() == "gemini"
    if not gemini and os.getenv("LLM_PROVIDER") != "openai":
        raise SystemExit(
            "Cần LLM_PROVIDER=openai hoặc TRANSLATION_PROVIDER=gemini; bản dịch thật không dùng "
            "LLM giả."
        )
    config = load_config()
    url = database_url()
    migrate(url)
    translator = translation_client(None if gemini else llm_client())
    summary = translate_published(engine_for(url), config, cast(Translator, translator))
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def index() -> None:
    """Embed published stories and their article chunks for the chatbot; safe to rerun."""
    from bc02.adapters.clients import embedding_client
    from bc02.chat.index import build_index

    if os.getenv("EMBEDDING_PROVIDER") != "bge_m3":
        raise SystemExit("Cần EMBEDDING_PROVIDER=bge_m3; chỉ mục thật không dùng embedding giả.")
    config = load_config()
    url = database_url()
    migrate(url)
    summary = build_index(engine_for(url), config, embedding_client())
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def entity_config_status(config: Configuration) -> None:
    from bc02.dashboard.repository import published_rows
    from bc02.pipeline.eda import readonly_engine
    from bc02.pipeline.entities import load_entities

    entities = load_entities(config)
    matched: int | str = "unavailable (read-only database check)"
    try:
        engine = readonly_engine(database_url(), connect_timeout=3)
        try:
            rows = published_rows(engine, False, evidence=True)
            matched = sum(
                entities.canonical(fact["entity"], row["country"]) is not None
                for row in rows
                for fact in row.get("facts", [])
            )
        finally:
            engine.dispose()
    except (SQLAlchemyError, ValueError):
        pass
    print(
        f"Entities: {entities.version}, {len(entities.entities)} entries, "
        f"{sum(len(entity.aliases) for entity in entities.entities)} aliases, "
        f"matched published facts: {matched}"
    )


def entity_suggest() -> None:
    from bc02.adapters.clients import embedding_client
    from bc02.pipeline.eda import readonly_engine
    from bc02.pipeline.entities import suggestions_for_corpus

    if os.getenv("EMBEDDING_PROVIDER") != "bge_m3":
        raise ValueError("Cần EMBEDDING_PROVIDER=bge_m3 để gợi ý alias.")
    config = load_config()
    engine = readonly_engine(database_url())
    try:
        today = datetime.now(ZoneInfo(config.pipeline.timezone)).date()
        suggestions = suggestions_for_corpus(engine, config, embedding_client(), today)
        print(json.dumps(suggestions, indent=2))
    finally:
        engine.dispose()


def watch_recheck(run_id: str | None) -> None:
    from bc02.adapters.clients import embedding_client
    from bc02.assistant.watch import recheck_after_publish
    from bc02.chat.assistant import live_chat_model

    config = load_config()
    engine = engine_for()
    try:
        if run_id is None:
            with Session(engine) as session:
                run_id = session.scalar(
                    select(CrawlRun.id)
                    .where(
                        CrawlRun.fixture.is_(False),
                        CrawlRun.metrics["chat_index"]["status"].as_string() == "ready",
                    )
                    .order_by(CrawlRun.started_at.desc())
                )
        if run_id is None:
            print(json.dumps({"status": "no_ready_publication"}))
            return
        if os.getenv("EMBEDDING_PROVIDER") != "bge_m3":
            raise ValueError("Cần EMBEDDING_PROVIDER=bge_m3 để kiểm tra câu hỏi chờ.")
        print(
            json.dumps(
                {
                    "run_id": run_id,
                    **recheck_after_publish(
                        engine, config, live_chat_model, embedding_client(), run_id
                    ),
                }
            )
        )
    finally:
        engine.dispose()


def topic_summaries(run_id: str | None) -> None:
    from bc02.assistant.summaries import after_publish
    from bc02.dashboard.repository import published_rows
    from bc02.pipeline.trends import snapshot_key

    config = load_config()
    engine = engine_for()
    try:
        if run_id is None:
            latest = max(published_rows(engine, False), key=snapshot_key, default=None)
            run_id = latest["run_id"] if latest else None
        result = after_publish(engine, config, run_id) if run_id else {}
        print(json.dumps({"run_id": run_id, **result}, ensure_ascii=False))
    finally:
        engine.dispose()


def chat(user: str, question: str) -> None:
    """Ask one question in a new conversation and print the answer with its sources."""
    from bc02.adapters.clients import embedding_client
    from bc02.assistant.profile import create, load
    from bc02.chat import store
    from bc02.chat.assistant import ask, live_chat_model

    if os.getenv("EMBEDDING_PROVIDER") != "bge_m3":
        raise SystemExit("Cần EMBEDDING_PROVIDER=bge_m3 cho chatbot.")
    config = load_config()
    url = database_url()
    migrate(url)
    engine = engine_for(url)
    try:
        model = live_chat_model(config)
        dashboard = config.pipeline.dashboard
        if dashboard.topic_workspace and dashboard.personal_assistant:
            user = user.strip()
            if load(engine, user) is None:
                create(engine, user)
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    session_id = store.new_session(engine, user)
    reply = ask(engine, config, model, embedding_client(), user, session_id, question)
    print(reply.text)
    print(
        json.dumps(
            {
                "intent": reply.intent,
                "sources": reply.sources,
                "cost": reply.cost,
                "problems": reply.problems,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def fixture_job() -> None:
    config = load_config()
    target = fixture_database_url()
    migrate(target)
    engine = engine_for(target)
    try:
        print_run(engine, run_fixture(engine, config))
    finally:
        engine.dispose()


def scheduled_job() -> None:
    # Collection runs on its own interval; the weekly job processes what has accumulated.
    process()
    report(demo=False)


def purge_assistant_data() -> None:
    from bc02.chat.store import purge_assistant

    config = load_config()
    engine = engine_for()
    try:
        purge_assistant(engine, config.pipeline.assistant)
    finally:
        engine.dispose()


def scheduler(weekly: bool) -> None:
    from apscheduler.schedulers.blocking import BlockingScheduler
    from apscheduler.triggers.interval import IntervalTrigger

    from bc02.pipeline.scheduler import cron_trigger

    config = load_config()
    timezone = config.pipeline.timezone
    jobs = BlockingScheduler(timezone=timezone)
    jobs.add_job(
        poll,
        IntervalTrigger(minutes=config.pipeline.crawler.poll_interval_minutes, timezone=timezone),
        next_run_time=datetime.now(ZoneInfo(timezone)),
        max_instances=1,
        coalesce=True,
    )
    jobs.add_job(
        purge_assistant_data,
        IntervalTrigger(hours=24, timezone=timezone),
        max_instances=1,
        coalesce=True,
    )
    if weekly:
        for schedule in {d.schedule for d in config.domains if d.status == "active"}:
            jobs.add_job(
                scheduled_job, cron_trigger(schedule, timezone), max_instances=1, coalesce=True
            )
    jobs.start()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=[
            "config",
            "dry-run",
            "crawl",
            "crawl-loop",
            "crawl-status",
            "process",
            "translate",
            "filter",
            "eda",
            "evaluation-prepare",
            "evaluation-import",
            "evaluate",
            "cluster-label-export",
            "cluster-evaluate",
            "source-audit",
            "live",
            "report",
            "report-status",
            "fixture",
            "schedule",
            "dashboard",
            "openai-check",
            "embedding-check",
            "llm-diagnose",
            "backfill-periods",
            "index",
            "watch-recheck",
            "topic-summaries",
            "entity-suggest",
            "chat",
        ],
    )
    parser.add_argument("--user", help="chat only: user name that owns history and memory")
    parser.add_argument("--question", help="chat only: question to ask")
    parser.add_argument(
        "--backfill-days",
        type=int,
        help="crawl only: also fetch links up to this many days old (above max_age_days)",
    )
    parser.add_argument(
        "--as-of",
        type=date.fromisoformat,
        help="process only: rebuild the weekly period of this Monday, frozen at that time",
    )
    parser.add_argument("--weeks", type=int, default=12, help="backfill-periods: weeks back")
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Inspect filtering or translation coverage without DB writes",
    )
    parser.add_argument("--dataset", type=Path, help="Versioned evaluation items.jsonl")
    parser.add_argument(
        "--output", type=Path, help="Output path for cluster labeling or evaluation"
    )
    parser.add_argument("--labels", type=Path, help="Human reference-label JSONL to import")
    parser.add_argument(
        "--ai", action="store_true", help="Use the approved real OpenAI rubric labeler"
    )
    parser.add_argument("--semantic", action="store_true", help="Use the real self-hosted BGE-M3")
    parser.add_argument(
        "--split", choices=["diagnostic", "train_dev", "test"], default="diagnostic"
    )
    parser.add_argument("--run-id", help="Processing run to diagnose, recheck or summarize")
    args = parser.parse_args()
    if args.run_id and args.command not in {"llm-diagnose", "watch-recheck", "topic-summaries"}:
        parser.error(
            "--run-id is only supported by llm-diagnose, watch-recheck and topic-summaries"
        )
    if args.backfill_days is not None and args.command != "crawl":
        parser.error("--backfill-days is only supported by crawl")
    if args.as_of is not None and (args.command != "process" or args.as_of.weekday() != 0):
        parser.error("--as-of is only supported by process and must be a Monday")
    if args.preview and args.command not in {"filter", "translate"}:
        parser.error("--preview is only supported by filter and translate")
    if (args.ai or args.semantic or args.split != "diagnostic") and args.command != "evaluate":
        parser.error("--ai, --semantic and --split are only supported by evaluate")
    if args.command in {"evaluate", "evaluation-import"} and not args.dataset:
        parser.error("This command requires --dataset")
    if args.command == "evaluation-import" and not args.labels:
        parser.error("evaluation-import requires --labels")
    if args.dataset and args.command not in {"evaluate", "evaluation-import", "cluster-evaluate"}:
        parser.error(
            "--dataset is only supported by evaluate, evaluation-import and cluster-evaluate"
        )
    if args.output and args.command not in {"cluster-label-export", "cluster-evaluate"}:
        parser.error("--output is only supported by the cluster commands")
    if args.labels and args.command != "evaluation-import":
        parser.error("--labels is only supported by evaluation-import")
    if (args.user or args.question) and args.command != "chat":
        parser.error("--user and --question are only supported by chat")
    if args.command == "chat" and not (args.user and args.question):
        parser.error("chat requires --user and --question")
    try:
        load_environment()
    except ValueError as exc:
        parser.error(str(exc))
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    # Extractor fallbacks log every page they cannot parse; the collector records those links.
    logging.getLogger("trafilatura").setLevel(logging.CRITICAL)
    logging.getLogger("readability").setLevel(logging.CRITICAL)
    if args.command == "config":
        config = load_config()
        print(f"Configuration valid: {len(config.domains)} domain packs")
        entity_config_status(config)
    elif args.command == "openai-check":
        from bc02.adapters.openai import check_connection

        try:
            print(json.dumps(check_connection(load_config().pipeline.llm), ensure_ascii=False))
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            raise SystemExit(1) from None
    elif args.command == "embedding-check":
        from bc02.adapters.bge import check_connection as check_embedding_connection

        try:
            print(json.dumps(check_embedding_connection(load_config()), ensure_ascii=False))
        except (ValueError, httpx.HTTPError):
            print("BGE-M3 chưa sẵn sàng. Kiểm tra endpoint và nhật ký dịch vụ.", file=sys.stderr)
            raise SystemExit(1) from None
    elif args.command == "dry-run":
        dry_run()
    elif args.command == "crawl":
        crawl(args.backfill_days)
    elif args.command == "backfill-periods":
        backfill_periods(args.weeks)
    elif args.command == "crawl-loop":
        scheduler(weekly=False)
    elif args.command == "crawl-status":
        crawl_status()
    elif args.command == "process":
        process(args.as_of)
    elif args.command == "filter":
        print(json.dumps(run_filtering(engine_for(), load_config(), preview=args.preview)))
    elif args.command == "eda":
        from bc02.pipeline.eda import readonly_engine, run_eda

        engine = readonly_engine(database_url())
        try:
            directory = run_eda(engine, load_config())
            print(json.dumps({"report_dir": str(directory.resolve())}, ensure_ascii=False))
        finally:
            engine.dispose()
    elif args.command in {"evaluation-prepare", "evaluation-import", "evaluate"}:
        from bc02.pipeline.eda import readonly_engine
        from bc02.pipeline.evaluation import import_reference_labels, prepare_evaluation
        from bc02.pipeline.experiments import run_experiments

        config = load_config()
        if args.command == "evaluation-import":
            print(
                json.dumps(
                    {
                        "dataset": str(
                            import_reference_labels(args.dataset, args.labels, config).resolve()
                        )
                    }
                )
            )
        else:
            engine = readonly_engine(database_url())
            try:
                if args.command == "evaluation-prepare":
                    result = prepare_evaluation(engine, config)
                else:
                    labeler = None
                    embedding = None
                    if args.ai:
                        from bc02.adapters.openai import OpenAIClient
                        from bc02.adapters.scoring import RubricLabeler

                        if os.getenv("LLM_PROVIDER") != "openai":
                            raise ValueError("AI evaluation requires the approved OpenAI provider")
                        settings = config.pipeline.evaluation
                        llm_settings = config.pipeline.llm.model_copy(
                            update={
                                "max_calls_per_run": settings.max_calls_per_run,
                                "max_cost_usd_per_run": settings.max_cost_usd_per_run,
                                "max_output_tokens": settings.max_output_tokens,
                                "prompt_version": settings.prompt_version,
                            }
                        )
                        labeler = RubricLabeler(OpenAIClient(llm_settings), config)
                    if args.semantic:
                        from bc02.adapters.bge import BGEClient

                        if os.getenv("EMBEDDING_PROVIDER") != "bge_m3":
                            raise ValueError("Semantic evaluation requires BGE-M3")
                        embedding = BGEClient()
                    result = run_experiments(
                        engine, config, args.dataset, labeler, embedding, args.split
                    )
                print(json.dumps({"output": str(result.resolve())}, ensure_ascii=False))
            finally:
                engine.dispose()
    elif args.command in {"cluster-label-export", "cluster-evaluate"}:
        from bc02.pipeline.cluster_labels import (
            PAIR_PATH,
            export_cluster_labels,
            labeled_pairs,
            load_cluster_articles,
        )
        from bc02.pipeline.eda import readonly_engine
        from bc02.pipeline.experiments import evaluate_cross_language

        config = load_config()
        try:
            engine = readonly_engine(database_url(), connect_timeout=3)
            try:
                articles = load_cluster_articles(engine, config)
            finally:
                engine.dispose()
            if args.command == "cluster-label-export":
                output = args.output or PAIR_PATH
                cluster_result = export_cluster_labels(articles, output)
            else:
                output = args.output or config.pipeline.evaluation.output_dir / "cluster_merge.json"
                labels = labeled_pairs(args.dataset or PAIR_PATH, articles)
                cluster_result = evaluate_cross_language(articles, labels)
                output.parent.mkdir(parents=True, exist_ok=True)
                with output.open("x", encoding="utf-8") as stream:
                    json.dump(cluster_result, stream, indent=2)
            print(json.dumps({"output": str(output.resolve()), **cluster_result}))
        except (OSError, SQLAlchemyError, ValueError) as exc:
            if isinstance(exc, SQLAlchemyError):
                parser.error("Cannot read the configured database for clustering")
            parser.error(str(exc))
    elif args.command == "llm-diagnose":
        from bc02.pipeline.eda import readonly_engine
        from bc02.pipeline.llm_diagnostics import diagnose, write_report

        config = load_config()
        engine = readonly_engine(database_url())
        try:
            report_data = diagnose(engine, config, args.run_id)
        finally:
            engine.dispose()
        path = write_report(report_data, config.pipeline.evaluation.output_dir)
        print(json.dumps({"output": str(path.resolve())}, ensure_ascii=False))
    elif args.command == "source-audit":
        from bc02.pipeline.source_audit import audit_sources
        from bc02.policy.gate import PolicyClient

        config = load_config()
        with live_http_client(config.pipeline.crawler) as http:
            result = audit_sources(
                config, PolicyClient(http, config.pipeline.crawler, os.getenv("CONTACT_EMAIL", ""))
            )
        print(json.dumps({"output": str(result.resolve())}, ensure_ascii=False))
    elif args.command == "translate":
        translate(args.preview)
    elif args.command == "index":
        index()
    elif args.command == "watch-recheck":
        watch_recheck(args.run_id)
    elif args.command == "topic-summaries":
        topic_summaries(args.run_id)
    elif args.command == "entity-suggest":
        entity_suggest()
    elif args.command == "chat":
        chat(args.user.strip(), args.question)
    elif args.command == "live":
        crawl()
        process()
    elif args.command == "report":
        report(False)
    elif args.command == "report-status":
        report_status()
    elif args.command == "fixture":
        fixture_job()
    elif args.command == "schedule":
        scheduler(weekly=True)
    elif args.command == "dashboard":
        migrate(fixture_database_url() if os.getenv("BC02_FIXTURE_DEMO") == "1" else database_url())
        app = Path(__file__).parent / "dashboard" / "app.py"
        # Container networking binds internally; Compose publishes only on host loopback.
        address = "0.0.0.0" if Path("/.dockerenv").exists() else "127.0.0.1"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                str(app),
                "--server.address",
                address,
                # A fixed port fails loudly when busy instead of opening a new link.
                "--server.port",
                "8501",
                "--server.headless",
                "true",
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
