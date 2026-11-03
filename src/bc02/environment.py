"""Load simple KEY=value settings without evaluating shell commands or variables."""

import os
import re
from collections.abc import MutableMapping
from pathlib import Path


def load_environment(
    path: Path = Path(".env"), environ: MutableMapping[str, str] | None = None
) -> None:
    """Keep process settings ahead of local defaults; preserve literal secret characters."""
    if not path.is_file():
        return
    target = os.environ if environ is None else environ
    settings: dict[str, str] = {}
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not separator or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            raise ValueError(f"Invalid environment assignment at line {number}")
        if value.startswith(("'", '"')):
            if len(value) < 2 or value[-1] != value[0]:
                raise ValueError(f"Unclosed environment quote at line {number}")
            value = value[1:-1]
        settings[key] = value
    # Parse the complete file before changing the process environment.
    for key, value in settings.items():
        target.setdefault(key, value)
