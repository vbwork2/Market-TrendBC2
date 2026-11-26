"""Score command routing and target resolution on labelled requests, without model calls."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from bc02.chat.commands import resolve
from bc02.chat.context import ChatContext
from bc02.chat.intents import detect
from bc02.config import load_config


def score(cases: list[dict[str, Any]], rows: list[dict[str, Any]]) -> dict[str, Any]:
    config = load_config()
    failures: list[dict[str, Any]] = []
    totals = {"intent": [0, 0], "target": [0, 0], "not_command": [0, 0], "command": [0, 0]}
    for case in cases:
        expected = case["expected"]
        intent = detect(case["question"])
        wanted = expected["intent"] if expected else None
        correct = intent == wanted
        totals["intent"][0] += correct
        totals["intent"][1] += 1
        group = "command" if expected else "not_command"
        totals[group][0] += correct
        totals[group][1] += 1
        got: list[str] = []
        if expected and "target" in expected:
            context = ChatContext(topic_id=case.get("focus_topic", ""))
            got = [item.target for item in resolve(case["question"], rows, config, context).targets]
            hit = correct and got == [expected["target"]]
            totals["target"][0] += hit
            totals["target"][1] += 1
            correct = hit
        if not correct:
            failures.append(
                {"id": case["id"], "expected": expected, "intent": intent, "targets": got}
            )
    return {
        "scores": {name: {"passed": ok, "total": total} for name, (ok, total) in totals.items()},
        "failures": failures,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(Path("tests").resolve()))
    from chat_golden_fixture import SNAPSHOT, snapshot_row

    rows = [snapshot_row(story) for story in SNAPSHOT["stories"] if story.get("state") != "held"]
    report: dict[str, Any] = {}
    for path in args.files:
        cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        for split in sorted({case.get("split", path.stem) for case in cases}):
            chosen = [case for case in cases if case.get("split", path.stem) == split]
            report[split] = score(chosen, rows)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
