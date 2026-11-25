"""Story assignment joins the most similar recent story, not the first one above threshold."""

import math

from sqlalchemy.orm import Session

from bc02.config import load_config
from bc02.db.models import Article, CrawlRun, RawDocument, SourceRow, Story
from bc02.pipeline.processing import canonicalize
from bc02.pipeline.runner import assign_story


def unit(angle: float) -> list[float]:
    """A 1024-dim unit vector at `angle` radians from the first axis."""
    return [math.cos(angle), math.sin(angle)] + [0.0] * 1022


def add_raw(session: Session, raw_id: str) -> None:
    session.add(
        RawDocument(
            id=raw_id,
            source_id="s",
            run_id="run",
            canonical_url=f"https://p.example.invalid/{raw_id}",
            content_hash=raw_id,
            text="text",
            details={},
        )
    )
    session.flush()


def add_article(session: Session, raw_id: str, vector: list[float]) -> None:
    add_raw(session, raw_id)
    session.add(Story(id=raw_id))
    session.flush()
    session.add(Article(id=raw_id, story_id=raw_id, title=raw_id, language="ko", embedding=vector))
    session.flush()


def test_article_joins_the_most_similar_story(engine):
    # Reproduces the 10/11/2026 split: a near-verbatim syndicated copy (cosine 0.98) joined an
    # older same-topic story (cosine 0.89) because that story was checked first.
    config = load_config()
    threshold = config.pipeline.story_merge["cosine_threshold"]
    with Session(engine) as session:
        session.add(CrawlRun(id="run", fixture=False, status="collected"))
        session.add(
            SourceRow(
                id="s",
                name="s",
                connector="rss",
                publisher="p.example.invalid",
                stream="rss",
                tier="B",
                enabled=True,
            )
        )
        session.flush()
        add_article(session, "topic", unit(math.acos(threshold + 0.01)))
        add_article(session, "original", unit(0.0))
        add_raw(session, "copy")
        vector = unit(0.05)
        story_id = assign_story(session, "copy", vector, config)
    assert story_id == "original"


def test_canonical_url_moves_query_appended_to_the_path():
    # An RSS link appended "&ref=rss" without "?", so one article was stored twice.
    assert canonicalize(
        "https://www.pressian.com/pages/articles/2026111017242145406&ref=rss"
    ) == canonicalize("https://www.pressian.com/pages/articles/2026111017242145406")
    assert canonicalize("https://p.example.invalid/a&b") == "https://p.example.invalid/a&b"
    assert canonicalize("https://p.example.invalid/a&id=5") == "https://p.example.invalid/a&id=5"
