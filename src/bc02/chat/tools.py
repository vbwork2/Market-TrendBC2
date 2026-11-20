"""Strict, pure functions over the chatbot's already authorized published rows."""

import re
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from itertools import groupby
from typing import Any

from pydantic import ConfigDict, Field, ValidationError, field_validator

from bc02.adapters.clients import MISSING
from bc02.assistant.market_summary import TREND_NOTE
from bc02.assistant.market_summary import open_questions as report_questions
from bc02.chat.context import ChatContext, comparison_date
from bc02.chat.facts import report_facts, scoped_packs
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
from bc02.pipeline.trends import unique_rows, weekly_topic_counts

Rows = list[Row]
MISSING_CELL = "Chưa thấy trong nguồn đã thu"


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


@dataclass
class PublishedCorpus:
    rows: Rows
    config: Configuration
    market: dict[str, list[Record]] = field(default_factory=dict)

    @property
    def names(self) -> dict[str, str]:
        return {pack.domain_id: pack.name for pack in self.config.domains}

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


def _story(row: Row, *, detail: bool = False) -> Record:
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
        for step in trail_of(row)[:6]:
            source = {key: step.get(key) for key in ("url", "published_at", "role", "host")}
            published = observed_day(step)
            source["publication_date"] = published.isoformat() if published else MISSING
            sources.append(source)
        data.update(
            claims=row.get("claims", [])[:6],
            facts=row.get("facts", [])[:6],
            contradictions=row.get("contradictions", [])[:4],
            sources=sources or row["links"][:6],
            review_status="Cần kiểm tra" if row["flags"] else "",
        )
    return Record(data, [row], story=True)


def search_stories(corpus: PublishedCorpus, args: Search) -> list[Record]:
    rows = latest_versions(corpus.filter(args))
    return [_story(row) for row in _search(rows, args.query)[:8]]


def get_story(corpus: PublishedCorpus, args: Story) -> list[Record]:
    rows = [
        row
        for row in corpus.filter(args)
        if row["story_id"] == args.story_id and (not args.run_id or row["run_id"] == args.run_id)
    ]
    return [_story(row, detail=True) for row in latest_versions(rows)[:4]]


def period_report(corpus: PublishedCorpus, args: Period) -> list[Record]:
    rows = corpus.filter(args)
    if not rows:
        return []
    scopes = sorted({row["domain_id"] for row in rows})
    weeks = sorted({row["week"] for row in rows})
    lines, stories = report_facts(
        rows,
        corpus.config,
        scopes,
        weeks if args.week or args.end_week else [],
    )
    counts = [
        Record(line, [row for row in stories if row["domain_id"] == pack.domain_id])
        for pack, line in zip(scoped_packs(corpus.config, scopes), lines, strict=True)
    ]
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
    return [*counts, *signals, *market, *(_story(row) for row in stories)]


def verify_claim(corpus: PublishedCorpus, args: Search) -> list[Record]:
    rows = [
        row
        for row in latest_versions(corpus.filter(args))
        if row.get("claims") or row.get("contradictions")
    ]
    result: list[Record] = []
    for row in _search(
        rows,
        args.query,
        lambda item: f"{story_text(item)} {item.get('claims')} {item.get('contradictions')}",
    )[:5]:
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


def lookup_facts(corpus: PublishedCorpus, args: Lookup) -> list[Record]:
    rows = corpus.filter(args)
    versions = {story_version(row): row for row in rows}
    facts = _facts(rows, corpus, args.kind)
    if args.entity:
        facts = _facts_for_entity(facts, args.entity, corpus, allow_partial=True)
    return [
        _fact(fact, versions) for fact in facts[: corpus.config.pipeline.chatbot.max_fact_items]
    ]


def fact_changes(corpus: PublishedCorpus, args: Lookup) -> list[Record]:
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
    return result[:12]


def compare_entities(corpus: PublishedCorpus, args: Compare) -> list[Record]:
    rows = corpus.filter(args)
    facts = _facts(rows, corpus, args.kind)
    versions = {story_version(row): row for row in rows}
    countries = list(dict.fromkeys(args.countries or sorted({fact["country"] for fact in facts})))
    if args.country:
        countries = [country for country in countries if plain(country) == plain(args.country)]
    result: list[Record] = []
    for entity in dict.fromkeys(args.entities):
        matches = _facts_for_entity(facts, entity, corpus)
        for country in countries:
            found = [fact for fact in matches if plain(fact["country"]) == plain(country)]
            if found:
                result.extend(_fact(fact, versions) for fact in found[:3])
            else:
                result.append(Record({"entity": entity, "country": country, "value": MISSING_CELL}))
    return result


def topic_timeline(corpus: PublishedCorpus, args: TopicTimeline) -> list[Record]:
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
    return result[:8]


def information_flow(corpus: PublishedCorpus, args: Period) -> list[Record]:
    from bc02.pipeline.discourse import load_codebook

    rows = latest_versions(corpus.filter(args))
    roles = load_codebook().source_roles
    return (
        [
            Record(
                {
                    "first_sources": first_sources(rows, roles),
                    "pathways": pathways(rows, roles),
                    "note": "Thứ tự quan sát theo ngày đăng của nguồn.",
                }
            ),
            *(_story(row, detail=True) for row in rows[:5]),
        ]
        if rows
        else []
    )


def trend_counts(corpus: PublishedCorpus, args: Period) -> list[Record]:
    rows = unique_rows(corpus.filter(args))
    result = []
    for pack in corpus.config.domains:
        scoped = [row for row in rows if row["domain_id"] == pack.domain_id]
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


def _named_matches(rows: Rows, query: str, excluded: set[str]) -> Rows:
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
        return rows
    matches = []
    for row in rows:
        label = plain(" ".join([row["title"], *(fact["entity"] for fact in row["facts"])]))
        if any(re.search(rf"(?<!\w){re.escape(name)}(?!\w)", label) for name in names):
            matches.append(row)
    return matches or rows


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
    if re.search(r"\b(?:dem|tong|bao nhieu|so luong|so) (?:so )?(?:tin|bai)\b", query):
        period = Period(
            scope=scope,
            week=min(weeks) if weeks else None,
            end_week=max(weeks) if len(weeks) > 1 else None,
        )
        if topic := catalogue(corpus.config).get(context.topic_id):
            return [
                record
                for record in trend_counts(corpus, period)
                if record.data["topic"] == topic.name and record.data["scope"] == topic.scope
            ]
        if scope:
            return period_report(corpus, period)
    if query.startswith(("con ", "the con ", "vay con ")):
        previous = next(
            (line[6:] for line in reversed(history.splitlines()) if line.startswith("user: ")), ""
        )
        query = f"{query} {plain(previous)}"
    pool = corpus.rows if len(weeks) > 1 else latest_versions(corpus.rows)
    excluded = {
        plain(value) for value in [*corpus.names.values(), *(row["country"] for row in pool)]
    }
    candidates_pool = _named_matches(pool, question, excluded)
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
    if len(weeks) == 2 and re.search(r"\b(?:chenh lech|thay doi|tang|giam)\b", query):
        versions = {story_version(row) for row in candidates}
        computed = [
            record
            for record in fact_changes(corpus, Lookup(scope=scope, week=max(weeks)))
            if record.data["before_week"] == min(weeks)
            and all(story_version(row) in versions for row in record.sources)
        ]
        return [*computed, *records]
    return records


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
DESCRIPTIONS = {
    "search_stories": "Find story IDs from short keywords in published titles and summaries.",
    "get_story": "Read a story by the returned story ID, including sources and evidence level.",
    "period_report": "Read the total published story count for a scope and week, including the "
    "breakdown by country, notable items and any available market summary.",
    "verify_claim": "Check a specific statement or conflicting figures in published claims.",
    "summarize_stories": "Read existing published summaries for multiple story_ids.",
    "lookup_facts": "Look up verified facts by kind, entity, country or scope. For source details "
    "or service conditions, use get_story.",
    "fact_changes": "Read before and after values and any computable difference for the same "
    "fact across published periods. Use the later Monday as week.",
    "compare_entities": "Compare verified values for multiple entities or countries. Supply an "
    "entities array containing the names.",
    "topic_timeline": "Read published milestones for a scope/topic ID across periods.",
    "information_flow": "Read dates and the order of source groups that carried published stories.",
    "trend_counts": "Read story counts by topic and week. Use period_report for scope totals.",
    "open_questions": "Read follow-up questions about missing figures and conflicting evidence.",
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


def execute(corpus: PublishedCorpus, name: str, arguments: str) -> list[Record]:
    if name not in TOOLS or len(arguments) > 4000:
        raise ValueError("Unknown tool or oversized arguments.")
    schema, tool = TOOLS[name]
    return tool(corpus, schema.model_validate_json(arguments))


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
