"""Build a briefing draft from published records using deterministic filters."""

import re
from dataclasses import dataclass
from datetime import date

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.assistant.watch import restore_context
from bc02.chat.facts import fact_kinds
from bc02.chat.guard import refusal_kind
from bc02.config import Configuration
from bc02.db.models import TopicSummary, WatchedQuestion
from bc02.pipeline.discourse import load_codebook
from bc02.pipeline.entities import EntityCatalog, load_entities
from bc02.pipeline.insights import (
    FACT_KINDS,
    MISSING,
    coverage,
    fact_changes,
    fact_date_label,
    fact_rows,
    latest_versions,
    pathways,
    plain,
    report_signals,
    trail_of,
)
from bc02.pipeline.topic_profiles import Row, catalogue, day, matching, story_version
from bc02.pipeline.trends import week_range


@dataclass(frozen=True)
class Filters:
    domains: tuple[str, ...] = ()
    countries: tuple[str, ...] = ()
    kinds: tuple[str, ...] = ()
    topics: tuple[str, ...] = ()
    entity_ids: tuple[str, ...] = ()
    start: date | None = None
    end: date | None = None
    refusal: str | None = None


@dataclass(frozen=True)
class Section:
    title: str
    lines: tuple[str, ...]


def parse_goal(
    text: str,
    config: Configuration,
    entities: EntityCatalog | None = None,
    countries: tuple[str, ...] = (),
) -> Filters:
    catalog = entities or load_entities(config)
    cleaned = plain(text)

    def mentions(term: str) -> bool:
        return bool(term.strip() and re.search(rf"(?<!\w){re.escape(plain(term))}(?!\w)", cleaned))

    domains = tuple(
        pack.domain_id for pack in config.domains if mentions(pack.name) or mentions(pack.domain_id)
    )
    topics = tuple(
        topic.id
        for topic in catalogue(config).values()
        if (not domains or topic.scope in domains)
        and any(mentions(alias) for alias in (topic.name, *topic.aliases))
    )
    aliases = {
        **{country: country for country in (*countries, *(e.country for e in catalog.entities))},
        **config.pipeline.country_aliases,
    }
    markets = tuple(sorted({country for alias, country in aliases.items() if mentions(alias)}))
    entity_ids = tuple(
        entity.id
        for entity in catalog.entities
        if (not markets or entity.country in markets)
        and any(mentions(alias) for alias in (entity.name, *entity.aliases))
    )
    return Filters(
        domains=domains or tuple(dict.fromkeys(topic.split("/", 1)[0] for topic in topics)),
        countries=markets,
        kinds=tuple(sorted(fact_kinds(text, config))),
        topics=topics,
        entity_ids=entity_ids,
        refusal=refusal_kind(text, config.pipeline.chatbot),
    )


def scoped_rows(
    rows: list[Row],
    filters: Filters,
    config: Configuration,
    entities: EntityCatalog,
) -> list[Row]:
    topics = catalogue(config)
    result = []
    for row in rows:
        published = day(row["published_date"])
        if (
            (filters.domains and row["domain_id"] not in filters.domains)
            or (filters.countries and row["country"] not in filters.countries)
            or (
                filters.topics
                and not any(
                    topic in topics and matching(topics[topic], row) for topic in filters.topics
                )
            )
            or (filters.start and (published is None or published < filters.start))
            or (filters.end and (published is None or published > filters.end))
        ):
            continue
        facts = []
        for item in row.get("facts", []):
            if filters.kinds and item["kind"] not in filters.kinds:
                continue
            if filters.entity_ids:
                entity = entities.canonical(item["entity"], row["country"])
                if entity is None or entity.id not in filters.entity_ids:
                    continue
            facts.append(item)
        if facts or not (filters.kinds or filters.entity_ids):
            result.append({**row, "facts": facts})
    return result


def waiting_in_scope(watches: list[WatchedQuestion], filters: Filters) -> int:
    count = 0
    for item in watches:
        if item.status != "waiting":
            continue
        context = restore_context(item.context)
        if any(
            left and right and not set(left).intersection(right)
            for left, right in (
                (filters.domains, context.domains),
                (filters.countries, context.countries),
                (filters.kinds, item.context.get("fact_kinds", ())),
                (filters.topics, (context.topic_id,) if context.topic_id else ()),
            )
        ):
            continue
        if (filters.start and context.end and context.end < filters.start) or (
            filters.end and context.start and context.start > filters.end
        ):
            continue
        count += 1
    return count


def verified_summaries(engine: Engine) -> list[TopicSummary]:
    with Session(engine) as session:
        return list(
            session.scalars(
                select(TopicSummary)
                .where(TopicSummary.status == "verified")
                .order_by(
                    TopicSummary.week.desc(),
                    TopicSummary.created_at.desc(),
                )
            )
        )


def prep_sections(
    rows: list[Row],
    filters: Filters,
    config: Configuration,
    *,
    entities: EntityCatalog | None = None,
    watches: list[WatchedQuestion] | None = None,
    summaries: list[TopicSummary] | None = None,
) -> list[Section]:
    """Sections and citations for a draft, without model calls or storage."""
    if filters.refusal:
        return []
    entities = entities or load_entities(config)
    selected = scoped_rows(rows, filters, config, entities)
    settings = config.pipeline.assistant.prep
    names = {pack.domain_id: pack.name for pack in config.domains}
    sources: dict[str, int] = {}

    def references(urls: list[str]) -> str:
        return " · ".join(
            f"[Nguồn {sources.setdefault(url, len(sources) + 1)}](<{url}>)" for url in urls if url
        )

    current: list[str] = []
    versions = {story_version(row): row for row in selected}
    seen_topics: set[str] = set()
    for summary in summaries or []:
        if summary.status != "verified" or summary.topic_id in seen_topics:
            continue
        if filters.topics and summary.topic_id not in filters.topics:
            continue
        lines = []
        for sentence in summary.sentences:
            keys = [
                (summary.domain_id, story, summary.run_id)
                for story in sentence.get("story_ids", [])
            ]
            if keys and all(key in versions and versions[key]["links"] for key in keys):
                links = list(dict.fromkeys(url for key in keys for url in versions[key]["links"]))
                lines.append(f"- {sentence['text']} · {references(links)}")
        if lines:
            seen_topics.add(summary.topic_id)
            current.extend(lines)
    if not current:
        current = [
            f"- {signal['headline']} · {references(signal['links'])}"
            for signal in report_signals(selected, config, limit=5, entities=entities)
        ]

    facts = fact_rows(selected, names, entities)
    figures = [
        f"- {fact.get('entity_name', fact['entity'])} · {fact['country']}: "
        f"{fact['value']} {fact['unit']} · {fact_date_label(fact['kind'])} {fact['as_of']} · "
        f"tuần {week_range(fact['week'])} · {references([fact['url']])}"
        for fact in facts
        if fact["url"]
    ][: settings.max_facts]
    changes = []
    for change in fact_changes(selected, names, entities=entities):
        links = list(dict.fromkeys([*change["previous"]["links"], *change["row"]["links"]]))
        changes.append(
            f"- {change['entity']} · {change['country']}: {change['before']} → "
            f"{change['after']} {change['unit']} · {references(links)}"
        )
    roles = load_codebook().source_roles
    flows = []
    for row in sorted(
        latest_versions(selected),
        key=lambda item: -len({step["role"] for step in trail_of(item)}),
    )[: min(settings.max_stories, 3)]:
        paths = pathways([row], roles)
        if paths:
            flows.append(
                f"- {row['title']} · {paths[0]['Thứ tự xuất hiện']} · {references(row['links'])}"
            )

    countries, matrix = coverage(facts)
    by_kind = {item["Loại số liệu"]: item for item in matrix}
    kinds = [FACT_KINDS[kind] for kind in filters.kinds] if filters.kinds else list(by_kind)
    gaps = [
        f"- {kind} · {country}: chưa có số liệu đã kiểm chứng trong phạm vi."
        for kind in kinds
        for country in (filters.countries or tuple(countries))
        if country != MISSING and not by_kind.get(kind, {}).get(country, 0)
    ]
    if waiting := waiting_in_scope(watches or [], filters):
        gaps.append(f"- {waiting} câu hỏi của bạn đang chờ dữ liệu trong phạm vi.")
    related = [
        f"- {entity.name} · {entity.country}"
        for entity in entities.entities
        if entity.id in filters.entity_ids
    ]
    return [
        Section(title, tuple(lines or [f"- {MISSING}"]))
        for title, lines in [
            ("Tình hình hiện tại", current),
            ("Số liệu", figures),
            ("Thay đổi trong kỳ", changes),
            ("Luồng tin chính", flows),
            ("Khoảng trống", gaps),
            *([("Thực thể liên quan", related)] if related else []),
            ("Nguồn", [f"- [{number}](<{url}>)" for url, number in sources.items()]),
        ]
    ]
