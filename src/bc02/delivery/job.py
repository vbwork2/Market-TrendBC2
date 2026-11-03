"""Decide what the weekly email carries: new periods, a no-news notice or the monthly minimum."""

from datetime import date, timedelta
from typing import Any

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.config import Configuration
from bc02.dashboard.repository import published_rows
from bc02.db.models import CrawlRun, ReportDelivery
from bc02.delivery.excel import build_workbook
from bc02.delivery.mail import MailTransport, compose
from bc02.pipeline.trends import week_start


def latest_streams(session: Session, demo: bool) -> dict[str, dict[str, Any]]:
    """Per-stream totals of the most recent collection, for Sheet 2."""
    runs = session.scalars(
        select(CrawlRun).where(CrawlRun.fixture == demo).order_by(CrawlRun.started_at.desc())
    )
    for run in runs:
        streams = run.metrics.get("streams", {})
        if streams and all("collected" in values for values in streams.values()):
            return dict(streams)
    return {}


def as_dict(delivery: ReportDelivery, sent: bool) -> dict[str, Any]:
    return {
        "id": delivery.id,
        "week": delivery.week,
        "kind": delivery.kind,
        "stories": delivery.stories,
        "file_name": delivery.file_name,
        "run_ids": delivery.run_ids,
        "transport": delivery.transport,
        "sent": sent,
    }


def deliver_week(
    engine: Engine,
    config: Configuration,
    demo: bool,
    transport: MailTransport,
    to: list[str],
    today: date | None = None,
) -> dict[str, Any]:
    """Send at most one email per week; reruns in the same week return the earlier record."""
    settings = config.pipeline.delivery
    week = week_start(today or date.today())
    key = f"{'fixture' if demo else 'live'}-{week}"
    with Session(engine) as session:
        existing = session.get(ReportDelivery, key)
        if existing is not None:
            return as_dict(existing, sent=False)
        files = list(
            session.scalars(
                select(ReportDelivery).where(
                    ReportDelivery.fixture == demo, ReportDelivery.kind == "file"
                )
            )
        )
        streams = latest_streams(session, demo)
    rows = published_rows(engine, demo)
    current = {str(row["domain_id"]): str(row["run_id"]) for row in rows}
    delivered = {(scope, run) for item in files for scope, run in item.run_ids.items()}
    fresh = {scope: run for scope, run in current.items() if (scope, run) not in delivered}
    # A week belongs to the month of its Monday; the last such week enforces the minimum.
    monday = date.fromisoformat(week)
    last_week_of_month = (monday + timedelta(days=7)).month != monday.month
    files_this_month = sum(item.week[:7] == week[:7] for item in files)
    monthly = (
        not fresh
        and bool(rows)
        and last_week_of_month
        and files_this_month < settings.min_files_per_month
    )
    if fresh or monthly:
        included = rows if monthly else [row for row in rows if row["domain_id"] in fresh]
        path = build_workbook(
            included, streams, config, week, settings.output_dir / f"BC02_xu_huong_{key}.xlsx"
        )
        message = compose("file", included, week, config, to, path, monthly)
        kind, run_ids, file_name = "file", current if monthly else fresh, path.name
    else:
        # Quiet week: say so and carry new stories into the next period (BRD 2.3).
        included = []
        message = compose("notice", included, week, config, to)
        kind, run_ids, file_name = "notice", {}, None
    transport.send(message, key)
    delivery = ReportDelivery(
        id=key,
        week=week,
        fixture=demo,
        kind=kind,
        run_ids=run_ids,
        stories=len(included),
        file_name=file_name,
        recipients=len(to),
        transport=transport.name,
    )
    with Session(engine) as session:
        session.add(delivery)
        session.commit()
        return as_dict(delivery, sent=True)
