"""Aggregate collection events; never expose article content to the dashboard."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class CollectionProgress:
    phase: str
    source_id: str
    completed: int
    total: int
    discovered: int = 0
    fetched: int = 0
    saved: int = 0
    failed: int = 0


ProgressCallback = Callable[[CollectionProgress], None]
