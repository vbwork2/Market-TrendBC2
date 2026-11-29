"""Offline E5 weight search on frozen features and graded reading priority.

Grades come from human judges or, when none are available, from AI proxy raters
(label_origin llm_proxy). Proxy results are descriptive only and never eligible for review.
"""

import argparse
import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from datetime import date
from itertools import product
from pathlib import Path
from statistics import mean, stdev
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
    # feedback: implicit dashboard ratings (ranking_feedback.py), position-biased.
    label_origin: Literal["human", "llm_proxy", "feedback"]


class RankingMetrics(StrictModel):
    ndcg_at_10: float | None
    precision_at_5: float
    # Expected count under random order within tied scores, so it can be fractional.
    zero_grade_at_5: float
    err_at_10: float


# ERR (Chapelle, Metzler, Zhang & Grinspan, CIKM 2009): a reader scans down the list and stops
# at an item with probability (2^grade - 1) / 2^max_grade; ERR is the expected 1/rank of the stop.
ERR_MAX_GRADE = 3
ERR_DEPTH = 10


def stop_probability(grade: int) -> float:
    return ((1 << grade) - 1) / (1 << ERR_MAX_GRADE)


def elementary(values: list[float], depth: int) -> list[float]:
    """e_0..e_depth: e_j is the sum of products over every j-element subset of values."""
    sums = [1.0] + [0.0] * depth
    for value in values:
        for size in range(depth, 0, -1):
            sums[size] += sums[size - 1] * value
    return sums


def tied_block_err(grades: list[int], start: int) -> float:
    """Expected ERR contribution of a tied block at positions start.., given the reader reached it.

    In a uniform random order, the item at slot j is any item x with probability 1/n, and the j
    items before it are a uniform j-subset of the others. The chance of passing that subset is
    e_j(continue probabilities of the others) / C(n - 1, j), so the expectation is exact.
    """
    count = len(grades)
    slots = min(count, ERR_DEPTH - start)
    if slots <= 0:
        return 0.0
    total = 0.0
    for grade, copies in Counter(grades).items():
        others = list(grades)
        others.remove(grade)
        passing = elementary([1 - stop_probability(other) for other in others], slots - 1)
        for slot in range(slots):
            reach = passing[slot] / math.comb(count - 1, slot)
            total += copies / count * stop_probability(grade) * reach / (start + slot + 1)
    return total


def metrics(items: list[RankingItem], scores: list[float]) -> RankingMetrics:
    """Tie-aware metrics: the expectation over all orders of items with equal scores.

    Arbitrary tie-breaks (for example by event_id hash) make coarse signals look better or
    worse by luck. The expectation is exact by linearity: each tied block contributes its mean
    gain times the discounts of the positions it occupies (McSherry & Najork, ECIR 2008).
    """

    def discount(position: int) -> float:
        return 1 / math.log2(position + 2) if position < 10 else 0.0

    blocks: dict[float, list[int]] = defaultdict(list)
    for item, score in zip(items, scores, strict=True):
        blocks[round(score, 9)].append(item.grade)
    dcg = useful = zero = err = 0.0
    reach = 1.0  # Chance the reader passes every earlier block without stopping
    position = 0
    for score in sorted(blocks, reverse=True):
        grades = blocks[score]
        span = range(position, position + len(grades))
        dcg += mean((1 << grade) - 1 for grade in grades) * sum(discount(at) for at in span)
        top = sum(at < 5 for at in span)
        useful += sum(grade >= 2 for grade in grades) / len(grades) * top
        zero += grades.count(0) / len(grades) * top
        # Passing a whole block does not depend on its inner order, so blocks chain exactly.
        err += reach * tied_block_err(grades, position)
        reach *= math.prod(1 - stop_probability(grade) for grade in grades)
        position += len(grades)
    ideal = sum(
        ((1 << grade) - 1) * discount(at)
        for at, grade in enumerate(sorted((item.grade for item in items), reverse=True))
    )
    return RankingMetrics(
        ndcg_at_10=dcg / ideal if ideal else None,
        precision_at_5=useful / 5,
        zero_grade_at_5=zero,
        err_at_10=err,
    )


def measure(items: list[RankingItem], weights: Weights) -> RankingMetrics:
    relevance, freshness, sources = weights
    return metrics(
        items,
        [
            relevance * item.relevance
            + freshness * item.freshness
            + sources * item.sources
            - item.penalty
            for item in items
        ],
    )


def measure_rrf(items: list[RankingItem], k: int) -> RankingMetrics:
    """V3: reciprocal rank fusion of R, F, S (higher is better) and P (lower is better).

    P is fused as its own ranked list instead of being subtracted, because RRF scores are not
    on the D scale. Tied signal values share the best rank; tied fused scores are averaged.
    """

    def ranks(values: list[float]) -> list[int]:
        return [1 + sum(other > value for other in values) for value in values]

    signals = [
        [item.relevance for item in items],
        [item.freshness for item in items],
        [item.sources for item in items],
        [-item.penalty for item in items],
    ]
    fused = [0.0] * len(items)
    for values in signals:
        for index, position in enumerate(ranks(values)):
            fused[index] += 1 / (k + position)
    return metrics(items, fused)


def signal_ranges(groups: dict[Group, list[RankingItem]]) -> dict[str, float]:
    """Mean within-list spread of each signal; weight x spread is a term's real leverage."""
    return {
        name: mean(
            max(getattr(item, name) for item in group) - min(getattr(item, name) for item in group)
            for group in groups.values()
        )
        for name in ("relevance", "freshness", "sources", "penalty")
    }


def swing(weights: Weights, ranges: dict[str, float]) -> dict[str, float]:
    """Score change from the lowest to the highest value of each term within a list."""
    return {
        "relevance": weights[0] * ranges["relevance"],
        "freshness": weights[1] * ranges["freshness"],
        "sources": weights[2] * ranges["sources"],
        "penalty": ranges["penalty"],
    }


def simplex(divisions: int) -> list[Weights]:
    # Enumerate integer triples that sum to divisions before converting to weights.
    return [
        (
            relevance / divisions,
            freshness / divisions,
            (divisions - relevance - freshness) / divisions,
        )
        for relevance in range(divisions + 1)
        for freshness in range(divisions - relevance + 1)
    ]


def resample(
    groups: dict[Group, list[RankingItem]], rng: random.Random
) -> dict[Group, list[RankingItem]]:
    return {key: rng.choices(group, k=len(group)) for key, group in groups.items()}


def mean_ndcg(groups: dict[Group, list[RankingItem]], weights: Weights) -> float | None:
    values = [
        value
        for group in groups.values()
        if (value := measure(group, weights).ndcg_at_10) is not None
    ]
    return mean(values) if values else None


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


def summarize(metrics: dict[Group, RankingMetrics]) -> dict[str, Any]:
    ndcg = [row.ndcg_at_10 for row in metrics.values() if row.ndcg_at_10 is not None]
    return {
        "groups": len(metrics),
        "groups_with_gain": len(ndcg),
        "ndcg_at_10": mean(ndcg) if ndcg else None,
        "precision_at_5": mean(row.precision_at_5 for row in metrics.values()),
        "zero_grade_at_5": sum(row.zero_grade_at_5 for row in metrics.values()),
        "err_at_10": mean(row.err_at_10 for row in metrics.values()),
    }


def guards(
    candidate: dict[Group, RankingMetrics], baseline: dict[Group, RankingMetrics], scopes: set[str]
) -> bool:
    for scope in scopes:
        new = [row for key, row in candidate.items() if key[1] == scope]
        old = [row for key, row in baseline.items() if key[1] == scope]
        if (
            sum(row.zero_grade_at_5 for row in new) > sum(row.zero_grade_at_5 for row in old) + 1e-9
            or mean(row.precision_at_5 for row in new)
            < mean(row.precision_at_5 for row in old) - 1e-9
        ):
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


def one_standard_error(
    eligible: dict[Weights, float], baseline: Weights, standard_error: float
) -> tuple[list[Weights], Weights]:
    """Weights within one standard error of the best score, and the one nearest baseline."""
    best = max(eligible.values())
    selection_set = [
        weights for weights, score in eligible.items() if score >= best - standard_error - 1e-12
    ]
    return selection_set, min(
        selection_set, key=lambda weights: (math.dist(weights, baseline), weights)
    )


def evaluate(
    items: list[RankingItem],
    baseline: Weights,
    scopes: set[str],
    test_start: date,
    *,
    grid_step: float = GRID_STEPS[0],
    rrf_k: int = 60,
    candidates: dict[str, Weights] | None = None,
    bootstrap_samples: int = 200,
    seed: int = 0,
) -> dict[str, Any]:
    """Select weights on dev with the one-standard-error rule, then one locked holdout test.

    The dev argmax over thousands of weights on few lists mostly rewards noise. Instead, every
    eligible weight within one bootstrap standard error of the best dev NDCG@10 counts as
    equally good, and the one closest to the production baseline is chosen (Breiman et al.
    1984; Hastie, Tibshirani & Friedman 2009, section 7.10). The baseline stays when it is
    inside that set.
    """
    if grid_step not in GRID_STEPS:
        raise ValueError("Grid step must be 0.01 or 0.1")
    origins = {item.label_origin for item in items}
    if len(origins) != 1:
        raise ValueError("Use one label origin per run; do not mix human and llm_proxy grades")
    label_origin = origins.pop()
    dev, test = prepare_groups(items, scopes, test_start)
    baseline_dev = {key: measure(group, baseline) for key, group in dev.items()}
    baseline_score = summarize(baseline_dev)["ndcg_at_10"]
    if baseline_score is None:
        raise ValueError("Dev needs at least one positive grade")
    grid = simplex(round(1 / grid_step))
    grid_points = len(grid)
    grid.append((1 / 3, 1 / 3, 1 / 3))
    grid.sort(key=lambda weights: (math.dist(weights, baseline), weights))
    # Weights that worsen top-5 precision or zero-grade counts on dev are never selected.
    eligible: dict[Weights, float] = {baseline: baseline_score}
    for weights in grid:
        metrics_dev = {key: measure(group, weights) for key, group in dev.items()}
        score = summarize(metrics_dev)["ndcg_at_10"]
        if score is not None and guards(metrics_dev, baseline_dev, scopes):
            eligible[weights] = score
    best_score = max(eligible.values())
    best = min(
        (weights for weights, score in eligible.items() if score >= best_score - 1e-12),
        key=lambda weights: (math.dist(weights, baseline), weights),
    )
    tied_weights = sorted(
        (weights for weights, score in eligible.items() if score >= best_score - 1e-12),
        key=lambda weights: (math.dist(weights, baseline), weights),
    )

    # Bootstrap events within each dev list: standard error of the best score and how
    # often each coarse weight would win, to show whether the dev optimum is stable.
    rng = random.Random(seed)
    coarse = simplex(20)
    replicate_scores: list[float] = []
    winners: Counter[Weights] = Counter()
    for _ in range(bootstrap_samples):
        sample = resample(dev, rng)
        value = mean_ndcg(sample, best)
        if value is not None:
            replicate_scores.append(value)
        scored = [(mean_ndcg(sample, weights), weights) for weights in coarse]
        valid = [(score, weights) for score, weights in scored if score is not None]
        if valid:
            top = max(score for score, _ in valid)
            winners[
                min(
                    (weights for score, weights in valid if score >= top - 1e-12),
                    key=lambda weights: (math.dist(weights, baseline), weights),
                )
            ] += 1
    standard_error = stdev(replicate_scores) if len(replicate_scores) > 1 else 0.0
    selection_set, selected = one_standard_error(eligible, baseline, standard_error)
    picks = sorted(weights[0] for weights in winners.elements())

    def quantile(values: list[float], share: float) -> float | None:
        return values[min(len(values) - 1, int(share * len(values)))] if values else None

    dev_ranges = signal_ranges(dev)
    test_ranges = signal_ranges(test)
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
        **(candidates or {}),
    }
    dev_diagnostics: dict[str, Any] = {
        name: {
            "weights": weights,
            "swing": swing(weights, dev_ranges),
            **summarize({key: measure(group, weights) for key, group in dev.items()}),
        }
        for name, weights in {**comparisons, "baseline": baseline, "dev_best": best}.items()
    }
    dev_diagnostics["rrf"] = {
        "rrf_k": rrf_k,
        **summarize({key: measure_rrf(group, rrf_k) for key, group in dev.items()}),
    }

    # Only the locked dev winner and the baseline are compared on holdout.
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
    # Fixed, pre-registered variants on holdout for description only. Selection and
    # eligibility use the single locked comparison above.
    holdout_descriptive: dict[str, Any] = {
        name: {
            "weights": weights,
            "swing": swing(weights, test_ranges),
            **summarize({key: measure(group, weights) for key, group in test.items()}),
        }
        for name, weights in {
            **comparisons,
            "baseline": baseline,
            "dev_best": best,
            "dev_winner": selected,
        }.items()
    }
    holdout_descriptive["rrf"] = {
        "rrf_k": rrf_k,
        **summarize({key: measure_rrf(group, rrf_k) for key, group in test.items()}),
    }
    passes = (
        label_origin == "human"
        and selected != baseline
        and all(len(deltas) == len(scopes) for deltas in weekly.values())
        and len(weekly) == len({key[0] for key in test})
        and ci is not None
        and ci[0] > 0
        and p_value is not None
        and p_value < 0.05
        and passes_guards
    )
    return {
        "label_origin": label_origin,
        "metric": "tie-aware expected NDCG@10, P@5 and zero grades in top 5",
        "selection_rule": "one standard error of the dev best, closest to baseline",
        "grid_step": grid_step,
        "grid_points": grid_points,
        "baseline": baseline,
        "dev_winner": selected,
        "dev_baseline_ndcg_at_10": baseline_score,
        "dev_winner_ndcg_at_10": eligible[selected],
        "dev_best": best,
        "dev_best_ndcg_at_10": best_score,
        "dev_best_standard_error": standard_error,
        "dev_tied_weights": tied_weights,
        "dev_selection_set": {
            "count": len(selection_set),
            "baseline_included": baseline in selection_set,
            **{
                name: [
                    min(weights[index] for weights in selection_set),
                    max(weights[index] for weights in selection_set),
                ]
                for index, name in enumerate(("relevance", "freshness", "sources"))
            },
        },
        "dev_stability": {
            "bootstrap_samples": bootstrap_samples,
            "grid_step": 0.05,
            "relevance_weight_median": quantile(picks, 0.5),
            "relevance_weight_90": [quantile(picks, 0.05), quantile(picks, 0.95)],
            "top_picks": [[weights, count] for weights, count in winners.most_common(5)],
        },
        "signal_ranges": {"dev": dev_ranges, "holdout": test_ranges},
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
        "holdout_descriptive": holdout_descriptive,
        "holdout_guards_passed": passes_guards,
        "eligible_for_review": passes,
    }


def parse_candidates(values: list[str]) -> dict[str, Weights]:
    parsed: dict[str, Weights] = {}
    for value in values:
        name, _, numbers = value.partition("=")
        weights = tuple(float(number) for number in numbers.split(",") if number)
        if not name or len(weights) != 3 or min(weights) < 0:
            raise ValueError("--candidate must look like NAME=R,F,S with non-negative weights")
        parsed[name] = (weights[0], weights[1], weights[2])
    return parsed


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
    parser.add_argument(
        "--candidate",
        action="append",
        default=[],
        metavar="NAME=R,F,S",
        help="Extra pre-registered weights reported in diagnostics; never selected on holdout",
    )
    args = parser.parse_args()
    try:
        if args.test_start.weekday() != 0:
            raise ValueError("--test-start must be a Monday")
        raw = args.dataset.read_bytes()
        adapter = TypeAdapter(RankingItem)
        items = [adapter.validate_json(line) for line in raw.splitlines() if line.strip()]
        config = load_config()
        settings = config.pipeline.evaluation
        active = [pack for pack in config.domains if pack.status == "active"]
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
            rrf_k=settings.rrf_k,
            candidates=parse_candidates(args.candidate),
            bootstrap_samples=settings.selection_bootstrap,
            seed=settings.random_seed,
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
