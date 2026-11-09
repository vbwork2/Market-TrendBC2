"""Sample-level metrics; undefined denominators stay null instead of claiming perfection."""

from collections import Counter
from collections.abc import Mapping, Sequence
from itertools import combinations
from typing import Any


def classification(rows: Sequence[tuple[bool, bool, float | None]]) -> dict[str, Any]:
    cells: Counter[str] = Counter()
    for expected, selected, _ in rows:
        cells[
            "tp" if expected and selected else "fn" if expected else "fp" if selected else "tn"
        ] += 1
    tp, fp, fn, tn = (cells[key] for key in ("tp", "fp", "fn", "tn"))
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    ranked = sorted(
        rows, key=lambda row: row[2] if row[2] is not None else float("-inf"), reverse=True
    )
    # Average precision groups tied scores, so ordering IDs cannot improve the result.
    positives = sum(expected for expected, _, _ in rows)
    average_precision = None
    if positives and all(score is not None for _, _, score in rows):
        correct, examined, total = 0, 0, 0.0
        groups: dict[float, list[bool]] = {}
        for expected, _, score in ranked:
            assert score is not None
            groups.setdefault(score, []).append(expected)
        for values in groups.values():
            gained = sum(values)
            correct += gained
            examined += len(values)
            total += gained / positives * correct / examined
        average_precision = total
    return {
        "n": len(rows),
        "positive_n": positives,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": precision,
        "recall": recall,
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
        "average_precision": average_precision,
    }


def clustering(expected: Mapping[str, str], actual: Mapping[str, str]) -> dict[str, Any]:
    ids = sorted(expected.keys() & actual.keys())
    pairs = [
        (expected[left] == expected[right], actual[left] == actual[right], None)
        for left, right in combinations(ids, 2)
    ]
    pairwise = classification(pairs)
    precisions, recalls = [], []
    for item in ids:
        truth = {other for other in ids if expected[other] == expected[item]}
        predicted = {other for other in ids if actual[other] == actual[item]}
        overlap = len(truth & predicted)
        precisions.append(overlap / len(predicted))
        recalls.append(overlap / len(truth))
    precision = sum(precisions) / len(ids) if ids else None
    recall = sum(recalls) / len(ids) if ids else None
    return {
        "documents": len(ids),
        "pairwise": pairwise,
        "bcubed_precision": precision,
        "bcubed_recall": recall,
        "bcubed_f1": 2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall
        else None,
        "false_merge_pairs": pairwise["fp"],
        "missed_merge_pairs": pairwise["fn"],
    }
