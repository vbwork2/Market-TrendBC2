"""A2: what changed in published snapshots since the reader's previous visit.

Everything is assembled by code from published fields; there is no model call. The notable
items reuse the rules of "Điều đáng chú ý", so the digest and the weekly report never disagree.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import Engine
from sqlalchemy.dialects import postgresql, sqlite

from bc02.assistant.profile import INTERESTS, Profile, matches, watched_names
from bc02.config import Configuration
from bc02.db.models import UserVisit, utcnow
from bc02.pipeline.entities import EntityCatalog, load_entities
from bc02.pipeline.insights import fact_changes, latest_new, published_after, report_signals
from bc02.pipeline.topic_profiles import Row, story_version
from bc02.pipeline.trends import unique_rows


@dataclass(frozen=True)
class Digest:
    since: datetime
    absence: timedelta
    stories: int
    changes: int
    items: list[Row]
    # The profile removed every notable item.
    filtered_out: bool
    # Some newer snapshot had no recorded publication time, so it was compared by week.
    by_week: bool


def aware(moment: datetime | None) -> datetime | None:
    """SQLite returns naive datetimes; stored visits are always UTC."""
    if moment is None or moment.tzinfo is not None:
        return moment
    return moment.replace(tzinfo=UTC)


def record_visit(engine: Engine, user: str, now: datetime | None = None) -> datetime | None:
    """Move the stored visit forward and return the previous one; call once per session."""
    at = now or utcnow()
    insert = postgresql.insert if engine.dialect.name == "postgresql" else sqlite.insert
    # Two sessions for the same reader can start together. Shift the visit in one statement.
    statement = insert(UserVisit).values(user_name=user, previous_at=None, current_at=at)
    statement = statement.on_conflict_do_update(
        index_elements=[UserVisit.user_name],
        set_={"previous_at": UserVisit.current_at, "current_at": statement.excluded.current_at},
        where=UserVisit.current_at < statement.excluded.current_at,
    )
    with engine.begin() as connection:
        previous = connection.scalar(statement.returning(UserVisit.previous_at))
    return aware(previous)


def digest_counts(
    rows: list[Row],
    config: Configuration,
    since: datetime,
    entities: EntityCatalog | None = None,
) -> tuple[int, int]:
    """Count newly seen stories and weekly fact changes across the entire absence."""
    names = {pack.domain_id: pack.name for pack in config.domains}
    return len(latest_new(rows, since)), len(fact_changes(rows, names, since, entities=entities))


def absence_digest(
    rows: list[Row],
    config: Configuration,
    profile: Profile | None,
    since: datetime | None,
    now: datetime,
) -> Digest | None:
    """Counts and notable items published after `since`, or None for a short or first visit."""
    settings = config.pipeline.assistant.digest
    if since is None or now - since < timedelta(hours=settings.min_absence_hours):
        return None
    # Legacy snapshots store a local week without the actual publication time.
    since = since.astimezone(ZoneInfo(config.pipeline.timezone))
    snapshots = unique_rows(rows)
    entities = load_entities(config)
    stories, changes = digest_counts(rows, config, since, entities)
    signals = report_signals(
        rows,
        config,
        since=since,
        limit=max(len(snapshots), 1),
        entities=entities,
    )
    by_version = {story_version(row): row for row in rows}
    # A saved profile with no interest or watched entity selected filters nothing.
    if (
        profile is not None
        and not any(getattr(profile, field) for field in INTERESTS)
        and not profile.watched_entities
    ):
        profile = None
    kept = [
        item
        for item in signals
        if profile is None
        or matches(by_version[item["version"]], profile)
        or (
            profile.watched_entities
            and watched_names(by_version[item["version"]], profile, entities)
        )
    ]
    if profile is not None and profile.watched_entities:
        # Prioritize developments tied directly to the user's watched entities.
        kept.sort(
            key=lambda item: not bool(watched_names(by_version[item["version"]], profile, entities))
        )
    return Digest(
        since=since,
        absence=now - since,
        stories=stories,
        changes=changes,
        items=kept[: settings.max_items],
        filtered_out=bool(signals) and not kept,
        by_week=any(
            not row.get("snapshot_published_at") and published_after(row, since)
            for row in snapshots
        ),
    )
