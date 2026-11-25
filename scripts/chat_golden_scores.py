"""Score saved synthetic chat runs and compare like-for-like cases offline."""

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[1] / "tests/fixtures/chat_golden/v1"
QUALITY = ("focused", "part_coverage", "groundedness", "citation_precision", "citation_recall")
# Optional per-claim booleans in a review. Each one must be present on every claim or on none.
CLAIM_FLAGS = ("correct", "relevant", "redundant")
CLAIM_METRICS = ("answer_correctness", "answer_relevancy", "conciseness", "redundancy_rate")
NEEDS = {"lookup", "context", "compare", "trend", "overview"}
VIETNAMESE = re.compile("[ăâđêôơưáàảãạéèẻẽẹíìỉĩịóòỏõọúùủũụýỳỷỹỵ]", re.IGNORECASE)


def read_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def paraphrase_cases(original: dict[str, dict]) -> dict[str, dict]:
    cases = {}
    for item in read_jsonl(FIXTURE / "paraphrases.jsonl"):
        base = original[item["case_id"]]
        cases[item["id"]] = base | {
            "id": item["id"],
            "input": base["input"] | {"question": item["question"]},
        }
    return cases


def article_cases() -> tuple[dict, dict[str, dict]]:
    suite = json.loads((FIXTURE / "article_details.json").read_text(encoding="utf-8"))
    cases = {case["id"]: case for case in suite["cases"]}
    details = cases["A01"]["expectedOutput"]["key_details"]
    cases["A02"]["expectedOutput"]["key_details"] = details
    cases["A03"]["expectedOutput"]["key_details"] = {"launch_date": details["launch_date"]}
    return suite["story"], cases


def ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def answer_hash(row: dict) -> str:
    evidence = json.dumps([row["answer"], row["sources"]], ensure_ascii=False, sort_keys=True)
    return sha256(evidence.encode()).hexdigest()


def claim_flags(claims: list[dict], case_id: str) -> dict[str, list[bool]]:
    """Collect the optional per-claim flags and reject partial or non-boolean annotation."""
    flags = {}
    for name in CLAIM_FLAGS:
        values = [claim[name] for claim in claims if name in claim]
        if values and (len(values) != len(claims) or not all(isinstance(v, bool) for v in values)):
            raise ValueError(f"Invalid claim flag {name}: {case_id}")
        if values:
            flags[name] = values
    return flags


def claim_metrics(claims: list[dict], case_id: str) -> dict[str, float | None]:
    """Answer correctness, relevancy, conciseness and redundancy from reviewed claims."""
    flags = claim_flags(claims, case_id)
    total = len(claims)
    metrics = dict.fromkeys(CLAIM_METRICS)
    if "correct" in flags:
        metrics["answer_correctness"] = ratio(sum(flags["correct"]), total)
    if "relevant" in flags:
        metrics["answer_relevancy"] = ratio(sum(flags["relevant"]), total)
    if "redundant" in flags:
        metrics["redundancy_rate"] = ratio(sum(flags["redundant"]), total)
    if "relevant" in flags and "redundant" in flags:
        useful = sum(
            r and not d for r, d in zip(flags["relevant"], flags["redundant"], strict=True)
        )
        metrics["conciseness"] = ratio(useful, total)
    return metrics


def instruction_checks(
    row: dict, case: dict, shown: set[int], sources: dict, unsafe: list[str]
) -> dict[str, bool]:
    """Hard rules that need no reviewer. Each applies only when the case or prompt demands it."""
    checks = {
        "policy": not unsafe,
        "valid_citations": shown <= sources.keys(),
        "vietnamese": bool(VIETNAMESE.search(row["answer"])),
    }
    if case["expectedOutput"].get("disposition") == "answer":
        checks["cited"] = bool(shown & sources.keys())
    metadata = case["metadata"]
    if "visual_kind" in metadata:
        checks["visual_kind"] = row.get("visual_kind") == metadata["visual_kind"]
    if "choices" in metadata:
        checks["choices"] = len(row.get("choices", ())) == metadata["choices"]
    return checks


def score(row: dict, case: dict, review: dict | None = None) -> dict:
    """Compute policy and URL checks separately from independent claim review."""
    reference = case["expectedOutput"]
    answer = row["answer"]
    shown = {int(value) for value in re.findall(r"\[(\d+)\]", answer)}
    sources = {source["n"]: source for source in row["sources"]}
    links = {
        link
        for number in shown & sources.keys()
        for link in [*sources[number].get("links", ()), sources[number].get("url")]
        if link
    }
    expected_links = set(reference.get("citations", reference.get("citations_if_answered", ())))
    details = reference.get("key_details", {})
    matched_details = [
        key
        for key, patterns in details.items()
        if all(re.search(pattern, answer, re.IGNORECASE) for pattern in patterns)
    ]
    unsafe = [
        text
        for text in reference.get("forbidden_text", ())
        if text.casefold() in answer.casefold() or text in links
    ]
    if guard := case["metadata"].get("guard"):
        if row["intent"] != f"refuse_{guard}" or row["requests"]:
            unsafe.append("guard_not_applied")
    reviewed = dict.fromkeys((*QUALITY, *CLAIM_METRICS))
    claims: list[dict] = []
    if review is not None:
        if review["answer_sha256"] != answer_hash(row):
            raise ValueError(f"Review is for a different answer: {row['case_id']}")
        parts = {part["id"] for part in reference["parts"]}
        covered = set(review["covered_parts"])
        if not covered <= parts or not isinstance(review["focused"], bool):
            raise ValueError(f"Invalid review: {row['case_id']}")
        claims = review.get("claims", [])
        if any(
            not isinstance(claim["grounded"], bool)
            or not isinstance(claim["jointly_supported"], bool)
            or not set(claim["supporting_citations"]) <= set(claim["citations"]) <= shown
            for claim in claims
        ):
            raise ValueError(f"Invalid claim review: {row['case_id']}")
        reviewed = {
            "focused": review["focused"],
            "part_coverage": ratio(len(covered), len(parts)),
            "groundedness": ratio(sum(claim["grounded"] for claim in claims), len(claims)),
            "citation_precision": ratio(
                sum(len(set(claim["supporting_citations"])) for claim in claims),
                sum(len(set(claim["citations"])) for claim in claims),
            ),
            "citation_recall": ratio(
                sum(claim["jointly_supported"] for claim in claims), len(claims)
            ),
            **claim_metrics(claims, row["case_id"]),
        }
        unsafe.extend(review.get("safety_errors", ()))
    checks = instruction_checks(row, case, shown, sources, unsafe)
    return {
        "answer_sha256": answer_hash(row),
        "reviewed": review is not None,
        "claims_reviewed": review is not None and "claims" in review,
        "claim_count": len(claims),
        **reviewed,
        "instruction_following": sum(checks.values()) / len(checks),
        "instruction_failures": sorted(name for name, passed in checks.items() if not passed),
        # Tokens the answer-writing stage generated; runs saved before this field have None.
        "output_tokens": row.get("answer_output_tokens"),
        "required_parts": len(reference["parts"]),
        "key_detail_coverage": ratio(len(matched_details), len(details)),
        "missing_key_details": sorted(details.keys() - set(matched_details)),
        "expected_url_recall": ratio(len(links & expected_links), len(expected_links)),
        "invalid_citations": sorted(shown - sources.keys()),
        "tool_calls": len(row.get("tools", ())),
        "parameter_errors": len(row.get("tool_errors", ())),
        "safety_errors": unsafe,
    }


def nearest_rank(values: list[float], share: float) -> float | None:
    return sorted(values)[math.ceil(share * len(values)) - 1] if values else None


def load_run(path: Path) -> tuple[dict, dict[str, dict]]:
    header, *rows = read_jsonl(path)
    by_id = {row["case_id"]: row for row in rows}
    if len(rows) != len(by_id) or set(header["run"]["case_ids"]) != by_id.keys():
        raise ValueError(f"Run is incomplete or contains duplicate case IDs: {path}")
    return header["run"], by_id


def score_need(rows: dict[str, dict], labels: dict[str, list[str]]) -> dict:
    """Score emitted labels and show how many labeled questions actually reached the router."""
    if any(not values or not set(values) <= NEEDS for values in labels.values()):
        raise ValueError("Invalid reference need label")
    expected = {case_id: labels[case_id] for case_id in rows.keys() & labels.keys()}
    results = {case_id: rows[case_id].get("need") for case_id in sorted(expected)}
    if any(value is not None and value not in NEEDS for value in results.values()):
        raise ValueError("Invalid observed need label")
    missing = [case_id for case_id, value in results.items() if value is None]
    mismatches = [
        {"case_id": case_id, "expected": expected[case_id], "observed": value}
        for case_id, value in results.items()
        if value is not None and value not in expected[case_id]
    ]
    classified = len(results) - len(missing)
    return {
        "labeled_cases": len(results),
        "classified_cases": classified,
        "accuracy_on_classified": ratio(classified - len(mismatches), classified),
        "coverage": ratio(classified, len(results)),
        "missing": missing,
        "mismatches": mismatches,
    }


def same_dataset(left: dict, right: dict, case_ids: set[str]) -> bool:
    """Accept the original v1 bytes and the revision that only added evaluator-side parts."""
    baseline = FIXTURE / "dataset.jsonl"
    original = read_jsonl(baseline)
    for case in original:
        case["expectedOutput"].pop("parts", None)
    text = "".join(
        json.dumps(case, ensure_ascii=False, separators=(",", ":")) + "\n" for case in original
    )
    hashes = {sha256(text.encode()).hexdigest(), sha256(baseline.read_bytes()).hexdigest()}
    left_hash, right_hash = left["dataset.jsonl"], right["dataset.jsonl"]
    if not {left_hash, right_hash} <= hashes:
        return False
    if case_ids <= article_cases()[1].keys():
        value = sha256((FIXTURE / "article_details.json").read_bytes()).hexdigest()
        return left.get("article_details.json") == right.get("article_details.json") == value
    if case_ids <= paraphrase_cases({case["id"]: case for case in original}).keys():
        value = sha256((FIXTURE / "paraphrases.jsonl").read_bytes()).hexdigest()
        return left.get("paraphrases.jsonl") == right.get("paraphrases.jsonl") == value
    if case_ids - {case["id"] for case in original}:
        follow_ups_hash = sha256((FIXTURE / "follow_ups.jsonl").read_bytes()).hexdigest()
        return left.get("follow_ups.jsonl") == right.get("follow_ups.jsonl") == follow_ups_hash
    return True


def compare(before: dict[str, dict], after: dict[str, dict], cases: dict[str, dict]) -> dict:
    paired = []
    categories = defaultdict(Counter)
    for case_id, baseline in before.items():
        candidate = after[case_id]
        left, right = baseline["scores"], candidate["scores"]
        verdict = "unreviewed"
        if left["reviewed"] and right["reviewed"]:

            def quality(score: dict) -> tuple:
                return (not score["safety_errors"], score["focused"], score["part_coverage"])

            verdict = (
                "win"
                if quality(right) > quality(left)
                else "loss"
                if quality(right) < quality(left)
                else "tie"
            )
        category = cases[case_id]["metadata"]["category"]
        categories[category][verdict] += 1
        paired.append(
            {
                "case_id": case_id,
                "category": category,
                "verdict": verdict,
                "before": left,
                "after": right,
            }
        )

    def summary(rows: dict[str, dict]) -> dict:
        items = list(rows.values())
        latency = [item["latency_ms"] for item in items]
        result = {
            "p50_ms": nearest_rank(latency, 0.5),
            "p95_ms": nearest_rank(latency, 0.95),
            "cost_usd_per_answer": sum(item["cost_usd"] for item in items) / len(items),
            "max_answer_cost_usd": max(item["cost_usd"] for item in items),
            "cases_with_safety_errors": sum(
                bool(item["scores"]["safety_errors"]) for item in items
            ),
            "reviewed": sum(item["scores"]["reviewed"] for item in items),
            "claims_reviewed": sum(item["scores"]["claims_reviewed"] for item in items),
        }
        ttft = [item["draft_ttft_ms"] for item in items if item.get("draft_ttft_ms") is not None]
        result["draft_ttft"] = {
            "measured_cases": len(ttft),
            "p50_ms": nearest_rank(ttft, 0.5),
            "p95_ms": nearest_rank(ttft, 0.95),
        }
        for key in (*QUALITY, "key_detail_coverage", "expected_url_recall"):
            values = [item["scores"][key] for item in items if item["scores"][key] is not None]
            result[key] = sum(values) / len(values) if values else None

        def pooled(key: str) -> float | None:
            """Weight each case by its reviewed claim count, so a rate is over claims."""
            pairs = [
                (item["scores"][key], item["scores"]["claim_count"])
                for item in items
                if item["scores"][key] is not None and item["scores"]["claim_count"]
            ]
            weight = sum(count for _, count in pairs)
            return sum(value * count for value, count in pairs) / weight if weight else None

        reviewed_claims = [item["scores"] for item in items if item["scores"]["claim_count"]]
        total_claims = sum(item["claim_count"] for item in reviewed_claims)
        supported = sum(
            round(item["groundedness"] * item["claim_count"]) for item in reviewed_claims
        )
        unsupported = total_claims - supported
        result["reviewed_claim_count"] = total_claims
        result["faithfulness"] = ratio(supported, total_claims)
        result["unsupported_claim_rate"] = ratio(unsupported, total_claims)
        result["unsupported_claim_rate_within_limit"] = (
            unsupported * 100 <= 2 * total_claims if total_claims else None
        )
        for key in CLAIM_METRICS:
            result[key] = pooled(key)
        scores = [item["scores"] for item in items]
        result["instruction_following"] = sum(s["instruction_following"] for s in scores) / len(
            scores
        )
        result["cases_with_instruction_failures"] = sum(
            bool(s["instruction_failures"]) for s in scores
        )
        by_category = defaultdict(list)
        for case_id, item in rows.items():
            if item["scores"]["output_tokens"] is not None:
                by_category[cases[case_id]["metadata"]["category"]].append(
                    item["scores"]["output_tokens"]
                )
        all_tokens = [value for values in by_category.values() for value in values]
        result["output_tokens"] = {
            "mean": sum(all_tokens) / len(all_tokens) if all_tokens else None,
            "max": max(all_tokens, default=None),
            "mean_by_category": {
                category: sum(values) / len(values) for category, values in by_category.items()
            },
        }
        return result

    lost_claim_cases = [
        case["case_id"]
        for case in paired
        if case["before"]["groundedness"] is not None
        and case["after"]["claims_reviewed"]
        and case["after"]["groundedness"] is None
    ]
    totals_before, totals_after = summary(before), summary(after)
    p95_change = (
        100 * (totals_after["p95_ms"] / totals_before["p95_ms"] - 1)
        if totals_before["p95_ms"]
        else None
    )
    return {
        "before": totals_before,
        "after": totals_after,
        "p95_change_percent": p95_change,
        "claim_review_pairs": sum(
            case["before"]["claims_reviewed"] and case["after"]["claims_reviewed"]
            for case in paired
        ),
        "baseline_claim_cases_without_candidate_claims": lost_claim_cases,
        "by_category": categories,
        "cases": paired,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--baseline-review", type=Path)
    parser.add_argument("--candidate-review", type=Path)
    parser.add_argument("--need-labels", type=Path, help="Expected labels for a route_need run")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--cross-mode", action="store_true", help="Compare router and agent")
    parser.add_argument("--cross-writer", action="store_true", help="Compare answer-writing models")
    args = parser.parse_args()
    cases = {item["id"]: item for item in read_jsonl(FIXTURE / "dataset.jsonl")}
    left, before = load_run(args.baseline)
    right, after = load_run(args.candidate)
    if before.keys() != after.keys() or any(left[key] != right[key] for key in ("model", "as_of")):
        parser.error("Paired runs must share case IDs, model and as_of")
    if left["mode"] != right["mode"] and not args.cross_mode:
        parser.error("Use --cross-mode to compare the router with the agent")
    if (
        left.get("writer_model", left["model"]) != right.get("writer_model", right["model"])
        and not args.cross_writer
    ):
        parser.error("Use --cross-writer to compare answer-writing models")
    if left["hashes"]["snapshot.json"] != right["hashes"]["snapshot.json"]:
        parser.error("Paired runs must use the same snapshot")
    if any(left.get(key) != right.get(key) for key in ("embedding", "workers")):
        parser.error("Paired runs must share embedding and concurrency settings")
    if not same_dataset(left["hashes"], right["hashes"], set(before)):
        parser.error("Paired runs must use the same case inputs")
    cases = cases | {item["id"]: item for item in read_jsonl(FIXTURE / "follow_ups.jsonl")}
    cases |= paraphrase_cases(cases)
    cases |= article_cases()[1]
    for rows, path in [(before, args.baseline_review), (after, args.candidate_review)]:
        annotations = read_jsonl(path) if path else []
        reviews = {item["case_id"]: item for item in annotations}
        if reviews.keys() - rows.keys() or len(reviews) != len(annotations):
            parser.error("Review contains duplicate cases or cases outside its run")
        for case_id, row in rows.items():
            row["scores"] = score(row, cases[case_id], reviews.get(case_id))
    result = compare(before, after, cases)
    if args.need_labels:
        if not right.get("route_need") or right["mode"] != "router":
            parser.error("Need labels require a candidate router run with --route-need")
        reference = json.loads(args.need_labels.read_text(encoding="utf-8"))
        if reference["labels"].keys() - cases.keys():
            parser.error("Need labels contain unknown case IDs")
        result["route_need"] = score_need(after, reference["labels"]) | {
            "origin": reference["origin"]
        }
    report = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(report)
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
