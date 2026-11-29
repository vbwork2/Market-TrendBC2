"""Curated market entities and read-only suggestions from published facts."""

import re
from collections import defaultdict
from collections.abc import Iterable
from datetime import date, timedelta
from functools import cached_property
from typing import Literal

from pydantic import Field, model_validator
from sqlalchemy import Engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from bc02.adapters.clients import EmbeddingClient
from bc02.chat.guard import mask_pii
from bc02.chat.retrieval import cosine
from bc02.config import Configuration, EntitySettings, StrictModel, read_yaml
from bc02.dashboard.repository import published_rows
from bc02.db.models import ApprovedEntity, CrawlRun
from bc02.pipeline.insights import MISSING, plain
from bc02.pipeline.topic_profiles import Row, day

EntityKind = Literal[
    "program",
    "public_facility",
    "facility",
    "private_group",
    "agency",
    "law",
    "subsidy",
    "company",
    "brand",
    "policy",
]


class Entity(StrictModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    name: str = Field(min_length=1)
    kind: EntityKind
    country: str = Field(min_length=1)
    aliases: list[str] = Field(default_factory=list)


class EntityCatalog(StrictModel):
    version: str = Field(min_length=1)
    exclude: list[str] = Field(default_factory=list)
    entities: list[Entity]

    @cached_property
    def by_alias(self) -> dict[tuple[str, str], Entity]:
        result: dict[tuple[str, str], Entity] = {}
        for entity in self.entities:
            for alias in (entity.name, *entity.aliases):
                key = (plain(alias), plain(entity.country))
                if not all(key) or (key in result and result[key].id != entity.id):
                    raise ValueError(
                        f"Invalid or duplicate entity alias in {entity.country}: {alias}"
                    )
                result[key] = entity
        return result

    @cached_property
    def excluded(self) -> set[str]:
        return {plain(name) for name in [MISSING, *self.exclude]}

    @model_validator(mode="after")
    def validate_catalog(self) -> "EntityCatalog":
        if len({entity.id for entity in self.entities}) != len(self.entities):
            raise ValueError("Duplicate entity id")
        if any(alias in self.excluded for alias, _ in self.by_alias):
            raise ValueError("An entity name or alias is also excluded")
        return self

    def canonical(self, entity: str, country: str) -> Entity | None:
        name = plain(entity)
        if name in self.excluded:
            return None
        return self.by_alias.get((name, plain(country)))

    def is_excluded(self, entity: str) -> bool:
        return plain(entity) in self.excluded


# Entities readers approved from the chatbot (table approved_entities), shared by every caller
# of load_entities() in this process. refresh_approved() reloads them from the database.
_approved: list[Entity] = []


def _merged(base: EntityCatalog, extra: list[Entity]) -> EntityCatalog:
    """The curated file plus approved entities; an approved row that conflicts is skipped."""
    entities = list(base.entities)
    for entity in extra:
        try:
            EntityCatalog(version=base.version, exclude=base.exclude, entities=[*entities, entity])
        except ValueError:
            continue
        entities.append(entity)
    return EntityCatalog(version=base.version, exclude=base.exclude, entities=entities)


def load_entities(config: Configuration) -> EntityCatalog:
    try:
        base = EntityCatalog.model_validate(read_yaml(config.entities_file))
    except FileNotFoundError:
        return EntityCatalog(version="disabled", entities=[])
    return _merged(base, _approved) if _approved else base


def refresh_approved(engine: Engine) -> None:
    """Reload approved entities; before the migration runs, the list stays as it was."""
    global _approved
    try:
        with Session(engine) as session:
            rows = session.scalars(select(ApprovedEntity).order_by(ApprovedEntity.created_at))
            _approved = [
                Entity.model_validate(
                    {"id": row.id, "name": row.name, "kind": row.kind, "country": row.country}
                )
                for row in rows
            ]
    except SQLAlchemyError:
        return


def approved_id(name: str, country: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", f"{plain(name)} {plain(country)}").strip("_")
    return f"approved_{slug}"[:80]


def approve_entity(
    engine: Engine, config: Configuration, name: str, kind: str, country: str
) -> Entity:
    """Add one reader-approved entity unless the catalogue already has it; returns the entry."""
    refresh_approved(engine)
    catalog = load_entities(config)
    if existing := catalog.canonical(name, country):
        return existing
    entity = Entity.model_validate(
        {"id": approved_id(name, country), "name": name.strip(), "kind": kind, "country": country}
    )
    if catalog.is_excluded(name) or not plain(entity.name):
        raise ValueError("Tên này nằm trong danh sách loại trừ của danh mục.")
    # Raises ValueError when the name clashes with an alias already in the catalogue.
    EntityCatalog(
        version=catalog.version, exclude=catalog.exclude, entities=[*catalog.entities, entity]
    )
    with Session(engine) as session:
        if session.get(ApprovedEntity, entity.id) is None:
            session.add(
                ApprovedEntity(
                    id=entity.id, name=entity.name, kind=entity.kind, country=entity.country
                )
            )
            session.commit()
    refresh_approved(engine)
    return entity


def entity_suggestions(
    rows: list[Row],
    entities: EntityCatalog,
    embed: EmbeddingClient,
    settings: EntitySettings,
    as_of: date,
) -> list[Row]:
    """Show candidates supported by distinct recent published stories."""
    oldest = as_of - timedelta(days=settings.suggest_window_days - 1)
    seen: dict[tuple[str, str], dict[str, Row]] = defaultdict(dict)
    labels: dict[tuple[str, str], str] = {}
    kinds: dict[tuple[str, str], set[str]] = defaultdict(set)
    for row in sorted(rows, key=lambda item: item["period_at"], reverse=True):
        published = day(row["published_date"]) or day(row["week"])
        if not published or not oldest <= published <= as_of:
            continue
        country = str(row["country"])
        for fact in row.get("facts", []):
            raw = str(fact["entity"]).strip()
            name = plain(raw)
            if (
                not name
                or name in entities.excluded
                or mask_pii(raw) != raw
                or entities.canonical(raw, country)
                or not row["links"]
            ):
                continue
            key = (name, country)
            labels.setdefault(key, raw)
            seen[key].setdefault(str(row["story_id"]), row)
            kinds[key].add(str(fact["kind"]))
    vectors: dict[str, list[float]] = {}

    def vector(text: str) -> list[float]:
        if text not in vectors:
            vectors[text] = embed.embed(text)
        return vectors[text]

    result: list[Row] = []
    for key, stories in seen.items():
        if len(stories) < settings.suggest_min_stories:
            continue
        country = key[1]
        name = labels[key]
        matches: dict[str, tuple[float, Entity]] = {}
        for entity in entities.entities:
            if plain(entity.country) == plain(country):
                similarity = max(
                    cosine(
                        [vector(alias) for alias in (entity.name, *entity.aliases)], vector(name)
                    )
                )
                matches[entity.id] = (similarity, entity)
        best = max(matches.values(), key=lambda match: match[0], default=None)
        alias = best[1] if best and best[0] >= settings.alias_cosine else None
        result.append(
            {
                "name": name,
                "country": country,
                "stories": len(stories),
                "kinds": sorted(kinds[key]),
                "alias_id": alias.id if alias else None,
                "example_urls": [row["links"][0] for row in list(stories.values())[:2]],
            }
        )
    return sorted(result, key=lambda item: (-item["stories"], item["country"], item["name"]))


def suggestions_for_corpus(
    engine: Engine, config: Configuration, embedding: EmbeddingClient, as_of: date
) -> list[Row]:
    entities = load_entities(config)
    if not entities.entities:
        return []
    rows = published_rows(engine, False, include_history=True, evidence=True)
    return entity_suggestions(rows, entities, embedding, config.pipeline.entities, as_of)


def save_suggestions(
    engine: Engine, config: Configuration, embedding: EmbeddingClient, run_id: str, as_of: date
) -> None:
    suggestions = suggestions_for_corpus(engine, config, embedding, as_of)
    with Session(engine) as session:
        run = session.get(CrawlRun, run_id, with_for_update=True)
        if run is not None:
            run.metrics = {**run.metrics, "entity_suggestions": suggestions}
            session.commit()


def latest_suggestions(engine: Engine) -> list[Row]:
    with Session(engine) as session:
        records: Iterable[Row] = session.scalars(
            select(CrawlRun.metrics)
            .where(
                CrawlRun.fixture.is_(False),
                CrawlRun.metrics["entity_suggestions"].is_not(None),
            )
            .order_by(CrawlRun.started_at.desc())
        )
        return next(
            (list(row["entity_suggestions"]) for row in records if "entity_suggestions" in row), []
        )
