"""Dashboard feedback becomes E5 items: grade mapping, unrated stories and fixture guard."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from bc02.config import load_config
from bc02.dashboard.repository import published_rows, save_feedback
from bc02.db.models import StoryDomain
from bc02.pipeline.ranking_benchmark import benchmark
from bc02.pipeline.ranking_feedback import feedback_items
from bc02.pipeline.runner import run_fixture


def test_feedback_maps_to_grades_and_skips_unrated_and_fixture(engine) -> None:
    config = load_config()
    run_fixture(engine, config)
    rows = published_rows(engine, demo=True)
    first, second, third = rows[0], rows[1], rows[2]
    save_feedback(engine, first, "selected", "a")
    save_feedback(engine, first, "useful", "b")
    save_feedback(engine, second, "not_useful", "a")
    save_feedback(engine, third, "useful", "a")

    # Fixture periods never leak into the live dataset.
    items, summary = feedback_items(engine, config)
    assert items == [] and summary["feedback"]["skipped_fixture"] == 3

    items, summary = feedback_items(engine, config, include_fixture=True)
    grades = {(item.event_id, item.scope): item.grade for item in items}
    # Median of 3 and 2 rounded down is 2; the unrated fourth story is left out.
    assert grades[first["story_id"], first["domain_id"]] == 2
    assert grades[second["story_id"], second["domain_id"]] == 0
    assert len(items) == 3 and all(item.label_origin == "feedback" for item in items)
    with Session(engine) as session:
        stored = session.get(StoryDomain, (first["story_id"], first["domain_id"], first["run_id"]))
        assert stored is not None
        item = next(
            i for i in items if i.event_id == first["story_id"] and i.scope == first["domain_id"]
        )
        assert item.relevance == stored.relevance / 3
    # Reviewer names never reach the exported items or the summary.
    assert "sender" not in str(summary)
    assert all("sender" not in item.model_dump() for item in items)


def test_feedback_items_run_through_the_benchmark(engine) -> None:
    config = load_config()
    run_fixture(engine, config)
    for row in published_rows(engine, demo=True):
        save_feedback(engine, row, "useful", "a")
    items, _ = feedback_items(engine, config, include_fixture=True)
    lists: dict = {}
    for item in items:
        lists.setdefault((item.week.isoformat(), item.scope), []).append(item)
    result = benchmark({"feedback": lists}, {}, samples=10)
    assert result["recommended"] == "baseline_40_30_30"
    with Session(engine) as session:
        assert session.scalars(select(StoryDomain)).first() is not None
