"""Offline E5 weight search on frozen features and human relevance grades."""

import argparse
import hashlib
import json
import math
import random
from collections import defaultdict
from datetime import date
from itertools import product
from pathlib import Path
from statistics import mean
from typing import Any, Literal

from pydantic import Field, TypeAdapter

from bc02.config import StrictModel, load_config

Weights = tuple[float, float, float]
Group = tuple[date, str]
GRID_STEPS = (0.01, 0.1)


class RankingItem(StrictModel):
    week: date
    scope: str
    event_id: str = Field(min_length=1)
    relevance: float = Field(ge=0, le=1)
    freshness: float = Field(ge=0, le=1)
    sources: float = Field(ge=0, le=1)
    penalty: float = Field(ge=0, allow_inf_nan=False)
    grade: int = Field(strict=True, ge=0, le=3)
    label_origin: Literal["human"]


class RankingMetrics(StrictModel):
    ndcg_at_10: float | None
    precision_at_5: float
    zero_grade_at_5: int


def measure(items: list[RankingItem], weights: Weights) -> RankingMetrics:
    def order(item: RankingItem) -> tuple[float, str]:
        relevance, freshness, sources = weights
        score = (
            relevance * item.relevance
            + freshness * item.freshness
            + sources * item.sources
            - item.penalty
        )
        return -score, item.event_id

    def dcg(grades: list[int]) -> float:
        return sum(
            ((1 << grade) - 1) / math.log2(position + 2)
            for position, grade in enumerate(grades[:10])
        )

    grades = [item.grade for item in sorted(items, key=order)]
    ideal = dcg(sorted(grades, reverse=True))
    return RankingMetrics(
        ndcg_at_10=dcg(grades) / ideal if ideal else None,
        precision_at_5=sum(grade >= 2 for grade in grades[:5]) / 5,
        zero_grade_at_5=grades[:5].count(0),
    )


def prepare_groups(
    items: list[RankingItem], scopes: set[str], test_start: date
) -> tuple[dict[Group, list[RankingItem]], dict[Group, list[RankingItem]]]:
    dev: dict[Group, list[RankingItem]] = defaultdict(list)
    test: dict[Group, list[RankingItem]] = defaultdict(list)
    seen: set[tuple[date, str, str]] = set()
    event_weeks: dict[str, date] = {}
    for item in items:
        if item.week.weekday() != 0 or item.scope not in scopes:
            raise ValueError("Every item needs a Monday week and an active scope")
        key = (item.week, item.scope, item.event_id)
        if key in seen:
            raise ValueError("Duplicate event in a week and scope")
        seen.add(key)
        if event_weeks.setdefault(item.event_id, item.week) != item.week:
            raise ValueError("An event appears in multiple weeks")
        groups = dev if item.week < test_start else test
        groups[item.week, item.scope].append(item)
    for name, groups in (("dev", dev), ("test", test)):
        weeks = {week for week, _ in groups}
        if not weeks or any(
            len(groups.get((week, scope), [])) < 10 for week in weeks for scope in scopes
        ):
            raise ValueError(f"{name} needs at least 10 judged events per week and active scope")
    return dict(dev), dict(test)


def summarize(metrics: dict[Group, RankingMetrics]) -> dict[str, float | int | None]:
    ndcg = [row.ndcg_at_10 for row in metrics.values() if row.ndcg_at_10 is not None]
    return {
        "groups": len(metrics),
        "groups_with_gain": len(ndcg),
        "ndcg_at_10": mean(ndcg) if ndcg else None,
        "precision_at_5": mean(row.precision_at_5 for row in metrics.values()),
        "zero_grade_at_5": sum(row.zero_grade_at_5 for row in metrics.values()),
    }


def guards(
    candidate: dict[Group, RankingMetrics], baseline: dict[Group, RankingMetrics], scopes: set[str]
) -> bool:
    for scope in scopes:
        new = [row for key, row in candidate.items() if key[1] == scope]
        old = [row for key, row in baseline.items() if key[1] == scope]
        if sum(row.zero_grade_at_5 for row in new) > sum(
            row.zero_grade_at_5 for row in old
        ) or mean(row.precision_at_5 for row in new) < mean(row.precision_at_5 for row in old):
            return False
    return True


def paired_uncertainty(deltas: list[float]) -> dict[str, Any]:
    # The two-sided exact sign-flip test cannot reach 0.05 with fewer than six blocks.
    count = len(deltas)
    result: dict[str, Any] = {
        "weeks": count,
        "delta": mean(deltas) if count else None,
        "ci95": None,
        "p": None,
    }
    if count < 6:
        return result
    randomizer = random.Random(0)
    bootstrap = sorted(mean(randomizer.choices(deltas, k=count)) for _ in range(10_000))
    result["ci95"] = [bootstrap[249], bootstrap[9749]]
    observed = abs(sum(deltas))
    if count <= 12:
        signs = product((-1, 1), repeat=count)
        extreme = sum(
            abs(sum(delta * sign for delta, sign in zip(deltas, trial, strict=True)))
            >= observed - 1e-12
            for trial in signs
        )
        result["p"] = extreme / (2**count)
    else:
        extreme = sum(
            abs(sum(delta * randomizer.choice((-1, 1)) for delta in deltas)) >= observed - 1e-12
            for _ in range(10_000)
        )
        result["p"] = (extreme + 1) / 10_001
    return result


def evaluate(
    items: list[RankingItem],
    baseline: Weights,
    scopes: set[str],
    test_start: date,
    *,
    grid_step: float = GRID_STEPS[0],
) -> dict[str, Any]:
    if grid_step not in GRID_STEPS:
        raise ValueError("Grid step must be 0.01 or 0.1")
    divisions = round(1 / grid_step)
    dev, test = prepare_groups(items, scopes, test_start)
    baseline_dev = {key: measure(group, baseline) for key, group in dev.items()}
    selected = baseline
    best = summarize(baseline_dev)["ndcg_at_10"]
    if best is None:
        raise ValueError("Dev needs at least one positive human grade")
    tied_weights = [baseline]
    # Enumerate integer triples that sum to divisions before converting to weights.
    candidates: list[Weights] = [
        (
            relevance / divisions,
            freshness / divisions,
            (divisions - relevance - freshness) / divisions,
        )
        for relevance in range(divisions + 1)
        for freshness in range(divisions - relevance + 1)
    ]
    grid_points = len(candidates)
    candidates.append((1 / 3, 1 / 3, 1 / 3))
    candidates.sort(key=lambda weights: (math.dist(weights, baseline), weights))
    for weights in candidates:
        if weights == baseline:
            continue
        metrics = {key: measure(group, weights) for key, group in dev.items()}
        score = summarize(metrics)["ndcg_at_10"]
        if score is None or score < best - 1e-12 or not guards(metrics, baseline_dev, scopes):
            continue
        if score > best + 1e-12:
            best, selected = score, weights
            tied_weights = [weights]
        else:
            tied_weights.append(weights)

    relevance, freshness, sources = baseline
    # Keep the other weights and penalties fixed when removing a term.
    comparisons: dict[str, Weights] = {
        "equal_weights": (1 / 3, 1 / 3, 1 / 3),
        "relevance_only": (1, 0, 0),
        "relevance_heavy": (0.6, 0.2, 0.2),
        "freshness_and_sources_equal": (0, 0.5, 0.5),
        "without_relevance": (0, freshness, sources),
        "without_freshness": (relevance, 0, sources),
        "without_sources": (relevance, freshness, 0),
    }
    dev_diagnostics = {
        name: {
            "weights": weights,
            **summarize({key: measure(group, weights) for key, group in dev.items()}),
        }
        for name, weights in comparisons.items()
    }
    dev_diagnostics["baseline"] = {"weights": baseline, **summarize(baseline_dev)}

    # Only the locked dev winner and the baseline are evaluated on holdout.
    old = {key: measure(group, baseline) for key, group in test.items()}
    new = {key: measure(group, selected) for key, group in test.items()}
    weekly: dict[date, list[float]] = defaultdict(list)
    deltas_by_scope: dict[str, dict[str, float | None]] = {scope: {} for scope in sorted(scopes)}
    for week, scope in sorted(test):
        previous = old[week, scope].ndcg_at_10
        current = new[week, scope].ndcg_at_10
        delta = current - previous if current is not None and previous is not None else None
        deltas_by_scope[scope][week.isoformat()] = delta
        if delta is not None:
            weekly[week].append(delta)
    comparison = paired_uncertainty([mean(deltas) for _, deltas in sorted(weekly.items())])
    passes_guards = guards(new, old, scopes)
    ci = comparison["ci95"]
    p_value = comparison["p"]
    passes = (
        selected != baseline
        and all(len(deltas) == len(scopes) for deltas in weekly.values())
        and len(weekly) == len({key[0] for key in test})
        and ci is not None
        and ci[0] > 0
        and p_value is not None
        and p_value < 0.05
        and passes_guards
    )
    return {
        "grid_step": grid_step,
        "grid_points": grid_points,
        "baseline": baseline,
        "dev_winner": selected,
        "dev_baseline_ndcg_at_10": summarize(baseline_dev)["ndcg_at_10"],
        "dev_winner_ndcg_at_10": best,
        "dev_tied_weights": tied_weights,
        "dev_diagnostics": dev_diagnostics,
        "holdout_comparison": comparison,
        "weekly_deltas": {
            week.isoformat(): mean(deltas) for week, deltas in sorted(weekly.items())
        },
        "holdout_by_scope": {
            scope: {
                "baseline": summarize({key: row for key, row in old.items() if key[1] == scope}),
                "candidate": summarize({key: row for key, row in new.items() if key[1] == scope}),
                "weekly_deltas": deltas_by_scope[scope],
            }
            for scope in sorted(scopes)
        },
        "holdout_guards_passed": passes_guards,
        "eligible_for_review": passes,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--test-start", type=date.fromisoformat, required=True)
    parser.add_argument(
        "--grid-step",
        type=float,
        choices=GRID_STEPS,
        default=GRID_STEPS[0],
        help="Weight grid spacing (default: %(default)s)",
    )
    args = parser.parse_args()
    try:
        if args.test_start.weekday() != 0:
            raise ValueError("--test-start must be a Monday")
        raw = args.dataset.read_bytes()
        adapter = TypeAdapter(RankingItem)
        items = [adapter.validate_json(line) for line in raw.splitlines() if line.strip()]
        active = [pack for pack in load_config().domains if pack.status == "active"]
        baselines = {
            (pack.ranking.relevance, pack.ranking.freshness, pack.ranking.sources)
            for pack in active
        }
        if len(baselines) != 1:
            raise ValueError("E5 shared-weight comparison requires one common production baseline")
        result = evaluate(
            items,
            baselines.pop(),
            {pack.domain_id for pack in active},
            args.test_start,
            grid_step=args.grid_step,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(
        json.dumps(
            {
                "dataset_sha256": hashlib.sha256(raw).hexdigest(),
                "test_start": args.test_start.isoformat(),
                "items": len(items),
                **result,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
