"""Decide what the weekly email carries: new periods, a no-news notice or the monthly minimum."""

from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.config import Configuration
from bc02.dashboard.repository import published_rows, with_trails
from bc02.db.locks import ensure_lock, job_lock
from bc02.db.models import CrawlRun, CrawlUrl, ReportDelivery, utcnow
from bc02.delivery.excel import build_workbook
from bc02.delivery.mail import MailTransport, compose
from bc02.delivery.sections import report_sections
from bc02.pipeline.entities import refresh_approved
from bc02.pipeline.insights import report_signals
from bc02.pipeline.report import frontier_totals
from bc02.pipeline.trends import week_start


def latest_streams(
    session: Session, demo: bool, *, until: datetime | None = None
) -> dict[str, dict[str, Any]]:
    """Count links first seen in the seven days before the requested cutoff or now.

    Fixture runs and databases without a frontier fall back to the most recent collection.
    """
    # SQLite stores timestamps without offsets, so compare every cutoff in UTC.
    end = (until or utcnow()).astimezone(UTC)
    since = end - timedelta(days=7)
    if not demo:
        links = list(
            session.execute(
                select(CrawlUrl.stream, CrawlUrl.source_id, CrawlUrl.status).where(
                    CrawlUrl.first_seen_at >= since, CrawlUrl.first_seen_at < end
                )
            ).tuples()
        )
        if links:
            errors: dict[str, set[str]] = {}
            polls = session.scalars(
                select(CrawlRun).where(
                    CrawlRun.fixture.is_(False),
                    CrawlRun.started_at >= since,
                    CrawlRun.started_at < end,
                )
            )
            for run in polls:
                for source_id, stats in run.metrics.get("sources", {}).items():
                    if stats.get("error"):
                        errors.setdefault(str(stats.get("stream", "")), set()).add(source_id)
            return frontier_totals(links, errors)
    query = select(CrawlRun).where(CrawlRun.fixture == demo).order_by(CrawlRun.started_at.desc())
    if until is not None:
        query = query.where(CrawlRun.started_at >= since, CrawlRun.started_at < end)
    runs = session.scalars(query)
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
        "status": delivery.status,
    }


def delivery_status(engine: Engine) -> dict[str, Any]:
    """Expose transport outcomes separately from publication and workbook generation."""
    with Session(engine) as session:
        rows = session.scalars(
            select(ReportDelivery)
            .where(ReportDelivery.fixture.is_(False))
            .order_by(ReportDelivery.week.desc())
        )
        deliveries = [
            {**as_dict(row, sent=row.status == "sent"), "created_at": row.created_at.isoformat()}
            for row in rows
        ]
    return {
        "deliveries": deliveries,
        "needs_review": [row["id"] for row in deliveries if row["status"] != "sent"],
    }


def deliver_week(
    engine: Engine,
    config: Configuration,
    demo: bool,
    transport: MailTransport,
    to: list[str],
    today: date | None = None,
) -> dict[str, Any]:
    with job_lock(
        engine, "delivery", timedelta(minutes=config.pipeline.delivery.lock_ttl_minutes)
    ) as holder:
        return deliver_locked(engine, config, demo, transport, to, today, holder)


def deliver_locked(
    engine: Engine,
    config: Configuration,
    demo: bool,
    transport: MailTransport,
    to: list[str],
    today: date | None,
    holder: str,
) -> dict[str, Any]:
    """Send at most one email per week; reruns in the same week return the earlier record."""
    # The Thực thể sheet includes entities readers added from the chatbot.
    refresh_approved(engine)
    settings = config.pipeline.delivery
    week = week_start(today or utcnow().astimezone(ZoneInfo(config.pipeline.timezone)).date())
    key = f"{'fixture' if demo else 'live'}-{week}"
    with Session(engine) as session:
        existing = session.get(ReportDelivery, key)
        if existing is not None:
            return as_dict(existing, sent=False)
        files = list(
            session.scalars(
                select(ReportDelivery).where(
                    ReportDelivery.fixture == demo,
                    ReportDelivery.kind == "file",
                    ReportDelivery.status == "sent",
                )
            )
        )
        streams = latest_streams(session, demo)
    # History and evidence feed the facts sheet, changed facts and notable items.
    history = with_trails(engine, published_rows(engine, demo, include_history=True, evidence=True))
    rows = [row for row in history if row["current"]]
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
        scopes = {row["domain_id"] for row in included}
        earlier = [row for row in history if row["domain_id"] in scopes]
        signals = report_signals(earlier, config)
        sections = report_sections(engine, included, earlier, config, signals)
        path = build_workbook(
            included,
            streams,
            config,
            week,
            settings.output_dir / f"BC02_xu_huong_{key}.xlsx",
            history=earlier,
            signals=signals,
            sections=sections,
        )
        message = compose("file", included, week, config, to, path, monthly, signals, sections)
        kind, run_ids, file_name = "file", current if monthly else fresh, path.name
    else:
        # Quiet week: say so and carry new stories into the next period (BRD 2.3).
        included = []
        message = compose("notice", included, week, config, to)
        kind, run_ids, file_name = "notice", {}, None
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
        status="pending",
    )
    with Session(engine) as session:
        ensure_lock(session, "delivery", holder)
        session.add(delivery)
        session.commit()
    try:
        with Session(engine) as session:
            ensure_lock(session, "delivery", holder)
        transport.send(message, key)
    except BaseException:
        # SMTP may have accepted the message before disconnecting. Never resend blindly.
        with Session(engine) as session:
            row = session.get(ReportDelivery, key)
            assert row is not None
            row.status = "uncertain"
            session.commit()
        raise
    with Session(engine) as session:
        completed = session.get(ReportDelivery, key)
        assert completed is not None
        completed.status = "sent"
        session.commit()
        return as_dict(completed, sent=True)
