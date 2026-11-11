"""Fixed-candidate E5 benchmark: scoring, regret and the minimax recommendation."""

from datetime import date

from bc02.pipeline.ranking_benchmark import CANDIDATES, benchmark, choice_score
from bc02.pipeline.ranking_evaluation import RankingItem


def item(index: int, relevance: float, freshness: float, grade: int) -> RankingItem:
    return RankingItem(
        week=date(2026, 11, 2),
        scope="o_cu",
        event_id=f"e{index}",
        relevance=relevance,
        freshness=freshness,
        sources=0.39,
        penalty=0.0,
        grade=grade,
        label_origin="llm_proxy",
    )


def test_choice_score_counts_a_tie_as_half() -> None:
    same = [1.0, 0.5, 0.39, 0.0]
    better = [1.0, 0.9, 0.39, 0.0]
    choices = [(same, same, True), (better, same, True), (same, better, True)]
    assert choice_score(choices, CANDIDATES["baseline_40_30_30"]) == (0.5 + 1 + 0) / 3


def test_benchmark_recommends_relevance_when_grades_follow_relevance() -> None:
    # Fresh items are the irrelevant ones, so freshness-heavy weights rank them first.
    graded = [item(i, 1.0, 0.0, 3) for i in range(6)] + [
        item(i, 1 / 3, 1.0, 0) for i in range(6, 14)
    ]
    relevant, fresh = [1.0, 0.0, 0.39, 0.0], [1 / 3, 1.0, 0.39, 0.0]
    survey = {f"R{i:02d}": [(relevant, fresh, True), (fresh, relevant, False)] for i in range(4)}
    result = benchmark({"lists": {("2026-11-02", "o_cu"): graded}}, {"survey": survey}, samples=50)
    assert result["recommended"] not in {"brd_v1_no_relevance", "equal_weights"}
    assert CANDIDATES[result["recommended"]][0] >= 0.5
    worst = result["worst_regret"]
    assert worst["brd_v1_no_relevance"] == max(worst.values()) > worst[result["recommended"]]
    lists = result["sources"]["lists"]
    assert lists["scores"]["relevance_only"] == 1.0
    assert lists["delta_vs_baseline"]["baseline_40_30_30"]["delta"] == 0
    assert result["sources"]["survey"]["scores"]["brd_v1_no_relevance"] == 0.0


def test_benchmark_keeps_baseline_when_no_candidate_is_better() -> None:
    same_grade = [item(i, 1.0 if i % 2 else 1 / 3, i / 10, 2) for i in range(10)]
    result = benchmark({"lists": {("2026-11-02", "o_cu"): same_grade}}, {}, samples=20)
    assert result["recommended"] == "baseline_40_30_30"
