"""Downloadable reports and email previews from current published live snapshots."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from bc02.config import Configuration
from bc02.dashboard.repository import published_rows
from bc02.delivery.excel import build_workbook
from bc02.delivery.job import latest_streams
from bc02.delivery.mail import compose
from bc02.pipeline.trends import week_start


@dataclass(frozen=True)
class ReportBundle:
    filename: str
    workbook: bytes
    email: bytes
    stories: int
    periods: dict[str, str]


def published_report(
    engine: Engine, config: Configuration, today: date | None = None
) -> ReportBundle:
    """Build a preview without sending mail or reserving the weekly delivery slot."""
    rows = published_rows(engine, demo=False)
    if not rows:
        raise ValueError("Chưa có tin thật đã qua publish gate để tạo báo cáo.")
    week = week_start(today or date.today())
    filename = f"BC02_xu_huong_{week}.xlsx"
    with Session(engine) as session:
        streams = latest_streams(session, demo=False)
    with TemporaryDirectory(prefix="bc02-report-") as directory:
        path = build_workbook(rows, streams, config, week, Path(directory) / filename)
        workbook = path.read_bytes()
        # A downloadable preview has no recipients and never uses an SMTP transport.
        message = compose("file", rows, week, config, [], path)
    return ReportBundle(
        filename,
        workbook,
        bytes(message),
        len(rows),
        {str(row["domain_id"]): str(row["run_id"]) for row in rows},
    )
