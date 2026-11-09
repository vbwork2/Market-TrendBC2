from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from bc02.pipeline.ranking_evaluation import RankingItem, evaluate, measure

BASELINE = (0.4, 0.3, 0.3)
FIRST_WEEK = date(2026, 10, 5)
TEST_START = FIRST_WEEK + timedelta(weeks=1)
SCOPES = {"o_cu", "cham_soc_sau_sinh"}


def sample(weeks: int, reverse_holdout: bool = False) -> list[RankingItem]:
    return [
        RankingItem(
            week=FIRST_WEEK + timedelta(weeks=week),
            scope=scope,
            event_id=f"{week}-{i}",
            relevance=float(i < 5),
            freshness=float(i >= 5),
            sources=float(i >= 5),
            penalty=0,
            grade=3 if (i < 5) != (reverse_holdout and week > 0) else 0,
            label_origin="human",
        )
        for week in range(weeks)
        for scope in sorted(SCOPES)
        for i in range(10)
    ]


def test_metrics_distinguish_high_grades_and_zero_gain():
    group = sample(1)[:10]
    baseline = measure(group, BASELINE)
    assert 0 < baseline.ndcg_at_10 < 1
    assert (baseline.precision_at_5, baseline.zero_grade_at_5) == (0, 5)
    good = measure(group, (1, 0, 0))
    assert (good.ndcg_at_10, good.precision_at_5, good.zero_grade_at_5) == (1, 1, 0)
    assert (
        measure([row.model_copy(update={"grade": 0}) for row in group], BASELINE).ndcg_at_10 is None
    )


def test_weight_selection_uses_dev_and_reports_paired_holdout():
    agreeing = evaluate(sample(7), BASELINE, SCOPES, TEST_START)
    reversed_test = evaluate(sample(7, reverse_holdout=True), BASELINE, SCOPES, TEST_START)
    assert agreeing["dev_winner"] == reversed_test["dev_winner"]
    assert agreeing["dev_tied_weights"] == reversed_test["dev_tied_weights"]
    assert agreeing["dev_tied_weights"][0] == agreeing["dev_winner"]
    assert (1, 0, 0) in agreeing["dev_tied_weights"]
    assert BASELINE not in agreeing["dev_tied_weights"]
    assert agreeing["holdout_comparison"]["p"] == 2 / 64
    assert agreeing["eligible_for_review"] is True
    assert reversed_test["holdout_comparison"]["delta"] < 0
    assert reversed_test["eligible_for_review"] is False


def test_fine_simplex_grid_finds_an_improvement_between_coarse_points():
    # The useful event leads only when the relevance weight is near 0.42.
    features = [
        (0.4, 0.4, 3),
        (0, 0.68, 0),
        (0.94, 0, 0),
        *[(0, 0, 0)] * 7,
    ]
    items = [
        row.model_copy(
            update={"relevance": relevance, "freshness": other, "sources": other, "grade": grade}
        )
        for row, (relevance, other, grade) in zip(sample(2), features * 4, strict=True)
    ]
    fine = evaluate(items, BASELINE, SCOPES, TEST_START)
    coarse = evaluate(items, BASELINE, SCOPES, TEST_START, grid_step=0.1)
    assert (fine["grid_step"], fine["grid_points"]) == (0.01, 5151)
    assert (coarse["grid_step"], coarse["grid_points"]) == (0.1, 66)
    assert fine["dev_winner"] == (0.42, 0.29, 0.29)
    assert coarse["dev_winner"] == BASELINE
    assert fine["dev_winner_ndcg_at_10"] == 1 > coarse["dev_winner_ndcg_at_10"]


def test_holdout_reports_scope_week_delta_as_missing_when_no_positive_grade():
    items = [
        row.model_copy(update={"grade": 0})
        if row.week == TEST_START and row.scope == "o_cu"
        else row
        for row in sample(2)
    ]
    result = evaluate(items, BASELINE, SCOPES, TEST_START)
    by_scope = result["holdout_by_scope"]
    assert by_scope["o_cu"]["weekly_deltas"] == {TEST_START.isoformat(): None}
    assert by_scope["cham_soc_sau_sinh"]["weekly_deltas"][TEST_START.isoformat()] > 0


def test_dev_diagnostics_keep_other_weights_and_do_not_read_holdout_grades():
    diagnostics = evaluate(sample(2), BASELINE, SCOPES, TEST_START)["dev_diagnostics"]
    assert (
        diagnostics
        == evaluate(sample(2, reverse_holdout=True), BASELINE, SCOPES, TEST_START)[
            "dev_diagnostics"
        ]
    )
    assert diagnostics["without_relevance"]["weights"] == (0, 0.3, 0.3)
    assert diagnostics["without_freshness"]["weights"] == (0.4, 0, 0.3)
    assert diagnostics["without_sources"]["weights"] == (0.4, 0.3, 0)
    assert diagnostics["relevance_only"]["ndcg_at_10"] == 1
    assert diagnostics["without_relevance"]["precision_at_5"] == 0


def test_short_holdout_is_descriptive_and_repeated_events_are_rejected():
    items = sample(3)
    result = evaluate(items, BASELINE, SCOPES, TEST_START)
    assert result["holdout_comparison"]["weeks"] == 2
    assert result["holdout_comparison"]["ci95"] is None
    assert result["eligible_for_review"] is False
    items[20] = items[20].model_copy(update={"event_id": items[0].event_id})
    with pytest.raises(ValueError, match="multiple weeks"):
        evaluate(items, BASELINE, SCOPES, TEST_START)


def test_e5_rejects_incomplete_groups_and_ai_labels():
    with pytest.raises(ValueError, match="10 judged events"):
        evaluate(sample(2)[:-1], BASELINE, SCOPES, TEST_START)
    fields = sample(1)[0].model_dump()
    with pytest.raises(ValidationError, match="human"):
        RankingItem.model_validate({**fields, "label_origin": "ai"})
