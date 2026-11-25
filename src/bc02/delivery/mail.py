"""Compose the weekly email and send it through an outbox file or the approved SMTP server."""

import json
import os
import re
import smtplib
from collections import Counter, defaultdict
from email.errors import HeaderParseError
from email.headerregistry import Address
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Protocol

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.assistant.market_summary import MARKET_HEADING
from bc02.config import Configuration
from bc02.db.models import UserProfile
from bc02.delivery.excel import NOTICE
from bc02.delivery.sections import ReportSections
from bc02.pipeline.insights import SIGNAL_NOTE
from bc02.pipeline.trends import week_range

XLSX = ("application", "vnd.openxmlformats-officedocument.spreadsheetml.sheet")
DEMO_RECIPIENT = "bc02-demo@example.invalid"


class MailTransport(Protocol):
    name: str

    def send(self, message: EmailMessage, key: str) -> None: ...


class OutboxTransport:
    """Writes .eml files for developers; nothing leaves the machine."""

    name = "outbox"

    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def send(self, message: EmailMessage, key: str) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        (self.directory / f"{key}.eml").write_bytes(bytes(message))


class SmtpTransport:
    name = "smtp"

    def __init__(self) -> None:
        self.host = os.getenv("SMTP_HOST", "")
        self.port = int(os.getenv("SMTP_PORT", "587"))
        self.username = os.getenv("SMTP_USERNAME", "")
        self.password = os.getenv("SMTP_PASSWORD", "")
        self.starttls = os.getenv("SMTP_STARTTLS", "true").lower() == "true"
        if not self.host:
            raise ValueError("Set SMTP_HOST for the approved internal mail server")

    def send(self, message: EmailMessage, key: str) -> None:
        with smtplib.SMTP(self.host, self.port, timeout=30) as smtp:
            if self.starttls:
                smtp.starttls()
            if self.username:
                smtp.login(self.username, self.password)
            smtp.send_message(message)


def recipient_groups() -> dict[str, list[str]]:
    try:
        groups = json.loads(os.getenv("REPORT_RECIPIENT_GROUPS", "") or "{}")
        if not isinstance(groups, dict):
            raise ValueError
        result: dict[str, list[str]] = {}
        for name, addresses in groups.items():
            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", name) or not addresses:
                raise ValueError
            if not isinstance(addresses, list) or not all(
                isinstance(item, str) for item in addresses
            ):
                raise ValueError
            parsed = [Address(addr_spec=item.strip()) for item in addresses]
            if not all(address.username and address.domain for address in parsed):
                raise ValueError
            result[name] = [address.addr_spec for address in parsed]
    except (ValueError, TypeError, HeaderParseError):
        raise ValueError(
            "REPORT_RECIPIENT_GROUPS phải là JSON gồm mã nhóm và danh sách email hợp lệ."
        ) from None
    return result


def recipients(demo: bool, *, required: bool = True, profiles: Engine | None = None) -> list[str]:
    values = [item.strip() for item in os.getenv("REPORT_RECIPIENTS", "").split(",")]
    values = [item for item in values if item]
    if demo:
        return values or [DEMO_RECIPIENT]
    if profiles is not None and (groups := recipient_groups()):
        with Session(profiles) as session:
            assigned = session.scalars(select(UserProfile.report_group).distinct()).all()
        values.extend(address for key in sorted(assigned) for address in groups.get(key, []))
        values = list({address.casefold(): address for address in values}.values())
    if not values and required:
        raise ValueError("Set REPORT_RECIPIENTS or assign an approved recipient group (D5)")
    return values


def mail_transport(demo: bool, config: Configuration) -> MailTransport:
    """SMTP only for live data with EMAIL_PROVIDER=smtp; everything else goes to the outbox."""
    if demo or config.pipeline.delivery.outbox_only:
        return OutboxTransport(config.pipeline.delivery.outbox_dir)
    provider = os.getenv("EMAIL_PROVIDER", "outbox")
    if provider == "outbox":
        return OutboxTransport(config.pipeline.delivery.outbox_dir)
    if provider != "smtp":
        raise ValueError("Use the outbox for fixtures or the approved smtp provider")
    return SmtpTransport()


def report_lines(items: list[dict[str, Any]]) -> list[str]:
    return [
        f"- {item['text']}" + (" · " + " · ".join(item["links"]) if item["links"] else "")
        for item in items
    ]


def section_lines(section: str, groups: list[tuple[str, list[dict[str, Any]]]]) -> list[str]:
    lines = ["", section]
    for heading, items in groups:
        if items:
            lines.extend([heading, *report_lines(items)])
    return lines


def compose(
    kind: str,
    rows: list[dict[str, Any]],
    week: str,
    config: Configuration,
    to: list[str],
    attachment: Path | None = None,
    monthly_minimum: bool = False,
    signals: list[dict[str, Any]] | None = None,
    sections: ReportSections | None = None,
) -> EmailMessage:
    settings = config.pipeline.delivery
    names = {pack.domain_id: pack.name for pack in config.domains}
    message = EmailMessage()
    message["Subject"] = settings.subject.format(week=week_range(week))
    message["From"] = os.getenv("REPORT_SENDER", "bc02-report@example.invalid")
    message["To"] = ", ".join(to)
    if kind == "notice":
        body = [
            *([NOTICE] if settings.extra_sections else []),
            f"Tuần {week_range(week)} không có tin mới đạt kiểm tra chất lượng.",
            "Tin mới sẽ được gộp sang kỳ sau.",
        ]
    else:
        top = sorted(rows, key=lambda row: -float(row["score"]))[: settings.top_stories_in_email]
        extra = settings.extra_sections
        body = [NOTICE] if extra else [f"Số tin trong file: {len(rows)}."]
        if extra and sections and sections.market:
            body.extend(section_lines(MARKET_HEADING, sections.market))
        if monthly_minimum:
            body.append(
                "Tuần này không có tin mới; file tổng hợp các tin đang hiển thị để bảo đảm "
                "tối thiểu 1 file mỗi tháng."
            )
        periods: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            periods[row.get("week", week)].append(row)
        labels = config.pipeline.dimension_labels
        missing = config.pipeline.extraction["missing_value"]
        if signals:
            # Rule-based items from the same snapshots as the attached workbook.
            body.extend(["", "Điều đáng chú ý", SIGNAL_NOTE])
            for index, item in enumerate(signals, 1):
                scope = names.get(item["domain_id"], item["domain_id"])
                gap = f" · Còn thiếu: {item['gap']}" if item["gap"] else ""
                body.extend(
                    [
                        f"{index}. [{scope}] {item['kind']}: {item['headline']}",
                        f"   Độ chắc: {item['certainty']}{gap}",
                        *([f"   Mức bằng chứng: {item['evidence']}"] if extra else []),
                        f"   Nguồn: {item['links'][0] if item['links'] else missing}",
                    ]
                )
            body.append("")
        if extra:
            body.append(f"{len(top)} tin có điểm cao nhất")
        else:
            body.append(
                f"Email tóm tắt {len(top)} tin có điểm cao nhất. File đính kèm có sheet "
                "Danh sách tin, Tổng hợp kỳ và Số liệu thị trường."
            )
        for period, period_rows in sorted(periods.items(), reverse=True):
            scopes = Counter(row["domain_id"] for row in period_rows)
            body.extend(["", f"Tóm tắt kỳ {week_range(period)}"])
            if pending := sum(bool(row.get("translation_pending")) for row in period_rows):
                body.append(f"{pending} tin còn nội dung đang chờ bản dịch tiếng Việt.")
            for scope, count in sorted(scopes.items()):
                body.append(f"- {names.get(scope, scope)} · {count} tin")
            dimensions = Counter(row["dimension"] for row in period_rows if row.get("dimension"))
            if dimensions:
                breakdown = ", ".join(
                    f"{labels.get(dimension, dimension)} ({count} tin)"
                    for dimension, count in dimensions.most_common()
                )
                body.append(f"Nội dung theo nhóm: {breakdown}.")
            for index, row in enumerate(top, 1):
                if row.get("week", week) != period:
                    continue
                scope = row["domain_id"]
                link = row["links"][0] if row["links"] else missing
                summary = row.get("summary") or missing
                body.extend(
                    [
                        "",
                        f"{index}. [{names.get(scope, scope)}] {row['title']} "
                        f"(điểm {float(row['score']):.3f})",
                        f"   Nội dung tóm tắt: {summary}",
                        f"   Nguồn: {link}",
                    ]
                )
        if extra and sections:
            if sections.topics:
                body.extend(section_lines("Tình hình chủ đề", sections.topics))
            if sections.questions:
                body.extend(["", "Nên tìm hiểu thêm", *report_lines(sections.questions)])
        if extra:
            body.extend(["", f"Số tin trong file: {len(rows)}."])
    if not settings.extra_sections:
        body.extend(["", NOTICE])
    message.set_content("\n".join(body))
    if attachment is not None:
        message.add_attachment(
            attachment.read_bytes(), maintype=XLSX[0], subtype=XLSX[1], filename=attachment.name
        )
    return message
