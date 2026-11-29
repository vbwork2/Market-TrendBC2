"""Strict, pure functions over the chatbot's already authorized published rows."""

import json
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date
from itertools import groupby
from typing import Any

from pydantic import ConfigDict, Field, ValidationError, field_validator

from bc02.adapters.clients import MISSING
from bc02.assistant.market_summary import TREND_NOTE
from bc02.assistant.market_summary import open_questions as report_questions
from bc02.chat.context import ChatContext, comparison_date, previous_question
from bc02.chat.facts import STORY_COUNT, count_only, report_counts, report_facts, scoped_packs
from bc02.chat.index import story_text
from bc02.chat.retrieval import bm25, ranked
from bc02.config import Configuration, StrictModel
from bc02.pipeline.entities import load_entities
from bc02.pipeline.insights import (
    FACT_KINDS,
    evidence_text,
    fact_rows,
    first_sources,
    latest_versions,
    numeric,
    observed_day,
    pathways,
    plain,
    report_signals,
    trail_of,
)
from bc02.pipeline.insights import (
    fact_changes as changed_facts,
)
from bc02.pipeline.topic_profiles import Row, catalogue, changes, matching, story_version, timeline
from bc02.pipeline.trends import unique_rows, week_range, weekly_topic_counts

Rows = list[Row]
MISSING_CELL = "Chưa thấy trong nguồn đã thu"
# Field names a filter can empty a result on, as shown to the reader.
FIELD_LABELS = {"country": "quốc gia", "kind": "loại số liệu"}
# A request for every matching story: the application lists them all, not the model.
LIST_ALL = re.compile(
    r"\b(?:liet ke|danh sach|ke ra)\b.*\b(?:tat ca|toan bo|day du)\b"
    r"|\b(?:tat ca|toan bo) (?:cac |nhung )?(?:tin|bai)\b"
)


class ToolArgumentError(ValueError):
    def __init__(self, field: str, message: str) -> None:
        super().__init__(message)
        self.field = field


class Filters(StrictModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    scope: str | None = Field(default=None, max_length=100, description="A scope ID or null.")
    country: str | None = Field(
        default=None, max_length=100, description="The country name in Vietnamese, or null."
    )
    week: str | None = Field(
        default=None, max_length=10, description="The Monday of the report in YYYY-MM-DD, or null."
    )

    @field_validator("week")
    @classmethod
    def monday(cls, value: str | None) -> str | None:
        if value is not None:
            day = date.fromisoformat(value)
            if value != day.isoformat() or day.weekday() != 0:
                raise ValueError("Use the Monday date of a published week.")
        return value


class Search(Filters):
    query: str = Field(min_length=1, max_length=400, description="Short search keywords.")


class Story(Filters):
    story_id: str = Field(min_length=1, max_length=100)
    run_id: str | None = Field(default=None, max_length=100)


class Stories(Filters):
    story_ids: list[str] = Field(min_length=1, max_length=8)


class Period(Filters):
    end_week: str | None = Field(
        default=None, max_length=10, description="The last Monday of a range, or null."
    )

    @field_validator("end_week")
    @classmethod
    def monday_end(cls, value: str | None) -> str | None:
        return Filters.monday(value)


class Lookup(Filters):
    kind: str | None = Field(
        default=None, max_length=50, description=f"One of {', '.join(FACT_KINDS)}, or null."
    )
    entity: str | None = Field(
        default=None, max_length=150, description="The name of one entity or package, or null."
    )

    @field_validator("kind")
    @classmethod
    def fact_kind(cls, value: str | None) -> str | None:
        if value is not None and value not in FACT_KINDS:
            raise ValueError("Use a supported fact kind.")
        return value


class Compare(Lookup):
    entities: list[str] = Field(min_length=1, max_length=6)
    countries: list[str] | None = Field(default=None, max_length=8)

    @field_validator("entities", "countries")
    @classmethod
    def bounded_text(cls, values: list[str] | None) -> list[str] | None:
        if values is not None and any(not value.strip() or len(value) > 150 for value in values):
            raise ValueError("Names must contain between 1 and 150 characters.")
        return values


class TopicTimeline(Period):
    topic_id: str = Field(min_length=1, max_length=150)


@dataclass
class Record:
    data: Any
    sources: Rows = field(default_factory=list)
    story: bool = False
    links: tuple[str, ...] = ()


class Found(list[Record]):
    """Records from one tool call, the number that matched before any cut and, if empty, why."""

    def __init__(self, records: Iterable[Record] = (), total: int = 0) -> None:
        super().__init__(records)
        self.total = max(len(self), total)
        self.empty_reason: Row | None = None


@dataclass
class PublishedCorpus:
    rows: Rows
    config: Configuration
    market: dict[str, list[Record]] = field(default_factory=dict)
    # Every published (scope, week) the answer may know of, also outside the resolved rows.
    periods: set[tuple[str, str]] = field(default_factory=set)

    @property
    def names(self) -> dict[str, str]:
        return {pack.domain_id: pack.name for pack in self.config.domains}

    def published(self) -> set[tuple[str, str]]:
        return self.periods or {(row["domain_id"], row["week"]) for row in self.rows}

    def filter(self, args: Filters) -> Rows:
        if args.scope is not None and args.scope not in self.names:
            raise ToolArgumentError("scope", "Unknown scope.")
        if isinstance(args, Period) and args.end_week:
            if args.week and args.week > args.end_week:
                raise ToolArgumentError("end_week", "Week range is reversed.")
            return [
                row
                for row in self.rows
                if (not args.scope or row["domain_id"] == args.scope)
                and (not args.country or plain(row["country"]) == plain(args.country))
                and (not args.week or row["week"] >= args.week)
                and row["week"] <= args.end_week
            ]
        return [
            row
            for row in self.rows
            if (not args.scope or row["domain_id"] == args.scope)
            and (not args.country or plain(row["country"]) == plain(args.country))
            and (not args.week or row["week"] == args.week)
        ]


def _search(rows: Rows, query: str, text: Callable[[Row], str] = story_text) -> Rows:
    keys = {str(index): row for index, row in enumerate(rows)}
    return [
        keys[key] for key in ranked(bm25([text(row) for row in rows], query), list(keys), False)
    ]


def _story(row: Row, *, detail: bool = False, source_limit: int | None = 6) -> Record:
    data = {
        "story_id": row["story_id"],
        "scope": row["domain_id"],
        "week": row["week"],
        "run_id": row["run_id"],
        "country": row["country"],
        "title": row["title"][:250],
        "summary": row["summary"][:700],
        "evidence": evidence_text(row),
    }
    if detail:
        sources = []
        for step in trail_of(row)[:source_limit]:
            source = {key: step.get(key) for key in ("url", "published_at", "role", "host")}
            published = observed_day(step)
            source["publication_date"] = published.isoformat() if published else MISSING
            sources.append(source)
        data.update(
            claims=row.get("claims", [])[:6],
            facts=row.get("facts", [])[:6],
            contradictions=row.get("contradictions", [])[:4],
            sources=sources or row["links"][:source_limit],
            review_status="Cần kiểm tra" if row["flags"] else "",
        )
    return Record(data, [row], story=True)


def search_stories(corpus: PublishedCorpus, args: Search) -> Found:
    rows = latest_versions(corpus.filter(args))
    matched = _search(rows, args.query)
    return Found([_story(row) for row in matched[:8]], len(matched))


def get_story(corpus: PublishedCorpus, args: Story, *, source_limit: int | None = 6) -> Found:
    rows = [
        row
        for row in corpus.filter(args)
        if row["story_id"] == args.story_id and (not args.run_id or row["run_id"] == args.run_id)
    ]
    versions = latest_versions(rows)
    return Found(
        [_story(row, detail=True, source_limit=source_limit) for row in versions[:4]], len(versions)
    )


def period_report(corpus: PublishedCorpus, args: Period) -> Found:
    rows = corpus.filter(args)
    if not rows:
        return Found()
    scopes = sorted({row["domain_id"] for row in rows})
    weeks = sorted({row["week"] for row in rows})
    requested = weeks if args.week or args.end_week else []
    lines, stories = report_facts(rows, corpus.config, scopes, requested)
    numbers = {
        item["scope"]: item for item in report_counts(rows, corpus.config, scopes, requested)
    }
    counted_rows = unique_rows(rows)
    if not args.week and not args.end_week:
        current_scopes = {row["domain_id"] for row in counted_rows if row["current"]}
        counted_rows = [
            row for row in counted_rows if row["current"] or row["domain_id"] not in current_scopes
        ]
    counts = []
    for pack, line in zip(scoped_packs(corpus.config, scopes), lines, strict=True):
        counted = [row for row in counted_rows if row["domain_id"] == pack.domain_id]
        counts.append(Record(line, counted))
        # The same counts as numeric fields, next to the sentence they were computed with.
        if pack.domain_id in numbers:
            counts.append(Record(numbers[pack.domain_id], counted))
    versions = {story_version(row): row for row in rows}
    signals = [
        Record(
            {key: item[key] for key in ("headline", "kind", "evidence", "gap")},
            [versions[item["version"]]],
        )
        for item in report_signals(rows, corpus.config)
    ]
    if not args.week and not args.end_week:
        weeks = sorted({row["week"] for row in rows if row["current"]})
    market = [
        record
        for week in weeks
        for record in corpus.market.get(week, ())
        if all(story_version(row) in versions for row in record.sources)
        and not args.scope
        and not args.country
    ]
    found = [*counts, *signals, *market, *(_story(row) for row in stories)]
    # Only the top stories of each scope are listed; the counts cover all of them.
    return Found(found, len(found) - len(stories) + sum(item["total"] for item in numbers.values()))


def verify_claim(corpus: PublishedCorpus, args: Search) -> Found:
    rows = [
        row
        for row in latest_versions(corpus.filter(args))
        if row.get("claims") or row.get("contradictions")
    ]
    matched = _search(
        rows,
        args.query,
        lambda item: f"{story_text(item)} {item.get('claims')} {item.get('contradictions')}",
    )
    result = Found(total=len(matched))
    for row in matched[:5]:
        result.append(
            Record(
                {
                    "title": row["title"],
                    "claims": row.get("claims", [])[:6],
                    "contradictions": row.get("contradictions", [])[:4],
                    "evidence": evidence_text(row),
                },
                [row],
            )
        )
    return result


def summarize_stories(corpus: PublishedCorpus, args: Stories) -> list[Record]:
    rows = latest_versions(corpus.filter(args))
    return [
        _story(row)
        for story in dict.fromkeys(args.story_ids)
        for row in rows
        if row["story_id"] == story
    ]


def _facts(rows: Rows, corpus: PublishedCorpus, kind: str | None) -> list[Row]:
    return [
        fact
        for fact in fact_rows(rows, corpus.names, load_entities(corpus.config))
        if not kind or fact["kind"] == kind
    ]


def _entity_match(fact: Row, entity: str) -> bool:
    return plain(entity) in {
        plain(str(fact.get(key, ""))) for key in ("entity", "entity_name", "entity_id")
    }


def _facts_for_entity(
    facts: Rows, entity: str, corpus: PublishedCorpus, *, allow_partial: bool = False
) -> Rows:
    catalog = load_entities(corpus.config)
    exact = [
        fact
        for fact in facts
        if _entity_match(fact, entity)
        or (
            (canonical := catalog.canonical(entity, fact["country"])) is not None
            and fact.get("entity_id") == canonical.id
        )
    ]
    query = plain(entity)
    if exact or not allow_partial or not query:
        return exact
    matches = [fact for fact in facts if f" {query} " in f" {plain(fact['entity'])} "]
    identities = {
        (fact.get("entity_id") or plain(fact["entity"]), plain(fact["country"])) for fact in matches
    }
    return matches if len(identities) == 1 else []


def _fact(fact: Row, versions: dict[tuple[str, str, str], Row]) -> Record:
    return Record(
        {
            key: fact.get(key)
            for key in (
                "entity",
                "entity_name",
                "country",
                "kind_label",
                "value",
                "unit",
                "as_of",
                "week",
                "evidence",
            )
        },
        [versions[fact["version"]]],
    )


def lookup_facts(corpus: PublishedCorpus, args: Lookup) -> Found:
    rows = corpus.filter(args)
    versions = {story_version(row): row for row in rows}
    facts = _facts(rows, corpus, args.kind)
    if args.entity:
        facts = _facts_for_entity(facts, args.entity, corpus, allow_partial=True)
    limit = corpus.config.pipeline.chatbot.max_fact_items
    return Found([_fact(fact, versions) for fact in facts[:limit]], len(facts))


def fact_changes(corpus: PublishedCorpus, args: Lookup) -> Found:
    # The requested week is the new side of the comparison.
    rows = corpus.filter(args.model_copy(update={"week": None}))
    catalog = load_entities(corpus.config)
    if args.week:
        rows = [row for row in rows if row["week"] <= args.week]
    changes = [
        item
        for item in changed_facts(rows, corpus.names, entities=catalog)
        if (not args.week or item["after_week"] == args.week)
        and (not args.kind or item["kind"] == args.kind)
    ]
    if args.entity:
        changes = _facts_for_entity(changes, args.entity, corpus, allow_partial=True)
    result = []
    for item in changes:
        fields = (
            "entity",
            "country",
            "kind_label",
            "before",
            "after",
            "unit",
            "before_week",
            "after_week",
            "before_as_of",
            "after_as_of",
            "direction",
        )
        data = {key: item[key] for key in fields}
        before, after = numeric(item["before"]), numeric(item["after"])
        if before is not None and after is not None and item["unit"].strip() not in {"", MISSING}:
            data["absolute_change"] = abs(after - before)
        result.append(Record(data, [item["previous"], item["row"]]))
    return Found(result[:12], len(result))


def compare_entities(corpus: PublishedCorpus, args: Compare) -> Found:
    rows = corpus.filter(args)
    facts = _facts(rows, corpus, args.kind)
    versions = {story_version(row): row for row in rows}
    countries = list(dict.fromkeys(args.countries or sorted({fact["country"] for fact in facts})))
    if args.country:
        countries = [country for country in countries if plain(country) == plain(args.country)]
    result: list[Record] = []
    total = 0
    for entity in dict.fromkeys(args.entities):
        matches = _facts_for_entity(facts, entity, corpus)
        for country in countries:
            found = [fact for fact in matches if plain(fact["country"]) == plain(country)]
            total += max(1, len(found))
            if found:
                result.extend(_fact(fact, versions) for fact in found[:3])
            else:
                result.append(Record({"entity": entity, "country": country, "value": MISSING_CELL}))
    return Found(result, total)


def topic_timeline(corpus: PublishedCorpus, args: TopicTimeline) -> Found:
    topic = catalogue(corpus.config).get(args.topic_id)
    if not topic:
        raise ToolArgumentError("topic_id", "Unknown topic.")
    rows = [row for row in corpus.filter(args) if matching(topic, row)]
    changes_by_version = {
        story_version(item.row): item.kind
        for week in {row["week"] for row in rows}
        for item in changes(rows, [topic], [row for row in rows if row["week"] == week])
    }
    result = []
    for row in timeline(rows, topic):
        record = _story(row)
        record.data["change"] = changes_by_version.get(story_version(row), "")
        record.data["published_date"] = row["published_date"]
        result.append(record)
    return Found(result[:8], len(result))


def information_flow(corpus: PublishedCorpus, args: Period) -> Found:
    from bc02.pipeline.discourse import load_codebook

    rows = latest_versions(corpus.filter(args))
    if not rows:
        return Found()
    roles = load_codebook().source_roles
    summary = Record(
        {
            "first_sources": first_sources(rows, roles),
            "pathways": pathways(rows, roles),
            "note": "Thứ tự quan sát theo ngày đăng của nguồn.",
        }
    )
    return Found([summary, *(_story(row, detail=True) for row in rows[:5])], 1 + len(rows))


def trend_counts(
    corpus: PublishedCorpus,
    args: Period,
    *,
    visual_topic: str | None = None,
    visual_weeks: Sequence[str] = (),
) -> list[Record]:
    rows = unique_rows(corpus.filter(args))
    result = []
    for pack in corpus.config.domains:
        scoped = [row for row in rows if row["domain_id"] == pack.domain_id]
        if visual_topic is not None:
            if pack.domain_id != args.scope or (visual_topic and visual_topic not in pack.topics):
                continue
            contributing = [
                row for row in scoped if not visual_topic or visual_topic in row["topics"]
            ]
            counts_by_week = Counter(row["week"] for row in contributing)
            known = corpus.published()
            visual_counts = {
                week: counts_by_week[week] if (pack.domain_id, week) in known else None
                for week in visual_weeks
            }
            result.append(
                Record(
                    {
                        "scope": pack.domain_id,
                        "topic": pack.topics.get(visual_topic, ""),
                        "counts": visual_counts,
                    },
                    contributing,
                )
            )
            continue
        counts = weekly_topic_counts(scoped, pack.domain_id, corpus.config)
        for topic_id, label in pack.topics.items():
            if label in counts:
                sources = [row for row in scoped if topic_id in row["topics"]]
                result.append(
                    Record(
                        {
                            "scope": pack.domain_id,
                            "topic": label,
                            "counts": counts[label],
                            "total": sum(counts[label].values()),
                            "note": TREND_NOTE,
                        },
                        sources[: corpus.config.pipeline.chatbot.chunk_top_k],
                    )
                )
    return result


def entity_aliases(entity: str) -> list[str]:
    aliases = [entity]
    for capitalized, words in groupby(entity.split(), key=lambda word: word[0].isupper()):
        name = list(words)
        if capitalized:
            aliases.extend(" ".join(name[start:]) for start in range(len(name) - 1))
    return list(dict.fromkeys(aliases))


def mentioned_entities(corpus: PublishedCorpus, query: str) -> dict[str, Rows]:
    """Resolve full fact names and their multiword proper names in the question."""
    text = plain(query)
    matched: dict[str, Rows] = defaultdict(list)
    for row in corpus.rows:
        for entity in {fact["entity"] for fact in row["facts"]}:
            aliases = (plain(alias) for alias in entity_aliases(entity))
            if any(
                alias and re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", text) for alias in aliases
            ):
                matched[entity].append(row)
    return matched


def named_matches(corpus: PublishedCorpus, query: str) -> Rows:
    """Find explicitly named stories without replacing a missing match with unrelated rows."""
    rows = corpus.rows
    excluded = {
        plain(value) for value in [*corpus.names.values(), *(row["country"] for row in rows)]
    }
    tokens = re.findall(r"\w+|[^\w\s]", query)
    ignore = r"\b(?:" + "|".join(re.escape(value) for value in sorted(excluded) if value) + r")\b"
    names = {
        name.strip()
        for title_case, group in groupby(
            tokens, key=lambda word: word.isalpha() and word[0].isupper() and not word.isupper()
        )
        if title_case
        for name in re.split(ignore, plain(" ".join(group)))
        if len(name.split()) > 1
    }
    if not names:
        return []
    matches = []
    for row in rows:
        label = plain(" ".join([row["title"], *(fact["entity"] for fact in row["facts"])]))
        if any(re.search(rf"(?<!\w){re.escape(name)}(?!\w)", label) for name in names):
            matches.append(row)
    return matches


def _story_observations(
    records: list[Record], corpus: PublishedCorpus, question: str, context: ChatContext
) -> None:
    query = plain(question)
    reference = comparison_date(question) if re.search(r"\b(?:hieu luc|ap dung)\b", query) else None
    weeks = set(context.weeks)
    observed: dict[tuple[str, str, str, str], set[str]] = defaultdict(set)

    def key(row: Row, fact: Row) -> tuple[str, str, str, str]:
        return row["domain_id"], row["country"], fact["kind"], plain(fact["entity"])

    if len(weeks) > 1:
        for row in corpus.rows:
            for fact in row["facts"]:
                if fact["value"] != MISSING:
                    observed[key(row, fact)].add(row["week"])
    for record in records:
        row = record.sources[0]
        facts = []
        for fact in record.data["facts"]:
            item = fact.copy()
            if len(weeks) > 1:
                item["requested_weeks_without_verified_fact"] = sorted(
                    weeks - observed[key(row, fact)]
                )
            if reference and fact["kind"] == "policy":
                try:
                    effective = date.fromisoformat(fact["as_of"])
                except ValueError:
                    pass
                else:
                    item["comparison_date"] = reference.isoformat()
                    item["stated_date_reached"] = reference >= effective
            facts.append(item)
        record.data["facts"] = facts


def initial_records(
    corpus: PublishedCorpus, question: str, history: str, context: ChatContext
) -> list[Record]:
    """Use the resolved slice and lexical retrieval before asking the model to call tools."""
    query = plain(question)
    weeks = context.weeks
    scope = context.domains[0] if len(context.domains) == 1 else None
    counts: list[Record] = []
    if STORY_COUNT.search(query):
        period = Period(
            scope=scope,
            week=min(weeks) if weeks else None,
            end_week=max(weeks) if len(weeks) > 1 else None,
        )
        if topic := catalogue(corpus.config).get(context.topic_id):
            counts = [
                record
                for record in trend_counts(corpus, period)
                if record.data["topic"] == topic.name and record.data["scope"] == topic.scope
            ]
        elif scope:
            reports = period_report(corpus, period)
            if count_only(question) and re.search(r"\bchi can tong(?: so)?[?!. ]*$", query):
                counts = [
                    Record(f"{record.data['total']} tin đã xuất bản.", record.sources)
                    for record in reports
                    if isinstance(record.data, dict) and "by_country" in record.data
                ]
            else:
                counts = [record for record in reports if isinstance(record.data, str)]
        if counts and count_only(question):
            return counts
    if previous := previous_question(question, history):
        query = f"{query} {plain(previous)}"
    pool = corpus.rows if len(weeks) > 1 else latest_versions(corpus.rows)
    candidates_pool = (
        named_matches(PublishedCorpus(pool, corpus.config), question)
        or named_matches(PublishedCorpus(pool, corpus.config), previous)
        or pool
    )
    candidates = _search(
        candidates_pool,
        query,
        lambda row: plain(
            story_text(row) + " " + " ".join(fact["entity"] for fact in row["facts"])
        ),
    )[:4]
    records = [_story(row, detail=True) for row in candidates]
    _story_observations(records, corpus, question, context)
    if context.countries and weeks:
        covered = {row["country"] for row in corpus.rows}
        if missing := sorted(set(context.countries) - covered):
            records.append(
                Record({"report_weeks": list(weeks), "countries_without_published_rows": missing})
            )
    if len(weeks) == 2 and re.search(
        r"\b(?:chenh lech|lech bao nhieu|thay doi|tang|giam)\b", query
    ):
        versions = {story_version(row) for row in candidates}
        computed = [
            record
            for record in fact_changes(corpus, Lookup(scope=scope, week=max(weeks)))
            if record.data["before_week"] == min(weeks)
            and all(story_version(row) in versions for row in record.sources)
        ]
        return [*counts, *computed, *records]
    return [*counts, *records]


def full_listing(corpus: PublishedCorpus, question: str, context: ChatContext) -> list[Record]:
    """Every published story in the resolved slice, when the question asks to list them all.

    The list is built from all matching rows, so it does not depend on the context size.
    """
    if not LIST_ALL.search(plain(question)):
        return []
    topic = catalogue(corpus.config).get(context.topic_id)
    rows = [
        row
        for row in latest_versions(corpus.rows)
        if (not context.domains or row["domain_id"] in context.domains)
        and (not context.weeks or row["week"] in context.weeks)
        and (not context.countries or row["country"] in context.countries)
        and (topic is None or matching(topic, row))
    ]
    if not rows:
        return []
    rows.sort(key=lambda row: (row["week"], float(row["score"])), reverse=True)
    return [
        Record(f"Danh sách đầy đủ gồm {len(rows)} tin đã xuất bản khớp phạm vi đã hỏi."),
        *(
            Record(
                f"{row['title'][:250]} · {row['country']} · tuần {week_range(row['week'])}",
                [row],
                links=tuple(row["links"][:1]),
            )
            for row in rows
        ),
    ]


def empty_reason(corpus: PublishedCorpus, args: Filters) -> Row:
    """Why a tool found nothing: no snapshot for the week, a filter that removed every row,
    an unknown entity, or no match. The reason never says why a period was held."""
    end = getattr(args, "end_week", None)
    weeks = [week for week in (args.week, end) if week]

    def requested(week: str) -> bool:
        return (not args.week or week >= args.week) and week <= end if end else week == args.week

    if weeks and not corpus.filter(args.model_copy(update={"country": None})):
        if any(
            requested(week) and (not args.scope or scope == args.scope)
            for scope, week in corpus.published()
        ):
            # Published, but outside the scope, period or country resolved for this question.
            return {
                "code": "no_rows_after_filter",
                "field": "week",
                "text": "Kỳ này đã xuất bản nhưng nằm ngoài phạm vi đang tra của câu hỏi.",
            }
        return {
            "code": "no_snapshot_for_week",
            "text": "Chưa có kỳ đã xuất bản cho tuần "
            + " đến tuần ".join(week_range(week) for week in weeks)
            + " trong phạm vi được tra.",
        }
    rows = corpus.filter(args)
    field = "country" if args.country and not rows else None
    if field is None and isinstance(args, Lookup):
        names = [plain(name) for name in (args.entity, *getattr(args, "entities", [])) if name]
        # Any published fact whose entity contains the name, even when several entities do.
        entities = {plain(str(fact["entity"])) for fact in _facts(corpus.rows, corpus, None)}
        if args.kind and not _facts(rows, corpus, args.kind):
            field = "kind"
        elif names and not any(
            f" {name} " in f" {entity} " for name in names for entity in entities
        ):
            text = "Chưa thấy tên này trong số liệu đã xuất bản."
            return {"code": "unknown_entity", "text": text}
        elif names:
            return {
                "code": "no_rows_after_filter",
                "field": "entity",
                "text": "Tên này chưa khớp đúng một thực thể trong kỳ và bộ lọc được hỏi; "
                "cần nêu tên đầy đủ hoặc quốc gia.",
            }
    if field:
        return {
            "code": "no_rows_after_filter",
            "field": field,
            "text": f"Kỳ đã xuất bản không có bản ghi khớp {FIELD_LABELS[field]} được hỏi.",
        }
    return {"code": "no_match", "text": "Không có bản ghi đã xuất bản khớp yêu cầu."}


def open_questions(corpus: PublishedCorpus, args: Filters) -> list[Record]:
    rows = corpus.filter(args)
    return [
        Record(
            question, [row for row in rows if set(row["links"]).intersection(question["links"])][:5]
        )
        for question in report_questions(rows, corpus.config)
    ]


Tool = tuple[type[Filters], Callable[[PublishedCorpus, Any], list[Record]]]
TOOLS: dict[str, Tool] = {
    "search_stories": (Search, search_stories),
    "get_story": (Story, get_story),
    "period_report": (Period, period_report),
    "verify_claim": (Search, verify_claim),
    "summarize_stories": (Stories, summarize_stories),
    "lookup_facts": (Lookup, lookup_facts),
    "fact_changes": (Lookup, fact_changes),
    "compare_entities": (Compare, compare_entities),
    "topic_timeline": (TopicTimeline, topic_timeline),
    "information_flow": (Period, information_flow),
    "trend_counts": (Period, trend_counts),
    "open_questions": (Filters, open_questions),
}
# "Use when / not for" with one short argument example (TODO 7.1 C, 24/11/2026).
DESCRIPTIONS = {
    "search_stories": "Use when you need story IDs or stories on a subject from short keywords "
    "in published titles and summaries. Not for counts or figures. "
    'Example: {"query": "gói ở cữ Lá Cọ", "scope": "o_cu"}.',
    "get_story": "Use when you have a story_id and need its sources, publication dates, claims, "
    "facts or conditions. Not for finding stories. "
    'Example: {"story_id": "<id from search_stories>"}.',
    "period_report": "Use when the question asks for the total published story count of a "
    "scope and week, its breakdown by country or topic, or a report summary. Not for topic "
    'trends across weeks. Example: {"scope": "o_cu", "week": "2026-11-09"}.',
    "verify_claim": "Use when the question asks whether a statement is supported or which of "
    "conflicting figures is right. Not for plain lookups. "
    'Example: {"query": "giá gói 14 ngày"}.',
    "summarize_stories": "Use when you already have several story_ids and need their published "
    'summaries. Not for search. Example: {"story_ids": ["<id>", "<id>"]}.',
    "lookup_facts": "Use when the question asks for a verified figure such as a price, fee, "
    "duration, capacity or policy amount. Not for source details or conditions; use get_story. "
    'Example: {"kind": "price", "entity": "Lá Cọ", "country": "Hàn Quốc"}.',
    "fact_changes": "Use when the question asks how a figure changed between published periods. "
    "Pass the later Monday as week. Not for a single period. "
    'Example: {"kind": "price", "week": "2026-11-16"}.',
    "compare_entities": "Use when the question compares a figure across several named entities "
    "or countries; missing cells are marked. Not for one entity. "
    'Example: {"entities": ["Lá Cọ"], "countries": ["Hàn Quốc", "Việt Nam"]}.',
    "topic_timeline": "Use when the question asks for the milestones of a topic across periods. "
    "Needs a scope/topic ID from the topics list. Not for counts. "
    'Example: {"topic_id": "o_cu/gia_goi_dich_vu"}.',
    "information_flow": "Use when the question asks which source group published first or the "
    "order of sources by date. Not for figures. "
    'Example: {"scope": "thai_san", "country": "Nhật Bản"}.',
    "trend_counts": "Use when the question asks for story counts per topic and week. Not for "
    'a scope total; use period_report. Example: {"scope": "o_cu", "end_week": "2026-11-16"}.',
    "open_questions": "Use when the question asks what is still unknown, missing or "
    'conflicting. Not for answers themselves. Example: {"scope": "ho_tro_sinh_san"}.',
}


def definitions() -> list[Row]:
    result = []
    for name, (arguments, _) in TOOLS.items():
        schema = arguments.model_json_schema()
        schema["required"] = list(schema["properties"])
        for item in schema["properties"].values():
            item.pop("default", None)
        result.append(
            {
                "type": "function",
                "name": name,
                "description": DESCRIPTIONS[name],
                "parameters": schema,
                "strict": True,
            }
        )
    return result


def run(corpus: PublishedCorpus, name: str, args: Filters) -> Found:
    """Run one tool on validated arguments and say why the result is empty, if it is."""
    records = TOOLS[name][1](corpus, args)
    found = records if isinstance(records, Found) else Found(records)
    if not found:
        found.empty_reason = empty_reason(corpus, args)
    return found


def parse(name: str, arguments: str) -> Filters:
    if name not in TOOLS or len(arguments) > 4000:
        raise ValueError("Unknown tool or oversized arguments.")
    return TOOLS[name][0].model_validate_json(arguments)


def execute(corpus: PublishedCorpus, name: str, arguments: str) -> Found:
    return run(corpus, name, parse(name, arguments))


def call_key(name: str, args: Filters) -> str:
    """The same tool with the same arguments, ignoring case, accents and list order."""

    def normal(value: Any) -> Any:
        if isinstance(value, str):
            return plain(value)
        if isinstance(value, list):
            return sorted(normal(item) for item in value)
        return value

    values = {key: normal(value) for key, value in args.model_dump().items()}
    return name + json.dumps(values, sort_keys=True, ensure_ascii=False)


def argument_feedback(name: str, error: ValueError) -> Row:
    """Report schema fields and error codes without echoing argument values or extra keys."""
    feedback: Row = {"error": "Invalid tool arguments."}
    if isinstance(error, ToolArgumentError):
        feedback.update(field=error.field, detail=str(error))
    elif isinstance(error, ValidationError):
        fields = TOOLS[name][0].model_fields
        issues = {}
        for issue in error.errors(include_input=False, include_context=False, include_url=False):
            location = issue["loc"]
            field = location[0] if location and location[0] in fields else "arguments"
            issues[field] = issue["type"]
        feedback["issues"] = issues
    return feedback
