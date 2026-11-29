"""Facts shown per answer: how many verified facts of the cited stories the reader sees.

Deterministic and offline; no model calls. A fact counts as shown when every number in its
value appears in the answer, or, for a value without numbers, when most of its words do. Lines
built from metadata (publication date and source count), gap notes and fallback lists are left
out, and only answers with status ok are scored. Code-copied same-story sentences stay in: the
metric measures what the reader gets, whoever wrote it.

Usage:
  python scripts/score_fact_coverage.py golden data/run-a.jsonl data/run-b.jsonl
  python scripts/score_fact_coverage.py live data/live-a.jsonl data/live-b.jsonl
"""

import json
import re
import sys
from pathlib import Path
from typing import Any

from bc02.pipeline.insights import MISSING, plain

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
WORD = re.compile(r"\w+")
CITATION = re.compile(r"\[\d+\]")
# Lines that code builds from metadata or notes; they carry no fact of the story.
CODE_LINE = re.compile(
    r"^(?:Tin đăng ngày [^.]*\.|Có \d+ nguồn độc lập đưa tin\.)|^\[Chưa có thông tin\]|^- "
)


def digits(text: str) -> set[str]:
    return {re.sub(r"[.,]", "", value) for value in NUMBER.findall(text)}


def reader_text(answer: str) -> str:
    """The answer without citation marks and the lines code builds from metadata."""
    kept = [
        CITATION.sub("", line).strip()
        for line in answer.split("\n\n")
        if line.strip() and not CODE_LINE.match(line.strip())
    ]
    return " ".join(kept)


def shown(fact: dict[str, Any], text: str) -> bool:
    value = str(fact.get("value", ""))
    if not value or value == MISSING:
        return False
    numbers = digits(value)
    if numbers:
        return numbers <= digits(text)
    words = [word for word in WORD.findall(plain(value)) if len(word) > 2]
    said = set(WORD.findall(plain(text)))
    return bool(words) and sum(word in said for word in words) / len(words) >= 0.6


def answer_coverage(answer: str, facts: list[dict[str, Any]]) -> tuple[int, int]:
    """(facts shown, distinct facts of the cited stories)."""
    distinct = {(plain(str(f.get("entity", ""))), str(f.get("value", ""))): f for f in facts}
    usable = [fact for fact in distinct.values() if fact.get("value") not in ("", MISSING)]
    text = reader_text(answer)
    return sum(shown(fact, text) for fact in usable), len(usable)


def cited_numbers(answer: str) -> set[int]:
    return {int(number) for number in re.findall(r"\[(\d+)\]", answer)}


def golden_stories() -> dict[tuple[str, str, str], dict[str, Any]]:
    """Published rows of the synthetic golden snapshot, keyed by story version."""
    sys.path.insert(0, str(Path("tests").resolve()))
    from chat_golden_fixture import SNAPSHOT, snapshot_row

    rows = map(snapshot_row, SNAPSHOT["stories"])
    return {(row["domain_id"], row["story_id"], row["run_id"]): row for row in rows}


def golden_facts(row: dict[str, Any], stories: dict) -> list[dict[str, Any]]:
    cited = cited_numbers(row["answer"])
    return [
        fact
        for source in row["sources"]
        if source["n"] in cited and source.get("story")
        for fact in stories.get(tuple(source["story"]), {}).get("facts", [])
    ]


def live_facts(row: dict[str, Any]) -> list[dict[str, Any]]:
    cited = {str(number) for number in cited_numbers(row["answer"])}
    return [
        fact
        for number, records in row.get("source_evidence", {}).items()
        if str(number) in cited
        for record in records
        for fact in record.get("facts", [])
    ]


def summarize(path: Path, suite: str) -> dict[str, Any]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    stories = golden_stories() if suite == "golden" else {}
    scored = {}
    for row in rows:
        if not row.get("case_id") or row.get("status") != "ok":
            continue
        facts = golden_facts(row, stories) if suite == "golden" else live_facts(row)
        covered, total = answer_coverage(row["answer"], facts)
        if total:
            scored[row["case_id"]] = (covered, total)
    ratios = [covered / total for covered, total in scored.values()]
    return {
        "answers": len(scored),
        "facts_shown": sum(covered for covered, _ in scored.values()),
        "facts_available": sum(total for _, total in scored.values()),
        "mean_share": round(sum(ratios) / len(ratios), 3) if ratios else None,
        "cases": {key: f"{c}/{t}" for key, (c, t) in sorted(scored.items())},
    }


def main() -> None:
    suite, *paths = sys.argv[1:]
    if suite not in {"golden", "live"} or not paths:
        raise SystemExit(__doc__)
    for path in paths:
        print(path, json.dumps(summarize(Path(path), suite), ensure_ascii=False))


if __name__ == "__main__":
    main()
