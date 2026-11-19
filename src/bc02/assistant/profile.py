"""Saved interests and suggestions from recent actions on published content."""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal
from uuid import uuid4

from pydantic import Field
from sqlalchemy import Engine, select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from bc02.chat.store import purge_personal_data
from bc02.config import AssistantSettings, StrictModel
from bc02.db.models import UserEvent, UserProfile, utcnow
from bc02.pipeline.topic_profiles import Row

EventKind = Literal["open_topic", "open_story", "add_brief", "follow"]
Interest = Literal["domains", "countries", "fact_kinds"]
INTERESTS: tuple[Interest, ...] = ("domains", "countries", "fact_kinds")


class Profile(StrictModel):
    roles: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    countries: list[str] = Field(default_factory=list)
    fact_kinds: list[str] = Field(default_factory=list)
    detail: Literal["short", "full"] | None = None


@dataclass(frozen=True)
class Suggestion:
    field: Interest
    value: str
    count: int


def load(engine: Engine, user: str) -> Profile | None:
    if not user.strip():
        return None
    with Session(engine) as session:
        row = session.get(UserProfile, user.strip())
        return Profile.model_validate(row, from_attributes=True) if row else None


def save(engine: Engine, user: str, profile: Profile) -> None:
    user = user.strip()
    if not user:
        raise ValueError("A name is required to save a profile")
    values = {**profile.model_dump(), "updated_at": utcnow()}
    insert = postgres_insert if engine.dialect.name == "postgresql" else sqlite_insert
    statement = insert(UserProfile).values(user_name=user, **values)
    with engine.begin() as connection:
        connection.execute(
            statement.on_conflict_do_update(index_elements=["user_name"], set_=values)
        )


def delete_all(engine: Engine, user: str) -> None:
    purge_personal_data(engine, user)


def facets(row: Row) -> dict[str, list[str]]:
    return {
        "domains": [row["domain_id"]] if row.get("domain_id") else [],
        "countries": [row["country"]] if row.get("country") else [],
        "fact_kinds": sorted({fact["kind"] for fact in row.get("facts", [])}),
    }


def matches(row: Row, profile: Profile) -> bool:
    """Match any choice within a field and require each selected field to match."""
    selected = {field: getattr(profile, field) for field in INTERESTS if getattr(profile, field)}
    row_facets = facets(row)
    return bool(selected) and all(
        set(values).intersection(row_facets[field]) for field, values in selected.items()
    )


def log_event(
    engine: Engine,
    user: str,
    kind: EventKind,
    target: str,
    row: Row,
    now: datetime | None = None,
) -> None:
    user = user.strip()
    if not user:
        return
    with Session(engine) as session:
        session.add(
            UserEvent(
                id=str(uuid4()),
                user_name=user,
                kind=kind,
                target=target,
                facets=facets(row),
                created_at=now or utcnow(),
            )
        )
        session.commit()


def suggestions(
    engine: Engine,
    user: str,
    profile: Profile,
    settings: AssistantSettings,
    now: datetime | None = None,
) -> list[Suggestion]:
    user = user.strip()
    if not user:
        return []
    at = now or utcnow()
    cutoff = at - timedelta(days=settings.event_days)
    with Session(engine) as session:
        counts = Counter(
            (field, value)
            for event in session.scalars(
                select(UserEvent.facets).where(
                    UserEvent.user_name == user,
                    UserEvent.created_at >= cutoff,
                    UserEvent.created_at <= at,
                )
            )
            for field in INTERESTS
            for value in set(event.get(field, [])) - set(getattr(profile, field))
        )
    return [
        Suggestion(field, value, count)
        for (field, value), count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        if count >= settings.suggest_after_events
    ]
