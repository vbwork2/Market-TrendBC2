"""Replay saved chatbot answers through the current presentation rules, without model calls.

A saved run keeps the final text and sources, not the draft. Each saved paragraph is treated
as one sentence block, and paragraphs of code readouts stay separate, so paragraph counts are
an approximation of the live renderer. Citation marks and figures are checked exactly.
"""

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from bc02.chat import render
from bc02.config import load_config

MARK = re.compile(r"\[(\d+)\]")
FIGURE = re.compile(r"\d+")


def subjects(line: str, sources: dict[int, dict[str, Any]]) -> frozenset[str]:
    found: set[str] = set()
    for number in map(int, MARK.findall(line)):
        source = sources.get(number, {})
        stories = [source.get("story"), *source.get("related_stories", [])]
        keys = {str(story[1]) for story in stories if story}
        # Like compose(), a record naming several stories counts as its own subject.
        found |= keys if len(keys) == 1 else {f"source-{number}"}
    return frozenset(found)


def replay(record: dict[str, Any]) -> dict[str, Any]:
    names = {pack.domain_id: pack.name for pack in load_config().domains}
    before = record["answer"]
    sources = {source["n"]: source for source in record.get("sources", [])}
    lines = [line for line in before.split("\n\n") if line]
    model_written = "chat_answer" in record.get("stages", ())
    keys = [
        subjects(line, sources)
        if model_written and not line.startswith(("Chi tiết khác trong tin", "["))
        else frozenset()
        for line in lines
    ]
    after = render.local_dates(render.paragraphs(lines, keys))
    expected = render.local_dates(" ".join(lines))
    records = [source["text"] for source in sources.values() if source.get("kind") == "fact"]
    return {
        "case_id": record["case_id"],
        "model_written": model_written,
        "paragraphs_before": len(lines),
        "paragraphs_after": len([line for line in after.split("\n\n") if line]),
        "same_words_in_order": " ".join(after.split()) == " ".join(expected.split()),
        "same_citations": MARK.findall(before) == MARK.findall(after),
        "same_figures": Counter(FIGURE.findall(before)) == Counter(FIGURE.findall(after)),
        "iso_dates_before": len(render.ISO_DATE.findall(before)),
        "iso_dates_after": len(render.ISO_DATE.findall(after)),
        "raw_records_before": sum(text.lstrip().startswith("{") for text in records),
        "raw_records_after": sum(
            render.readable_record(text, names).lstrip().startswith("{") for text in records
        ),
        "before": before,
        "after": after,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    records = [json.loads(line) for line in args.run.read_text(encoding="utf-8").splitlines()]
    cases = [replay(record) for record in records if "case_id" in record]
    counted = (
        "paragraphs_before",
        "paragraphs_after",
        "iso_dates_before",
        "iso_dates_after",
        "raw_records_before",
        "raw_records_after",
    )
    summary = {
        "source_run": str(args.run),
        "cases": len(cases),
        "changed_layout": sum(
            case["paragraphs_before"] != case["paragraphs_after"] for case in cases
        ),
        "same_citations": sum(case["same_citations"] for case in cases),
        "same_words_in_order": sum(case["same_words_in_order"] for case in cases),
        # A rewritten ISO date reorders its digits but keeps each digit group.
        "same_figures": sum(case["same_figures"] for case in cases),
        **{key: sum(case[key] for case in cases) for key in counted},
    }
    args.output.write_text(
        json.dumps({"summary": summary, "cases": cases}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
