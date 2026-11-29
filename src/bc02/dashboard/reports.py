"""Downloadable reports and email previews from published live snapshots."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from bc02.config import Configuration
from bc02.dashboard.repository import published_rows, with_trails
from bc02.delivery.excel import build_workbook
from bc02.delivery.job import latest_streams
from bc02.delivery.mail import compose
from bc02.delivery.sections import report_sections
from bc02.pipeline.entities import refresh_approved
from bc02.pipeline.insights import report_signals
from bc02.pipeline.trends import week_start


@dataclass(frozen=True)
class ReportBundle:
    filename: str
    workbook: bytes
    email: bytes
    subject: str
    email_body: str
    stories: int
    periods: dict[str, str]
    period_dates: dict[str, str]


def report_week_options(rows: list[dict[str, Any]]) -> list[str]:
    weeks = sorted({row["week"] for row in rows}, reverse=True)
    return ([""] if any(row["current"] for row in rows) else []) + weeks


def published_report(
    engine: Engine,
    config: Configuration,
    today: date | None = None,
    *,
    week: str | None = None,
    snapshots: list[dict[str, Any]] | None = None,
    demo: bool = False,
) -> ReportBundle:
    """Build a preview without sending mail or reserving the weekly delivery slot."""
    timezone = ZoneInfo(config.pipeline.timezone)
    rows = (
        snapshots
        if snapshots is not None
        else with_trails(
            engine, published_rows(engine, demo=demo, include_history=True, evidence=True)
        )
    )
    every = rows
    if any(bool(row.get("fixture", False)) != demo for row in rows):
        raise ValueError("Report snapshots must match the requested data mode.")
    until = None
    if week is None:
        rows = [row for row in rows if row["current"]]
    else:
        rows = [row for row in rows if row["week"] == week]
        latest: dict[str, tuple[str, str, str]] = {}
        for row in rows:
            scope = row["domain_id"]
            period = (row["period_at"], row["period_executed_at"], row["run_id"])
            if scope not in latest or period > latest[scope]:
                latest[scope] = period
        rows = [row for row in rows if row["run_id"] == latest[row["domain_id"]][2]]
        until = datetime.combine(date.fromisoformat(week) + timedelta(days=7), time.min, timezone)
    if not rows:
        raise ValueError("Chưa có tin thật đã qua publish gate để tạo báo cáo.")
    week = week or (week_start(today) if today else max(row["week"] for row in rows))
    filename = f"BC02_xu_huong_{week}.xlsx"
    if demo:
        filename = "FIXTURE_" + filename
    refresh_approved(engine)
    with Session(engine) as session:
        streams = latest_streams(session, demo=demo, until=until)
    # Same inputs as the weekly job: earlier snapshots of the included scopes up to this week.
    scopes = {row["domain_id"] for row in rows}
    last = max(row["week"] for row in rows)
    earlier = [row for row in every if row["domain_id"] in scopes and row["week"] <= last]
    signals = report_signals(earlier, config)
    sections = report_sections(engine, rows, earlier, config, signals)
    with TemporaryDirectory(prefix="bc02-report-") as directory:
        path = build_workbook(
            rows,
            streams,
            config,
            week,
            Path(directory) / filename,
            history=earlier,
            signals=signals,
            sections=sections,
        )
        workbook = path.read_bytes()
        # A downloadable preview has no recipients and never uses an SMTP transport.
        message = compose("file", rows, week, config, [], path, signals=signals, sections=sections)
        if demo:
            message.replace_header("Subject", "[FIXTURE] " + str(message["Subject"]))
    body = message.get_body(("plain",))
    assert body is not None
    return ReportBundle(
        filename=filename,
        workbook=workbook,
        email=bytes(message),
        subject=str(message["Subject"]),
        email_body=body.get_content(),
        stories=len(rows),
        periods={row["domain_id"]: row["run_id"] for row in rows},
        period_dates={row["domain_id"]: row["period_at"] for row in rows},
    )
