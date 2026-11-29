"""E5 pairwise preference survey: which of two stories should a business reader see first?

`design` writes paired story profiles (relevance, age, independent sources, unreliable flag)
for business users. `fit` estimates a Bradley-Terry / conditional logit model from their
choices: P(A first) = sigmoid(b0 + beta . (x_A - x_B)). Because every coefficient lives on one
utility scale, the ratios give the trade-offs that fixed weights such as 0.4/0.3/0.3 only
assume. Research output only: changing runtime weights still needs BO approval (D3).
"""

import argparse
import csv
import json
import math
import random
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, datetime
from itertools import combinations, product
from pathlib import Path
from typing import Any

import numpy as np

from bc02.config import Configuration, SurveySettings, load_config

Profile = tuple[int, int, int, bool]  # relevance, age_days, independent_sources, unreliable
ATTRIBUTES = ("relevance", "age_days", "independent_sources", "unreliable")
FEATURES = ("relevance", "freshness", "sources", "unreliable")


def dominates(a: Profile, b: Profile) -> bool:
    """a is at least as good on every attribute and differs: the pair carries no trade-off."""
    return a != b and a[0] >= b[0] and a[1] <= b[1] and a[2] >= b[2] and a[3] <= b[3]


def design(settings: SurveySettings) -> list[dict[str, Any]]:
    """Non-dominated pairs, greedily balanced so every level appears about equally often."""
    rng = random.Random(settings.random_seed)
    levels = settings.levels
    profiles: list[Profile] = list(
        product(levels.relevance, levels.age_days, levels.independent_sources, (False, True))
    )
    pairs = [
        (a, b) for a, b in combinations(profiles, 2) if not (dominates(a, b) or dominates(b, a))
    ]
    tasks: list[dict[str, Any]] = []
    for version in range(1, settings.versions + 1):
        pool = list(pairs)
        counts: Counter[tuple[int, Any]] = Counter()
        chosen: list[tuple[Profile, Profile]] = []
        for _ in range(settings.tasks_per_version):
            sample = rng.sample(pool, min(200, len(pool)))
            pair = min(
                sample, key=lambda p: sum(counts[(i, p[s][i])] for s in (0, 1) for i in range(4))
            )
            pool.remove(pair)
            counts.update((i, pair[s][i]) for s in (0, 1) for i in range(4))
            chosen.append(pair if rng.random() < 0.5 else (pair[1], pair[0]))
        # Repeats swap sides, so a consistent reader picks the other letter.
        repeats = [(b, a) for a, b in chosen[: settings.repeated_tasks]]
        for index, (a, b) in enumerate(chosen + repeats, start=1):
            repeat_of = index - len(chosen) if index > len(chosen) else None
            tasks.append(
                {"version": version, "task_id": index, "repeat_of": repeat_of, "A": a, "B": b}
            )
    return tasks


def label(profile: Profile) -> str:
    relevance, age, sources, unreliable = profile
    flag = "Có cờ nghi quảng cáo trá hình hoặc kiêng cữ dân gian" if unreliable else "Không có cờ"
    return f"Liên quan mức {relevance}/3 · đăng {age} ngày trước · {sources} nguồn độc lập · {flag}"


def write_design(tasks: list[dict[str, Any]], directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "tasks.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            ["version", "task_id", "repeat_of"]
            + [f"{side}_{name}" for side in "AB" for name in ATTRIBUTES]
        )
        for task in tasks:
            writer.writerow(
                [task["version"], task["task_id"], task["repeat_of"] or ""]
                + [int(value) for side in "AB" for value in task[side]]
            )
    with (directory / "responses_template.csv").open("w", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerow(["respondent", "version", "task_id", "choice"])
    for version in sorted({task["version"] for task in tasks}):
        lines = [
            f"# Khảo sát thứ tự đọc tin BC02 — bộ {version}",
            "",
            "Mỗi câu có hai tin cùng thuộc scope. Chọn tin anh/chị muốn đọc trước trong báo cáo "
            "tuần (A hoặc B). Không có đáp án đúng. Ghi mã người trả lời (ví dụ R01), không ghi "
            "tên hoặc email.",
            "",
            "Mức liên quan: 3 = thông tin mới và đáng đọc, 2 = có chi tiết hữu ích, "
            "1 = chỉ chạm chủ đề.",
            "",
        ]
        for task in (item for item in tasks if item["version"] == version):
            lines += [
                f"**Câu {task['task_id']}**",
                "",
                f"- A: {label(task['A'])}",
                f"- B: {label(task['B'])}",
                "- Chọn: ☐ A ☐ B",
                "",
            ]
        (directory / f"form_v{version}.md").write_text("\n".join(lines), encoding="utf-8")
    return directory


def read_tasks(path: Path) -> dict[tuple[int, int], dict[str, Any]]:
    tasks = {}
    with path.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            profiles = {
                side: (
                    int(row[f"{side}_relevance"]),
                    int(row[f"{side}_age_days"]),
                    int(row[f"{side}_independent_sources"]),
                    bool(int(row[f"{side}_unreliable"])),
                )
                for side in "AB"
            }
            key = (int(row["version"]), int(row["task_id"]))
            tasks[key] = {
                "repeat_of": int(row["repeat_of"]) if row["repeat_of"] else None,
                **profiles,
            }
    return tasks


def read_responses(
    path: Path, tasks: dict[tuple[int, int], dict[str, Any]]
) -> list[dict[str, Any]]:
    responses = []
    with path.open(encoding="utf-8") as handle:
        for number, row in enumerate(csv.DictReader(handle), start=2):
            respondent = row["respondent"].strip()
            choice = row["choice"].strip().upper()
            key = (int(row["version"]), int(row["task_id"]))
            if not respondent or "@" in respondent:
                raise ValueError(f"Line {number}: use a respondent code, not a name or email")
            if choice not in {"A", "B"} or key not in tasks:
                raise ValueError(f"Line {number}: choice must be A or B for a known task")
            responses.append({"respondent": respondent, "key": key, "choice": choice})
    if not responses:
        raise ValueError("No survey responses")
    return responses


def features(profile: Profile, half_life: float, saturation: int) -> list[float]:
    """The runtime ranking signals: R = level/3, F = 2^(-age/h), S = log-saturated, flag."""
    relevance, age, sources, unreliable = profile
    return [
        relevance / 3,
        0.5 ** (age / half_life),
        min(1.0, math.log1p(sources) / math.log1p(saturation)),
        float(unreliable),
    ]


def part_worth_columns(settings: SurveySettings) -> list[tuple[int, Any]]:
    """Dummy columns for every level except the least preferred one of each attribute."""
    levels = settings.levels
    return (
        [(0, level) for level in sorted(levels.relevance)[1:]]
        + [(1, level) for level in sorted(levels.age_days)[:-1]]
        + [(2, level) for level in sorted(levels.independent_sources)[1:]]
        + [(3, True)]
    )


def dummies(profile: Profile, columns: Sequence[tuple[int, Any]]) -> list[float]:
    return [float(profile[index] == level) for index, level in columns]


def fit_logit(x: np.ndarray, y: np.ndarray, ridge: float) -> tuple[np.ndarray, float]:
    """Newton-Raphson ridge logistic regression; column 0 is the A-position intercept.

    The intercept gets a tiny penalty so one-sided answers (all A) still have a finite fit.
    """
    design_matrix = np.column_stack([np.ones(len(x)), x])
    beta = np.zeros(design_matrix.shape[1])
    penalty = np.full(beta.shape, ridge)
    penalty[0] = 1e-4
    for _ in range(100):
        p = 1 / (1 + np.exp(-design_matrix @ beta))
        gradient = design_matrix.T @ (y - p) - penalty * beta
        hessian = design_matrix.T @ (design_matrix * (p * (1 - p))[:, None]) + np.diag(penalty)
        step = np.linalg.solve(hessian, gradient)
        beta += step
        if np.max(np.abs(step)) < 1e-9:
            break
    p = np.clip(1 / (1 + np.exp(-design_matrix @ beta)), 1e-12, 1 - 1e-12)
    loglik = float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))
    return beta, loglik


def normalized(beta: np.ndarray) -> dict[str, float] | None:
    """Rescale to the runtime form wR*R + wF*F + wS*S - P with wR + wF + wS = 1."""
    positive = beta[1:4]
    if np.any(positive <= 0):
        return None
    total = float(positive.sum())
    return {
        "relevance": float(positive[0] / total),
        "freshness": float(positive[1] / total),
        "sources": float(positive[2] / total),
        "unreliable_penalty": float(-beta[4] / total),
    }


def matrix(
    responses: list[dict[str, Any]],
    tasks: dict[tuple[int, int], dict[str, Any]],
    encode: Any,
) -> tuple[np.ndarray, np.ndarray]:
    rows = [
        np.array(encode(tasks[item["key"]]["A"])) - np.array(encode(tasks[item["key"]]["B"]))
        for item in responses
    ]
    return np.array(rows), np.array([float(item["choice"] == "A") for item in responses])


def consistency(
    responses: list[dict[str, Any]], tasks: dict[tuple[int, int], dict[str, Any]]
) -> float | None:
    choices = {(item["respondent"], item["key"]): item["choice"] for item in responses}
    pairs = [
        (choice, choices.get((respondent, (key[0], tasks[key]["repeat_of"]))))
        for (respondent, key), choice in choices.items()
        if tasks[key]["repeat_of"] is not None
    ]
    # Sides were swapped in the repeat, so the same story means the other letter.
    answered = [first != second for first, second in pairs if second is not None]
    return sum(answered) / len(answered) if answered else None


def fit(
    tasks: dict[tuple[int, int], dict[str, Any]],
    responses: list[dict[str, Any]],
    config: Configuration,
) -> dict[str, Any]:
    settings = config.pipeline.ranking_survey
    main = [item for item in responses if tasks[item["key"]]["repeat_of"] is None]
    if not main:
        raise ValueError("No responses to non-repeated tasks")
    grid: list[dict[str, Any]] = []
    for half_life, saturation in product(settings.half_life_grid, settings.saturation_grid):
        x, y = matrix(main, tasks, lambda p, h=half_life, c=saturation: features(p, h, c))
        beta, loglik = fit_logit(x, y, settings.ridge)
        grid.append(
            {
                "half_life_days": half_life,
                "source_saturation": saturation,
                "loglik": loglik,
                "beta": beta,
            }
        )
    best = max(grid, key=lambda item: item["loglik"])
    h, c = best["half_life_days"], best["source_saturation"]

    def encode(profile: Profile) -> list[float]:
        return features(profile, h, c)

    respondents = sorted({item["respondent"] for item in main})
    held_out = []
    for respondent in respondents:
        train = [item for item in main if item["respondent"] != respondent]
        test = [item for item in main if item["respondent"] == respondent]
        if not train:
            continue
        beta, _ = fit_logit(*matrix(train, tasks, encode), settings.ridge)
        x, y = matrix(test, tasks, encode)
        predicted = (beta[0] + x @ beta[1:]) > 0
        held_out.extend((predicted == (y == 1)).tolist())
    rng = np.random.default_rng(settings.random_seed)
    samples = []
    for _ in range(settings.bootstrap_samples if len(respondents) > 1 else 0):
        drawn = rng.choice(respondents, size=len(respondents), replace=True)
        resample = [item for name in drawn for item in main if item["respondent"] == name]
        weights = normalized(fit_logit(*matrix(resample, tasks, encode), settings.ridge)[0])
        if weights is not None:
            samples.append(weights)
    pack = config.domains[0]
    penalty = float(config.pipeline.ranking["penalties"]["unreliable_source"])

    def current(profile: Profile) -> float:
        r, f, s, flag = features(
            profile, pack.ranking.half_life_days, int(config.pipeline.ranking["source_saturation"])
        )
        weights = pack.ranking
        return weights.relevance * r + weights.freshness * f + weights.sources * s - penalty * flag

    agreement = [
        0.5
        if math.isclose(current(tasks[item["key"]]["A"]), current(tasks[item["key"]]["B"]))
        else float(
            (current(tasks[item["key"]]["A"]) > current(tasks[item["key"]]["B"]))
            == (item["choice"] == "A")
        )
        for item in main
    ]
    columns = part_worth_columns(settings)
    worth, _ = fit_logit(*matrix(main, tasks, lambda p: dummies(p, columns)), settings.ridge)
    part_worths: dict[str, dict[str, float]] = {name: {} for name in ATTRIBUTES}
    levels = settings.levels
    references = [
        min(levels.relevance),
        max(levels.age_days),
        min(levels.independent_sources),
        False,
    ]
    for index, reference in enumerate(references):
        part_worths[ATTRIBUTES[index]][str(reference)] = 0.0
    for (index, level), value in zip(columns, worth[1:], strict=True):
        part_worths[ATTRIBUTES[index]][str(level)] = float(value)
    ranges = {
        name: max(values.values()) - min(values.values()) for name, values in part_worths.items()
    }
    total_range = sum(ranges.values()) or 1.0
    parameters = len(FEATURES) + 1
    return {
        "responses": len(main),
        "respondents": len(respondents),
        "sufficient_data": len(main) >= 10 * parameters and len(respondents) >= 5,
        "repeat_consistency": consistency(responses, tasks),
        "position_bias_A": float(best["beta"][0]),
        "linear_model": {
            "half_life_days": h,
            "source_saturation": c,
            "loglik": best["loglik"],
            "beta": dict(zip(FEATURES, map(float, best["beta"][1:]), strict=True)),
            "normalized_weights": normalized(best["beta"]),
            "bootstrap_95ci": {
                key: [float(np.percentile([s[key] for s in samples], q)) for q in (2.5, 97.5)]
                for key in (samples[0] if samples else {})
            },
            "bootstrap_valid_samples": len(samples),
            "leave_one_respondent_out_hit_rate": sum(held_out) / len(held_out)
            if held_out
            else None,
        },
        "functional_form_grid": [
            {key: value for key, value in item.items() if key != "beta"} for item in grid
        ],
        "current_config_hit_rate": sum(agreement) / len(agreement),
        "part_worths": part_worths,
        "swing_importance": {name: value / total_range for name, value in ranges.items()},
        "note": (
            "Research estimate from stated preferences. Validate on held-out weeks with "
            "make ranking-evaluate before proposing new weights; runtime change needs D3."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["design", "fit"])
    parser.add_argument("--tasks", type=Path, help="tasks.csv written by design")
    parser.add_argument("--responses", type=Path, help="Filled responses CSV")
    args = parser.parse_args()
    config = load_config()
    settings = config.pipeline.ranking_survey
    if args.command == "design":
        directory = write_design(design(settings), settings.output_dir)
        print(json.dumps({"output": str(directory.resolve())}, ensure_ascii=False))
        return
    if not args.tasks or not args.responses:
        parser.error("fit requires --tasks and --responses")
    tasks = read_tasks(args.tasks)
    report = fit(tasks, read_responses(args.responses, tasks), config)
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    path = settings.output_dir / f"fit_{datetime.now(UTC):%Y%m%d_%H%M%S}.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(path.resolve())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
