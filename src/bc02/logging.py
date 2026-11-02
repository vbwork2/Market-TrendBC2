"""Emit valid JSON records even when messages contain quotes or newlines."""

import json
import logging


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps(
            {"level": record.levelname, "message": record.getMessage()}, ensure_ascii=False
        )
