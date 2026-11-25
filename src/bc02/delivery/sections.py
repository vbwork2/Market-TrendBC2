"""Assemble optional report sections from the same published snapshots."""

from dataclasses import dataclass, field

from sqlalchemy import Engine

from bc02.assistant.market_summary import market_for_rows, market_lines, open_questions
from bc02.assistant.summaries import cited_topic_lines
from bc02.config import Configuration
from bc02.pipeline.insights import latest_new
from bc02.pipeline.topic_profiles import Row, catalogue
from bc02.pipeline.trends import week_range


@dataclass
class ReportSections:
    market: list[tuple[str, list[Row]]] = field(default_factory=list)
    topics: list[tuple[str, list[Row]]] = field(default_factory=list)
    questions: list[Row] = field(default_factory=list)


def report_sections(
    engine: Engine,
    included: list[Row],
    history: list[Row],
    config: Configuration,
    signals: list[Row],
) -> ReportSections:
    if not config.pipeline.delivery.extra_sections:
        return ReportSections()
    from bc02.assistant.prep import verified_summaries

    market = market_for_rows(engine, included, config)
    sections = ReportSections(
        market=market_lines(market, history), questions=open_questions(history, config, signals)
    )
    if config.pipeline.assistant.summary.enabled:
        keys = {
            (row["run_id"], f"{row['domain_id']}/{code}")
            for row in latest_new(history)
            for code in row["topics"]
        }
        topics = catalogue(config)
        for summary in verified_summaries(engine):
            topic = topics.get(summary.topic_id)
            if topic is None or (summary.run_id, summary.topic_id) not in keys:
                continue
            lines = cited_topic_lines(summary, included)
            if lines:
                heading = f"{topic.scope_name} · {topic.name} · tuần {week_range(summary.week)}"
                sections.topics.append((heading, lines))
    return sections
