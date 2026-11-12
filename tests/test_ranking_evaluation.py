import math
from datetime import date, timedelta
from functools import partial
from itertools import permutations, product

import pytest
from pydantic import ValidationError

from bc02.pipeline.ranking_evaluation import (
    RankingItem,
    measure,
    measure_rrf,
    metrics,
    one_standard_error,
    parse_candidates,
)
from bc02.pipeline.ranking_evaluation import (
    evaluate as full_evaluate,
)

BASELINE = (0.4, 0.3, 0.3)
FIRST_WEEK = date(2026, 10, 5)
TEST_START = FIRST_WEEK + timedelta(weeks=1)
SCOPES = {"o_cu", "cham_soc_sau_sinh"}
# Few bootstrap replicates keep unit tests fast; the stability test sets its own count.
evaluate = partial(full_evaluate, bootstrap_samples=5)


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


def plain_err(grades: list[int]) -> float:
    """ERR@10 of one fixed order, written directly from Chapelle et al. (CIKM 2009)."""
    total, reach = 0.0, 1.0
    for rank, grade in enumerate(grades[:10], start=1):
        stop = (2**grade - 1) / 2**3
        total += reach * stop / rank
        reach *= 1 - stop
    return total


def graded(grades: list[int]) -> list[RankingItem]:
    rows = sample(2)[: len(grades)]
    return [row.model_copy(update={"grade": g}) for row, g in zip(rows, grades, strict=True)]


def test_err_matches_hand_values_for_strict_orders():
    items = graded([3, 0])
    assert metrics(items, [2, 1]).err_at_10 == pytest.approx(7 / 8)
    assert metrics(items, [1, 2]).err_at_10 == pytest.approx(7 / 16)
    assert metrics(graded([0, 0]), [2, 1]).err_at_10 == 0


def test_err_is_the_exact_mean_over_every_order_of_tied_scores():
    # Blocks of 4, 5 and 3 tied items; the middle block straddles the cutoff at rank 10.
    grades = [3, 1, 0, 1, 2, 3, 0, 2, 1, 3, 2, 0]
    scores = [3.0] * 4 + [2.0] * 5 + [1.0] * 3
    blocks = [grades[:4], grades[4:9], grades[9:]]
    orders = [
        [grade for block in choice for grade in block]
        for choice in product(*(permutations(block) for block in blocks))
    ]
    expected = sum(plain_err(order) for order in orders) / len(orders)
    assert metrics(graded(grades), scores).err_at_10 == pytest.approx(expected, abs=1e-12)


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


def test_llm_proxy_grades_are_descriptive_only_and_never_mixed_with_human():
    proxy = [row.model_copy(update={"label_origin": "llm_proxy"}) for row in sample(7)]
    result = evaluate(proxy, BASELINE, SCOPES, TEST_START)
    human = evaluate(sample(7), BASELINE, SCOPES, TEST_START)
    assert result["label_origin"] == "llm_proxy"
    assert result["holdout_comparison"] == human["holdout_comparison"]
    assert human["eligible_for_review"] is True
    assert result["eligible_for_review"] is False
    with pytest.raises(ValueError, match="one label origin"):
        evaluate([*proxy[:20], *sample(7)[20:]], BASELINE, SCOPES, TEST_START)


def test_rrf_fuses_signal_ranks_and_penalty_as_its_own_list():
    base = sample(1)[0]
    items = [
        base.model_copy(
            update={
                "event_id": "a",
                "relevance": 1,
                "freshness": 0,
                "sources": 0,
                "penalty": 0.3,
                "grade": 0,
            }
        ),
        base.model_copy(
            update={
                "event_id": "b",
                "relevance": 0.5,
                "freshness": 0.5,
                "sources": 0.5,
                "penalty": 0,
                "grade": 3,
            }
        ),
    ]
    # b leads three of four lists, so it ranks first although a has the top relevance.
    assert measure_rrf(items, 60).ndcg_at_10 == 1
    assert measure(items, (1, 0, 0)).ndcg_at_10 < 1


def test_registered_candidates_and_rrf_are_reported_on_dev_and_holdout():
    result = evaluate(
        sample(3), BASELINE, SCOPES, TEST_START, candidates={"survey": (0.6, 0.2, 0.2)}
    )
    assert result["dev_diagnostics"]["survey"]["weights"] == (0.6, 0.2, 0.2)
    assert result["dev_diagnostics"]["rrf"]["rrf_k"] == 60
    assert {"survey", "rrf", "baseline", "dev_winner"} <= set(result["holdout_descriptive"])
    assert parse_candidates(["v=0.5,0.25,0.25"]) == {"v": (0.5, 0.25, 0.25)}
    with pytest.raises(ValueError, match="NAME=R,F,S"):
        parse_candidates(["v=0.5,0.5"])


def test_tied_scores_use_the_expected_metric_not_the_event_id_order():
    base = sample(1)[0]
    useful = base.model_copy(update={"event_id": "z", "grade": 3})
    useless = base.model_copy(update={"event_id": "a", "grade": 0})
    # Equal features, so both orders are equally likely: (1 + 1 / log2(3)) / 2.
    expected = (1 + 1 / math.log2(3)) / 2
    for pair in ([useful, useless], [useless, useful]):
        result = measure(pair, BASELINE)
        assert result.ndcg_at_10 == pytest.approx(expected)
        assert (result.precision_at_5, result.zero_grade_at_5) == (0.2, 1)
    renamed = [
        useful.model_copy(update={"event_id": "a"}),
        useless.model_copy(update={"event_id": "z"}),
    ]
    assert measure(renamed, BASELINE) == measure([useful, useless], BASELINE)


def test_one_standard_error_rule_keeps_the_baseline_inside_the_noise_band():
    scores = {BASELINE: 0.78, (0.5, 0.25, 0.25): 0.80, (0.95, 0.05, 0.0): 0.82}
    band, chosen = one_standard_error(scores, BASELINE, 0.05)
    assert chosen == BASELINE and len(band) == 3
    band, chosen = one_standard_error(scores, BASELINE, 0.03)
    assert chosen == (0.5, 0.25, 0.25) and BASELINE not in band
    assert one_standard_error(scores, BASELINE, 0)[1] == (0.95, 0.05, 0.0)


def test_report_lists_dev_best_selection_band_stability_and_swing():
    result = full_evaluate(sample(3), BASELINE, SCOPES, TEST_START, bootstrap_samples=20)
    assert result["dev_best"] in result["dev_tied_weights"]
    band = result["dev_selection_set"]
    assert band["count"] >= len(result["dev_tied_weights"])
    assert band["relevance"][0] <= result["dev_winner"][0] <= band["relevance"][1]
    stability = result["dev_stability"]
    assert stability["bootstrap_samples"] == 20
    assert sum(count for _, count in stability["top_picks"]) <= 20
    ranges = result["signal_ranges"]["dev"]
    assert ranges["relevance"] == 1 and ranges["penalty"] == 0
    swing = result["dev_diagnostics"]["baseline"]["swing"]
    assert swing == {"relevance": 0.4, "freshness": 0.3, "sources": 0.3, "penalty": 0}
