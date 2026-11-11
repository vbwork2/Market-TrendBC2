"""E5 benchmark of a fixed, pre-declared set of ranking weights across evidence sources.

Each source scores every candidate: graded lists by tie-aware NDCG@10, a pairwise survey by the
share of choices predicted. No weight is tuned here. Regret is how far a candidate falls below
the best one on a source, in units of that source's bootstrap standard error, so a noisy source
cannot dominate. The recommendation is the candidate with the smallest worst-case regret
(minimax regret, Savage 1951). Research output only: changing runtime weights still needs D3.
"""

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev
from typing import Any

from pydantic import TypeAdapter

from bc02.config import load_config
from bc02.pipeline.preference_survey import features, read_responses, read_tasks
from bc02.pipeline.ranking_evaluation import RankingItem, metrics

# (relevance, freshness, sources, penalty scale). Penalty scale multiplies the configured P.
Candidate = tuple[float, float, float, float]
CANDIDATES: dict[str, Candidate] = {
    "baseline_40_30_30": (0.4, 0.3, 0.3, 1.0),
    "equal_weights": (1 / 3, 1 / 3, 1 / 3, 1.0),
    "brd_v1_no_relevance": (0.0, 0.5, 0.5, 1.0),
    "r50_25_25": (0.5, 0.25, 0.25, 1.0),
    "r60_20_20": (0.6, 0.2, 0.2, 1.0),
    "r60_15_25": (0.6, 0.15, 0.25, 1.0),
    "r70_15_15": (0.7, 0.15, 0.15, 1.0),
    "r80_10_10": (0.8, 0.1, 0.1, 1.0),
    "relevance_only": (1.0, 0.0, 0.0, 1.0),
    "r60_20_20_penalty_70": (0.6, 0.2, 0.2, 0.7),
    "r60_15_25_penalty_70": (0.6, 0.15, 0.25, 0.7),
    "r70_15_15_penalty_70": (0.7, 0.15, 0.15, 0.7),
}
Lists = dict[tuple[str, str], list[RankingItem]]
Choice = tuple[list[float], list[float], bool]


def score(candidate: Candidate, r: float, f: float, s: float, p: float) -> float:
    return candidate[0] * r + candidate[1] * f + candidate[2] * s - candidate[3] * p


def list_score(lists: Lists, candidate: Candidate) -> tuple[float, float]:
    """Mean tie-aware NDCG@10 and precision@5 over lists with at least one positive grade."""
    rows = [
        metrics(
            group,
            [
                score(candidate, item.relevance, item.freshness, item.sources, item.penalty)
                for item in group
            ],
        )
        for group in lists.values()
    ]
    ndcg = [row.ndcg_at_10 for row in rows if row.ndcg_at_10 is not None]
    return (mean(ndcg) if ndcg else 0.0), mean(row.precision_at_5 for row in rows)


def choice_score(choices: list[Choice], candidate: Candidate) -> float:
    """Share of pairwise choices the candidate predicts; a tied score counts as half."""
    hits = 0.0
    for left, right, chose_left in choices:
        difference = score(candidate, *left) - score(candidate, *right)
        hits += 0.5 if abs(difference) < 1e-12 else float((difference > 0) == chose_left)
    return hits / len(choices)


def benchmark(
    label_sets: dict[str, Lists],
    surveys: dict[str, dict[str, list[Choice]]],
    samples: int = 500,
    seed: int = 0,
) -> dict[str, Any]:
    """Score every candidate on every source and pick the minimax-regret candidate."""
    rng = random.Random(seed)
    sources: dict[str, dict[str, Any]] = {}
    for name, lists in label_sets.items():
        point = {key: list_score(lists, value)[0] for key, value in CANDIDATES.items()}
        draws = []
        for _ in range(samples):
            sample = {key: rng.choices(group, k=len(group)) for key, group in lists.items()}
            draws.append({key: list_score(sample, value)[0] for key, value in CANDIDATES.items()})
        sources[name] = {
            "metric": "ndcg_at_10",
            "units": sum(len(group) for group in lists.values()),
            "scores": point,
            "precision_at_5": {
                key: list_score(lists, value)[1] for key, value in CANDIDATES.items()
            },
            "draws": draws,
        }
    for name, by_respondent in surveys.items():
        everyone = [choice for choices in by_respondent.values() for choice in choices]
        point = {key: choice_score(everyone, value) for key, value in CANDIDATES.items()}
        people = list(by_respondent)
        draws = []
        for _ in range(samples):
            sample_choices = [
                choice
                for person in rng.choices(people, k=len(people))
                for choice in by_respondent[person]
            ]
            draws.append(
                {key: choice_score(sample_choices, value) for key, value in CANDIDATES.items()}
            )
        sources[name] = {
            "metric": "choice_accuracy",
            "units": len(everyone),
            "scores": point,
            "draws": draws,
        }
    regrets: dict[str, dict[str, float]] = defaultdict(dict)
    for name, source in sources.items():
        draws = source.pop("draws")
        best = max(source["scores"], key=source["scores"].get)
        # Uncertainty of each candidate's gap to the baseline, paired within bootstrap draws.
        source["delta_vs_baseline"] = {}
        for key in CANDIDATES:
            gaps = sorted(draw[key] - draw["baseline_40_30_30"] for draw in draws)
            source["delta_vs_baseline"][key] = {
                "delta": source["scores"][key] - source["scores"]["baseline_40_30_30"],
                "interval_90": [gaps[int(0.05 * len(gaps))], gaps[int(0.95 * len(gaps)) - 1]],
                "share_not_worse": sum(gap >= 0 for gap in gaps) / len(gaps),
            }
        spread = stdev(draw[best] for draw in draws) or 1e-9
        source["best"] = best
        source["standard_error"] = spread
        for key in CANDIDATES:
            regrets[key][name] = (source["scores"][best] - source["scores"][key]) / spread
    worst = {key: max(values.values()) for key, values in regrets.items()}
    return {
        "candidates": CANDIDATES,
        "sources": sources,
        "regret_in_standard_errors": regrets,
        "worst_regret": dict(sorted(worst.items(), key=lambda item: item[1])),
        # Candidates are listed baseline first, so an exact tie keeps the production weights.
        "recommended": min(CANDIDATES, key=lambda key: worst[key]),
        "note": "Research evidence only; runtime weights change only with D3 approval.",
    }


def read_lists(path: Path) -> Lists:
    adapter = TypeAdapter(RankingItem)
    lists: Lists = defaultdict(list)
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            item = adapter.validate_json(line)
            lists[item.week.isoformat(), item.scope].append(item)
    return dict(lists)


def read_survey(tasks_path: Path, responses_path: Path) -> dict[str, list[Choice]]:
    """Survey choices as runtime signals, using the production half-life, saturation and P."""
    config = load_config()
    half_lives = {pack.ranking.half_life_days for pack in config.domains if pack.status == "active"}
    if len(half_lives) != 1:
        raise ValueError("The benchmark needs one common half-life across active scopes")
    ranking = config.pipeline.ranking
    unreliable = float(ranking["penalties"]["unreliable_source"])
    tasks = read_tasks(tasks_path)
    by_respondent: dict[str, list[Choice]] = defaultdict(list)

    def signals(profile: Any) -> list[float]:
        r, f, s, flag = features(profile, half_lives.copy().pop(), ranking["source_saturation"])
        return [r, f, s, flag * unreliable]

    for row in read_responses(responses_path, tasks):
        task = tasks[row["key"]]
        by_respondent[row["respondent"]].append(
            (signals(task["A"]), signals(task["B"]), row["choice"] == "A")
        )
    return dict(by_respondent)


def named(values: list[str]) -> dict[str, Path]:
    pairs = (value.partition("=") for value in values)
    return {name: Path(path) for name, _, path in pairs}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", action="append", default=[], metavar="NAME=items.jsonl")
    parser.add_argument("--survey", action="append", default=[], metavar="NAME=responses.csv")
    parser.add_argument(
        "--survey-tasks", type=Path, default=Path("data/evaluation/survey/tasks.csv")
    )
    args = parser.parse_args()
    try:
        if not args.labels and not args.survey:
            raise ValueError("Give at least one --labels or --survey source")
        settings = load_config().pipeline.evaluation
        result = benchmark(
            {name: read_lists(path) for name, path in named(args.labels).items()},
            {
                name: read_survey(args.survey_tasks, path)
                for name, path in named(args.survey).items()
            },
            seed=settings.random_seed,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
