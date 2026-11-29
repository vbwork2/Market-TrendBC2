"""Saved interests and suggestions from recent actions on published content."""

import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal
from uuid import uuid4

from pydantic import Field
from sqlalchemy import Engine, select, update
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from bc02.chat.store import purge_personal_data
from bc02.config import AssistantSettings, StrictModel
from bc02.db.models import UserEvent, UserProfile, utcnow
from bc02.pipeline.entities import EntityCatalog
from bc02.pipeline.insights import plain
from bc02.pipeline.topic_profiles import Row

EventKind = Literal["open_topic", "open_story", "add_brief", "follow"]
Interest = Literal["domains", "countries", "fact_kinds"]
INTERESTS: tuple[Interest, ...] = ("domains", "countries", "fact_kinds")


class WatchedEntity(StrictModel):
    name: str = Field(min_length=1, max_length=160)
    country: str = Field(default="", max_length=80)


class Profile(StrictModel):
    full_name: str = ""
    display_name: str = ""
    roles: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    countries: list[str] = Field(default_factory=list)
    fact_kinds: list[str] = Field(default_factory=list)
    detail: Literal["short", "full"] | None = None
    watched_entities: list[WatchedEntity] = Field(default_factory=list)
    report_audience: str = ""
    report_group: str = ""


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


def profile_names(engine: Engine) -> list[str]:
    with Session(engine) as session:
        return sorted(session.scalars(select(UserProfile.user_name)), key=str.casefold)


def create(engine: Engine, user: str) -> bool:
    user = user.strip()
    if not user or len(user) > 80 or "@" in user or any(ord(char) < 32 for char in user):
        raise ValueError("Nhập tên hồ sơ hợp lệ, tối đa 80 ký tự và không chứa email.")
    insert = postgres_insert if engine.dialect.name == "postgresql" else sqlite_insert
    statement = insert(UserProfile).values(user_name=user).on_conflict_do_nothing()
    with engine.begin() as connection:
        return connection.execute(statement).rowcount == 1


def update_fields(engine: Engine, user: str, **fields: object) -> None:
    with engine.begin() as connection:
        connection.execute(
            update(UserProfile)
            .where(UserProfile.user_name == user)
            .values(**fields, updated_at=utcnow())
        )


def watched_names(row: Row, profile: Profile, catalog: EntityCatalog) -> list[str]:
    country = row.get("country", "")
    names = {plain(fact["entity"]) for fact in row.get("facts", []) if fact.get("entity")}
    canonical = {
        entity.id
        for fact in row.get("facts", [])
        if fact.get("entity") and (entity := catalog.canonical(fact["entity"], country))
    }
    # 27/11/2026: a story that names the entity in its published title or summary also counts,
    # so a followed name without verified figures still shows its news.
    text = plain(f"{row.get('title', '')} {row.get('summary', '')}")

    def named(item: WatchedEntity) -> bool:
        entity = catalog.canonical(item.name, country)
        aliases = (entity.name, *entity.aliases) if entity else (item.name,)
        return any(
            len(alias) >= 3 and re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", text)
            for alias in map(plain, aliases)
        )

    return [
        item.name
        for item in profile.watched_entities
        if (not item.country or plain(item.country) == plain(country))
        and (
            plain(item.name) in names
            or (
                (entity := catalog.canonical(item.name, country)) is not None
                and entity.id in canonical
            )
            or named(item)
        )
    ]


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
