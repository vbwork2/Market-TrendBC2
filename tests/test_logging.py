import json
import logging
import sys

from bc02.logging import JsonFormatter


def test_quotes_and_newlines_remain_valid_json() -> None:
    record = logging.LogRecord(
        "bc02", logging.WARNING, "", 1, 'Failure: "example"\nretry', (), None
    )
    assert json.loads(JsonFormatter().format(record))["message"] == 'Failure: "example"\nretry'


def test_exception_traceback_is_kept() -> None:
    # Scheduler job failures were logged without the cause (audit 24/11/2026).
    try:
        raise ValueError("poll failed")
    except ValueError:
        record = logging.LogRecord("bc02", logging.ERROR, "", 1, "Job raised", (), sys.exc_info())
    payload = json.loads(JsonFormatter().format(record))
    assert "ValueError: poll failed" in payload["exception"]
