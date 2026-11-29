"""Fixed-candidate E5 benchmark: scoring, regret and the minimax recommendation."""

import csv
from datetime import date

from bc02.config import load_config
from bc02.pipeline.preference_survey import design, read_tasks, write_design
from bc02.pipeline.ranking_benchmark import (
    CANDIDATES,
    LABEL_UNRELIABLE_PENALTY,
    benchmark,
    choice_score,
    read_lists,
    read_survey,
)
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
    # Relevance first fills the top 5 with grade 3; freshness first puts irrelevant items there.
    assert lists["precision_at_5"]["relevance_only"] == 1.0
    assert lists["zero_grade_at_5"]["relevance_only"] == 0.0
    assert lists["zero_grade_at_5"]["brd_v1_no_relevance"] == 5.0
    # Grade 3 first: the reader stops at rank 1 with probability 7/8, so ERR is close to it.
    assert lists["err_at_10"]["relevance_only"] > 7 / 8
    assert lists["err_at_10"]["brd_v1_no_relevance"] < lists["err_at_10"]["relevance_only"]
    assert lists["delta_vs_baseline"]["baseline_40_30_30"]["delta"] == 0
    assert result["sources"]["survey"]["scores"]["brd_v1_no_relevance"] == 0.0


def test_survey_penalty_matches_the_label_base_not_the_runtime_config(tmp_path) -> None:
    # Runtime unreliable_source is 0.21 since 10/11/2026; labels froze P with 0.3.
    assert load_config().pipeline.ranking["penalties"]["unreliable_source"] != 0.3
    directory = write_design(design(load_config().pipeline.ranking_survey), tmp_path)
    tasks = read_tasks(directory / "tasks.csv")
    responses = tmp_path / "responses.csv"
    with responses.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["respondent", "version", "task_id", "choice"])
        writer.writerows(["R000", version, task_id, "A"] for version, task_id in tasks)
    choices = read_survey(directory / "tasks.csv", responses)["R000"]
    penalties = {side[3] for left, right, _ in choices for side in (left, right)}
    assert penalties == {0.0, LABEL_UNRELIABLE_PENALTY} and LABEL_UNRELIABLE_PENALTY == 0.3
    halved = read_survey(directory / "tasks.csv", responses, unreliable_penalty=0.15)["R000"]
    assert {side[3] for left, right, _ in halved for side in (left, right)} == {0.0, 0.15}


def test_read_lists_rescales_penalties_frozen_on_the_runtime_base(tmp_path) -> None:
    path = tmp_path / "items.jsonl"
    flagged = item(0, 1.0, 0.5, 2).model_copy(update={"penalty": 0.21})
    path.write_text(flagged.model_dump_json() + "\n", encoding="utf-8")
    assert read_lists(path)["2026-11-02", "o_cu"][0].penalty == 0.21
    rescaled = read_lists(path, penalty_scale=1 / 0.7)["2026-11-02", "o_cu"][0]
    assert abs(rescaled.penalty - 0.3) < 1e-12


def test_benchmark_keeps_baseline_when_no_candidate_is_better() -> None:
    same_grade = [item(i, 1.0 if i % 2 else 1 / 3, i / 10, 2) for i in range(10)]
    result = benchmark({"lists": {("2026-11-02", "o_cu"): same_grade}}, {}, samples=20)
    assert result["recommended"] == "baseline_40_30_30"
