"""Compose the weekly email and send it through an outbox file or the approved SMTP server."""

import os
import smtplib
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Protocol

from bc02.config import Configuration
from bc02.delivery.excel import NOTICE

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


def recipients(demo: bool) -> list[str]:
    values = [item.strip() for item in os.getenv("REPORT_RECIPIENTS", "").split(",")]
    values = [item for item in values if item]
    if demo:
        return values or [DEMO_RECIPIENT]
    if not values:
        raise ValueError("Set REPORT_RECIPIENTS to the approved recipient list (D5)")
    return values


def mail_transport(demo: bool, config: Configuration) -> MailTransport:
    """SMTP only for live data after blocklist approval; everything else goes to the outbox."""
    provider = os.getenv("EMAIL_PROVIDER", "outbox")
    if provider == "outbox":
        return OutboxTransport(config.pipeline.delivery.outbox_dir)
    if provider != "smtp":
        raise ValueError("Use the outbox for fixtures or the approved smtp provider")
    if demo or os.getenv("BLOCKLIST_APPROVED", "false").lower() != "true":
        raise RuntimeError("Email to users needs live data and BLOCKLIST_APPROVED=true")
    return SmtpTransport()


def compose(
    kind: str,
    rows: list[dict[str, Any]],
    week: str,
    config: Configuration,
    to: list[str],
    attachment: Path | None = None,
    monthly_minimum: bool = False,
) -> EmailMessage:
    settings = config.pipeline.delivery
    names = {pack.domain_id: pack.name for pack in config.domains}
    message = EmailMessage()
    message["Subject"] = settings.subject.format(week=week)
    message["From"] = os.getenv("REPORT_SENDER", "bc02-report@example.invalid")
    message["To"] = ", ".join(to)
    if kind == "notice":
        body = [
            f"Tuần {week} không có tin mới đạt kiểm tra chất lượng.",
            "Tin mới sẽ được gộp sang kỳ sau.",
        ]
    else:
        top = sorted(rows, key=lambda row: -float(row["score"]))[: settings.top_stories_in_email]
        body = [f"Số tin trong file: {len(rows)}."]
        if monthly_minimum:
            body.append(
                "Tuần này không có tin mới; file tổng hợp các tin đang hiển thị để bảo đảm "
                "tối thiểu 1 file mỗi tháng."
            )
        body.append(f"{len(top)} tin có điểm cao nhất:")
        for index, row in enumerate(top, 1):
            link = row["links"][0] if row["links"] else config.pipeline.extraction["missing_value"]
            body.append(
                f"{index}. [{names.get(row['domain_id'], row['domain_id'])}] {row['title']} "
                f"(điểm {float(row['score']):.3f})\n   {link}"
            )
    message.set_content("\n".join([*body, "", NOTICE]))
    if attachment is not None:
        message.add_attachment(
            attachment.read_bytes(), maintype=XLSX[0], subtype=XLSX[1], filename=attachment.name
        )
    return message
