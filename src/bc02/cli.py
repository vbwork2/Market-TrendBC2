"""Entry points. Live jobs run only when BLOCKLIST_APPROVED=true or with an explicit flag."""

import argparse
import json
import logging
import os
import subprocess
import sys
from pathlib import Path

import httpx
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.config import load_config
from bc02.db.models import CrawlRun
from bc02.db.session import database_url, engine_for, migrate
from bc02.delivery.job import deliver_week
from bc02.delivery.mail import OutboxTransport, mail_transport, recipients
from bc02.environment import load_environment
from bc02.logging import JsonFormatter
from bc02.pipeline.collect import run_collection
from bc02.pipeline.process import run_processing
from bc02.pipeline.runner import run_fixture


def dry_run(url: str | None = None) -> None:
    config = load_config()
    target = url or os.getenv("TEST_DATABASE_URL") or "sqlite:///data/bc02_test.db"
    if not target.startswith("sqlite:") and "test" not in target.rsplit("/", 1)[-1]:
        raise ValueError("Dry run requires a dedicated database with 'test' in its name")
    migrate(target)
    engine = engine_for(target)
    run_id = run_fixture(engine, config)
    with Session(engine) as session:
        run = session.scalar(select(CrawlRun).where(CrawlRun.id == run_id))
        assert run is not None
        print(json.dumps({"run_id": run_id, "status": run.status, **run.metrics}))
        if run.status != "published":
            raise RuntimeError("Fixture publish gate failed")
    # The fixture email lands in the local outbox; nothing is sent.
    outbox = OutboxTransport(config.pipeline.delivery.outbox_dir)
    print(json.dumps(deliver_week(engine, config, True, outbox, recipients(True))))


def report(demo: bool, allow_unapproved_blocklist: bool = False) -> None:
    """FR-07: weekly Excel and email from published periods; at most one email per week."""
    config = load_config()
    if not demo:
        require_approval(allow_unapproved_blocklist)
    url = database_url()
    migrate(url)
    engine = engine_for(url)
    transport = mail_transport(demo, config)
    print(json.dumps(deliver_week(engine, config, demo, transport, recipients(demo))))


def blocklist_approved() -> bool:
    return os.getenv("BLOCKLIST_APPROVED", "false").lower() == "true"


def require_approval(allow_unapproved_blocklist: bool) -> None:
    if not blocklist_approved():
        if not allow_unapproved_blocklist:
            raise RuntimeError(
                "BLOCKLIST_APPROVED is not true; pass --allow-unapproved-blocklist to run anyway"
            )
        logging.getLogger(__name__).warning("Live job with an unapproved blocklist")


def print_run(engine: Engine, run_id: str) -> None:
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id)
        assert run is not None
        print(json.dumps({"run_id": run_id, "status": run.status, **run.metrics}))


def crawl(allow_unapproved_blocklist: bool = False) -> None:
    config = load_config()
    require_approval(allow_unapproved_blocklist)
    url = database_url()
    migrate(url)
    engine = engine_for(url)
    timeout = config.pipeline.crawler.request_timeout_seconds
    with httpx.Client(timeout=timeout) as http:
        run_id = run_collection(engine, config, http)
    print_run(engine, run_id)


def process(allow_unapproved_blocklist: bool = False) -> None:
    # Unverified (fake) LLM output never publishes, so a live run needs the approved provider.
    config = load_config()
    require_approval(allow_unapproved_blocklist)
    url = database_url()
    migrate(url)
    engine = engine_for(url)
    print_run(engine, run_processing(engine, config))


def fixture_job() -> None:
    config = load_config()
    migrate(database_url())
    run_fixture(engine_for(), config)


def scheduled_job() -> None:
    # Real collection starts only after DPO and VinSOC approve the blocklist.
    if blocklist_approved():
        crawl()
        process()
        report(demo=False)
    else:
        logging.getLogger(__name__).warning("Scheduled live job skipped: blocklist not approved")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=[
            "config",
            "dry-run",
            "crawl",
            "process",
            "live",
            "report",
            "fixture",
            "schedule",
            "dashboard",
            "openai-check",
            "embedding-check",
        ],
    )
    parser.add_argument("--allow-unapproved-blocklist", action="store_true")
    args = parser.parse_args()
    try:
        load_environment()
    except ValueError as exc:
        parser.error(str(exc))
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if args.command == "config":
        config = load_config()
        print(f"Configuration valid: {len(config.domains)} domain packs")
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
        crawl(args.allow_unapproved_blocklist)
    elif args.command == "process":
        process(args.allow_unapproved_blocklist)
    elif args.command == "live":
        crawl(args.allow_unapproved_blocklist)
        process(args.allow_unapproved_blocklist)
    elif args.command == "report":
        report(False, args.allow_unapproved_blocklist)
    elif args.command == "fixture":
        fixture_job()
    elif args.command == "schedule":
        from apscheduler.schedulers.blocking import BlockingScheduler

        from bc02.pipeline.scheduler import cron_trigger

        config = load_config()
        scheduler = BlockingScheduler(timezone=config.pipeline.timezone)
        for schedule in {d.schedule for d in config.domains if d.status == "active"}:
            scheduler.add_job(
                scheduled_job,
                cron_trigger(schedule, config.pipeline.timezone),
                max_instances=1,
                coalesce=True,
            )
        scheduler.start()
    elif args.command == "dashboard":
        if not blocklist_approved():
            raise RuntimeError("The business dashboard opens only after blocklist approval")
        migrate(database_url())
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
                "--server.headless",
                "true",
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
