import json
import logging

from bc02.logging import JsonFormatter


def test_quotes_and_newlines_remain_valid_json() -> None:
    record = logging.LogRecord(
        "bc02", logging.WARNING, "", 1, 'Failure: "example"\nretry', (), None
    )
    assert json.loads(JsonFormatter().format(record))["message"] == 'Failure: "example"\nretry'
