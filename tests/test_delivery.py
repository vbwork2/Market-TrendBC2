"""FR-07: Excel structure, weekly email decisions and the gate in front of real SMTP."""

import email
from datetime import date
from pathlib import Path

import pytest
from openpyxl import load_workbook
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from bc02.config import load_config
from bc02.dashboard.repository import published_rows
from bc02.db.models import ReportDelivery
from bc02.delivery import mail
from bc02.delivery.excel import (
    ENTITIES_SHEET,
    EVIDENCE_HEADER,
    FACTS_SHEET,
    HEADERS,
    NOTICE,
    STORIES_SHEET,
    SUMMARY_SHEET,
    build_workbook,
)
from bc02.delivery.job import deliver_week, delivery_status
from bc02.delivery.mail import OutboxTransport, compose, mail_transport, recipients
from bc02.pipeline.runner import run_fixture

# The fixture run publishes two stories in every scope.
STORIES = 2 * len(load_config().domains)


@pytest.fixture
def config(tmp_path: Path):
    value = load_config()
    value.pipeline.delivery.output_dir = tmp_path / "reports"
    value.pipeline.delivery.outbox_dir = tmp_path / "outbox"
    value.pipeline.delivery.outbox_only = False
    return value


def deliver(engine, config, day: date) -> dict:
    outbox = OutboxTransport(config.pipeline.delivery.outbox_dir)
    return deliver_week(engine, config, True, outbox, ["sales@example.invalid"], day)


def outbox_message(config, result: dict) -> email.message.EmailMessage:
    path = config.pipeline.delivery.outbox_dir / f"{result['id']}.eml"
    return email.message_from_bytes(path.read_bytes(), policy=email.policy.default)


def test_workbook_has_four_sheets_sorted_by_score(engine, config, tmp_path) -> None:
    run_fixture(engine, config)
    rows = published_rows(engine, demo=True)
    streams = {"web_crawl": {"collected": 4, "rejected": 1, "kept": 3, "rejected_rate": 25.0}}
    path = build_workbook(rows, streams, config, "2026-11-02", tmp_path / "w.xlsx")
    book = load_workbook(path)
    assert book.sheetnames == [STORIES_SHEET, SUMMARY_SHEET, FACTS_SHEET, ENTITIES_SHEET]
    stories = book[STORIES_SHEET]
    assert stories["A1"].value == NOTICE
    assert [cell.value for cell in stories[2]] == [*HEADERS, EVIDENCE_HEADER]
    scores = [row[HEADERS.index("Điểm xếp hạng")] for row in stories.iter_rows(3, values_only=True)]
    assert len(scores) == len(rows) == STORIES and scores == sorted(scores, reverse=True)
    first = dict(
        zip([*HEADERS, EVIDENCE_HEADER], next(stories.iter_rows(3, values_only=True)), strict=True)
    )
    assert first["Link gốc"].startswith("https://") and first["Cần kiểm tra"] == "Cần kiểm tra"
    assert first["Lý do"] and first["Số nguồn độc lập"] == 1
    summary = [row for row in book[SUMMARY_SHEET].iter_rows(values_only=True)]
    assert ("Dịch vụ mới", STORIES) in [row[:2] for row in summary]
    assert ("web_crawl", 4, 1, 3, 25.0) in [row[:5] for row in summary]


def test_web_text_never_becomes_a_formula(engine, config, tmp_path) -> None:
    run_fixture(engine, config)
    rows = published_rows(engine, demo=True)
    rows[0]["title"] = '=HYPERLINK("https://evil.invalid","x")'
    path = build_workbook(rows, {}, config, "2026-11-02", tmp_path / "w.xlsx")
    cells = [row[1] for row in load_workbook(path)[STORIES_SHEET].iter_rows(3)]
    assert all(cell.data_type == "s" for cell in cells)
    assert rows[0]["title"] in [cell.value for cell in cells]


def test_weekly_file_then_notice_then_new_period(engine, config) -> None:
    run_fixture(engine, config)
    first = deliver(engine, config, date(2026, 11, 4))
    assert first["sent"] and first["kind"] == "file" and first["stories"] == STORIES
    message = outbox_message(config, first)
    body = message.get_body(("plain",)).get_content()
    assert f"Số tin trong file: {STORIES}." in body and NOTICE in body and "https://" in body
    assert [part.get_filename() for part in message.iter_attachments()] == [first["file_name"]]
    # A rerun in the same week neither sends again nor writes a second record.
    again = deliver(engine, config, date(2026, 11, 6))
    assert not again["sent"] and again["id"] == first["id"]
    quiet = deliver(engine, config, date(2026, 11, 11))
    assert quiet["kind"] == "notice" and quiet["stories"] == 0
    assert "không có tin mới" in outbox_message(config, quiet).get_content()
    run_fixture(engine, config)
    fresh = deliver(engine, config, date(2026, 11, 18))
    assert fresh["kind"] == "file" and fresh["run_ids"] != first["run_ids"]
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(ReportDelivery)) == 3


def test_last_week_of_month_sends_at_least_one_file(engine, config) -> None:
    run_fixture(engine, config)
    assert deliver(engine, config, date(2026, 10, 5))["kind"] == "file"
    assert deliver(engine, config, date(2026, 11, 23))["kind"] == "notice"
    monthly = deliver(engine, config, date(2026, 11, 30))
    assert monthly["kind"] == "file" and monthly["stories"] == STORIES
    body = outbox_message(config, monthly).get_body(("plain",)).get_content()
    assert "tối thiểu 1 file mỗi tháng" in body


def test_no_published_period_sends_only_a_notice(engine, config) -> None:
    result = deliver(engine, config, date(2026, 11, 30))
    assert result["kind"] == "notice" and result["file_name"] is None


def test_email_lists_at_most_the_configured_top_stories(config) -> None:
    row = {
        "domain_id": "o_cu",
        "title": "Tin",
        "summary": "Trung tâm công bố gói lưu trú mới.",
        "week": "2026-10-26",
        "score": 0.5,
        "links": ["https://a.example.invalid/x"],
    }
    config.pipeline.delivery.top_stories_in_email = 1
    message = compose("file", [row, {**row, "title": "Tin hai"}], "2026-11-02", config, ["a@x"])
    body = message.get_content()
    assert "1 tin có điểm cao nhất" in body and "Tin hai" not in body
    assert "Tóm tắt kỳ 26/10/2026" in body
    assert row["summary"] in body and row["links"][0] in body


@pytest.mark.parametrize(
    "env,demo,error",
    [
        ({"EMAIL_PROVIDER": "sendgrid"}, False, ValueError),
        ({"EMAIL_PROVIDER": "smtp", "SMTP_HOST": ""}, False, ValueError),
    ],
)  # fmt: skip
def test_real_email_needs_live_data_and_smtp(monkeypatch, config, env, demo, error) -> None:
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    with pytest.raises(error):
        mail_transport(demo, config)


def test_fixture_delivery_always_uses_outbox_even_with_smtp_configured(monkeypatch, config):
    monkeypatch.setenv("EMAIL_PROVIDER", "smtp")
    monkeypatch.setenv("SMTP_HOST", "smtp.internal.invalid")

    def unexpected():
        pytest.fail("Fixture delivery must not initialize SMTP")

    monkeypatch.setattr(mail, "SmtpTransport", unexpected)
    assert isinstance(mail_transport(True, config), OutboxTransport)


def test_pilot_keeps_live_delivery_in_the_outbox(monkeypatch):
    monkeypatch.setenv("EMAIL_PROVIDER", "smtp")
    config = load_config()
    assert isinstance(mail_transport(False, config), OutboxTransport)


def test_delivery_status_reports_unresolved_live_weeks_without_recipients(engine):
    with Session(engine) as session:
        for index, (fixture, status) in enumerate(
            [(False, "pending"), (False, "uncertain"), (False, "sent"), (True, "uncertain")]
        ):
            session.add(
                ReportDelivery(
                    id=f"delivery-{index}",
                    week=f"2026-11-{2 + 7 * index:02}",
                    fixture=fixture,
                    kind="notice",
                    stories=0,
                    file_name=None,
                    transport="outbox",
                    status=status,
                )
            )
        session.commit()
    result = delivery_status(engine)
    assert set(result["needs_review"]) == {"delivery-0", "delivery-1"}
    assert {row["id"] for row in result["deliveries"]} == {"delivery-0", "delivery-1", "delivery-2"}
    assert next(row for row in result["deliveries"] if row["id"] == "delivery-2")["sent"]
    assert all("recipients" not in row for row in result["deliveries"])


def test_report_status_cli_is_read_only_and_does_not_send(engine, monkeypatch, capsys):
    import json

    from bc02 import cli

    monkeypatch.setenv("DATABASE_URL", str(engine.url))

    def unexpected(*args):
        pytest.fail("Status inspection must not migrate or initialize mail transport")

    monkeypatch.setattr(cli, "migrate", unexpected)
    monkeypatch.setattr(cli, "mail_transport", unexpected)
    path = Path(engine.url.database)
    before = path.read_bytes()
    cli.report_status()
    assert json.loads(capsys.readouterr().out) == {"deliveries": [], "needs_review": []}
    assert path.read_bytes() == before


def test_live_recipients_must_be_configured(monkeypatch) -> None:
    monkeypatch.delenv("REPORT_RECIPIENTS", raising=False)
    with pytest.raises(ValueError, match="D5"):
        recipients(demo=False)
    assert recipients(demo=True) == [mail.DEMO_RECIPIENT]
    assert recipients(demo=False, required=False) == []
    monkeypatch.setenv("REPORT_RECIPIENTS", "a@x.invalid, b@x.invalid")
    assert recipients(demo=False) == ["a@x.invalid", "b@x.invalid"]


def test_profile_groups_use_only_approved_environment_addresses(engine, monkeypatch) -> None:
    from bc02.assistant.profile import Profile, save

    save(engine, "sales", Profile(report_audience="Kinh doanh", report_group="sales"))
    save(engine, "ops", Profile(report_group="unconfigured"))
    monkeypatch.delenv("REPORT_RECIPIENTS", raising=False)
    monkeypatch.setenv(
        "REPORT_RECIPIENT_GROUPS",
        '{"sales":["a@example.invalid","a@example.invalid"],"unused":["b@example.invalid"]}',
    )
    assert recipients(demo=False, profiles=engine) == ["a@example.invalid"]
    assert recipients(demo=True, profiles=engine) == [mail.DEMO_RECIPIENT]
    save(engine, "sales", Profile())
    assert recipients(demo=False, profiles=engine, required=False) == []
    monkeypatch.setenv("REPORT_RECIPIENT_GROUPS", '{"outside":["invalid"]}')
    with pytest.raises(ValueError, match="REPORT_RECIPIENT_GROUPS"):
        recipients(demo=False, profiles=engine)


def test_approved_smtp_uses_the_configured_server(monkeypatch, config) -> None:
    sent: list = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            sent.append(("connect", host, port))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self):
            sent.append(("starttls",))

        def login(self, username, password):
            sent.append(("login", username))

        def send_message(self, message):
            sent.append(("send", message["To"]))

    monkeypatch.setattr(mail.smtplib, "SMTP", FakeSMTP)
    for key, value in {
        "EMAIL_PROVIDER": "smtp",
        "SMTP_HOST": "smtp.internal.invalid",
        "SMTP_USERNAME": "bc02",
    }.items():
        monkeypatch.setenv(key, value)
    transport = mail_transport(False, config)
    transport.send(compose("notice", [], "2026-11-02", config, ["a@x.invalid"]), "live-x")
    assert sent == [
        ("connect", "smtp.internal.invalid", 587),
        ("starttls",),
        ("login", "bc02"),
        ("send", "a@x.invalid"),
    ]
