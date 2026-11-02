"""Safe developer entry points. All scheduled jobs remain fixture-only."""

import argparse
import json
import logging
import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from bc02.config import load_config
from bc02.db.models import CrawlRun
from bc02.db.session import database_url, engine_for, migrate
from bc02.logging import JsonFormatter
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


def fixture_job() -> None:
    # Real collection is intentionally unavailable until providers and sources are approved.
    config = load_config()
    migrate(database_url())
    run_fixture(engine_for(), config)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command", choices=["config", "dry-run", "fixture", "schedule", "dashboard"]
    )
    args = parser.parse_args()
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if args.command == "config":
        config = load_config()
        print(f"Configuration valid: {len(config.domains)} domain packs")
    elif args.command == "dry-run":
        dry_run()
    elif args.command == "fixture":
        fixture_job()
    elif args.command == "schedule":
        from apscheduler.schedulers.blocking import BlockingScheduler

        from bc02.pipeline.scheduler import cron_trigger

        config = load_config()
        scheduler = BlockingScheduler(timezone=config.pipeline.timezone)
        for schedule in {d.schedule for d in config.domains if d.status == "active"}:
            scheduler.add_job(
                fixture_job,
                cron_trigger(schedule, config.pipeline.timezone),
                max_instances=1,
                coalesce=True,
            )
        scheduler.start()
    elif args.command == "dashboard":
        demo = os.getenv("DEMO_MODE", "true").lower() == "true"
        if not demo:
            raise RuntimeError("This foundation only exposes the developer fixture dashboard")
        fixture_job()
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
