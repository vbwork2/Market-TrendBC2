"""Pairwise ranking survey: balanced design and recovery of known trade-offs."""

import csv
import math
import random

import pytest

from bc02.config import load_config
from bc02.pipeline.preference_survey import (
    design,
    dominates,
    features,
    fit,
    read_responses,
    read_tasks,
    write_design,
)


def test_design_has_only_trade_off_pairs_and_swapped_repeats() -> None:
    settings = load_config().pipeline.ranking_survey
    tasks = design(settings)
    assert tasks == design(settings), "same seed, same survey"
    per_version = settings.tasks_per_version + settings.repeated_tasks
    assert len(tasks) == settings.versions * per_version
    for task in tasks:
        assert not dominates(task["A"], task["B"]) and not dominates(task["B"], task["A"])
    first = [task for task in tasks if task["version"] == 1]
    for repeat in (task for task in first if task["repeat_of"]):
        original = first[repeat["repeat_of"] - 1]
        assert (repeat["A"], repeat["B"]) == (original["B"], original["A"])
    shown = {(index, task[side][index]) for task in first for side in "AB" for index in range(4)}
    levels = settings.levels
    expected = len(levels.relevance) + len(levels.age_days) + len(levels.independent_sources) + 2
    assert len(shown) == expected, "every level appears in each version"


def simulate(tmp_path, respondents: int, seed: int = 7):
    """Answers from a known utility: weights 0.5/0.3/0.2, penalty 0.25, h=7, c=3."""
    config = load_config()
    settings = config.pipeline.ranking_survey
    directory = write_design(design(settings), tmp_path)
    tasks = read_tasks(directory / "tasks.csv")
    rng = random.Random(seed)
    true = [0.5, 0.3, 0.2, -0.25]
    scale = 8.0
    path = tmp_path / "responses.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["respondent", "version", "task_id", "choice"])
        for person in range(respondents):
            version = person % settings.versions + 1
            for (task_version, task_id), task in tasks.items():
                if task_version != version:
                    continue
                diff = sum(
                    w * (a - b)
                    for w, a, b in zip(
                        true, features(task["A"], 7, 3), features(task["B"], 7, 3), strict=True
                    )
                )
                choice = "A" if rng.random() < 1 / (1 + math.exp(-scale * diff)) else "B"
                writer.writerow([f"R{person:03d}", version, task_id, choice])
    return config, tasks, read_responses(path, tasks)


def test_fit_recovers_known_weights_and_reports_uncertainty(tmp_path) -> None:
    config, tasks, responses = simulate(tmp_path, respondents=400)
    config.pipeline.ranking_survey.bootstrap_samples = 50
    report = fit(tasks, responses, config)
    model = report["linear_model"]
    weights = model["normalized_weights"]
    assert weights is not None and report["sufficient_data"]
    assert weights["relevance"] == pytest.approx(0.5, abs=0.1)
    assert weights["freshness"] == pytest.approx(0.3, abs=0.1)
    assert weights["sources"] == pytest.approx(0.2, abs=0.1)
    assert weights["unreliable_penalty"] == pytest.approx(0.25, abs=0.1)
    assert model["half_life_days"] in {3, 7, 10, 14}
    low, high = model["bootstrap_95ci"]["relevance"]
    assert low < weights["relevance"] < high
    assert 0.5 < model["leave_one_respondent_out_hit_rate"] <= 1
    assert 0 <= report["current_config_hit_rate"] <= 1
    assert report["part_worths"]["unreliable"]["True"] < 0
    assert sum(report["swing_importance"].values()) == pytest.approx(1)


def test_small_surveys_are_marked_insufficient(tmp_path) -> None:
    config, tasks, responses = simulate(tmp_path, respondents=2)
    config.pipeline.ranking_survey.bootstrap_samples = 5
    assert not fit(tasks, responses, config)["sufficient_data"]


def test_consistency_counts_the_same_story_across_swapped_sides(tmp_path) -> None:
    config = load_config()
    directory = write_design(design(config.pipeline.ranking_survey), tmp_path)
    tasks = read_tasks(directory / "tasks.csv")
    repeat = next(key for key, task in tasks.items() if task["repeat_of"] and key[0] == 1)
    original = (1, tasks[repeat]["repeat_of"])
    others = [key for key, task in tasks.items() if key[0] == 1 and not task["repeat_of"]]
    rows = [{"respondent": "R01", "key": key, "choice": "A"} for key in others]
    consistent = [*rows, {"respondent": "R01", "key": repeat, "choice": "B"}]
    config.pipeline.ranking_survey.bootstrap_samples = 0
    assert original in others
    assert fit(tasks, consistent, config)["repeat_consistency"] == 1.0
    flipped = [*rows, {"respondent": "R01", "key": repeat, "choice": "A"}]
    assert fit(tasks, flipped, config)["repeat_consistency"] == 0.0


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ("ban@example.com,1,1,A", "respondent code"),
        ("R01,1,1,C", "choice must be A or B"),
        ("R01,1,999,A", "known task"),
    ],
)
def test_responses_reject_personal_data_and_unknown_answers(tmp_path, row, message) -> None:
    config = load_config()
    directory = write_design(design(config.pipeline.ranking_survey), tmp_path)
    tasks = read_tasks(directory / "tasks.csv")
    path = tmp_path / "bad.csv"
    path.write_text("respondent,version,task_id,choice\n" + row + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        read_responses(path, tasks)
