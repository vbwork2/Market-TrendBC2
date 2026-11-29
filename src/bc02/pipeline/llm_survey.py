"""AI proxy respondents for the E5 ranking survey when no business user can answer.

Each persona answers every survey version in one call; the existing Bradley-Terry fit then
estimates weights from those choices. This follows "silicon sample" research (Argyle et al.,
Political Analysis 2023) and LLM conjoint studies (Brand, Israeli & Ngwe, HBS 2023). The
result is a provisional AI-labelled estimate, never evidence of human preference, and it
never changes runtime ranking weights.
"""

import csv
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from bc02.config import Configuration, StrictModel, load_config
from bc02.environment import load_environment
from bc02.pipeline.preference_survey import design, fit, label


class Answer(StrictModel):
    task_id: int
    choice: Literal["A", "B"]


class SurveyAnswers(StrictModel):
    answers: list[Answer]
    rationale: str


def survey_prompt(persona: str, version: int, tasks: list[dict[str, Any]]) -> str:
    lines = [
        f"Câu {task['task_id']}: A = {label(task['A'])} | B = {label(task['B'])}" for task in tasks
    ]
    return (
        "You answer a survey as this member of a Vietnamese healthcare group's business "
        f"division: {persona}.\n"
        "Every week the division receives an Excel report of public news about the confinement "
        "care (ở cữ) and postpartum care market, in Vietnam and abroad. Each story has a "
        "Vietnamese AI summary and source links; the division uses it to follow new services, "
        "customer needs, products and market or policy changes.\n"
        "Each question shows two stories from the same week. Choose the story you want to see "
        "first in the report. Relevance 3/3 means new and worth reading, 2/3 useful detail, "
        "1/3 only touches the topic. Independent sources count different publishers after "
        "removing reposts. The flag marks suspected disguised advertising or folk tradition.\n"
        "There is no right answer; choose as this person would. Answer every question exactly "
        "once with its task_id. rationale is one short sentence about how you traded off the "
        f"attributes.\nVersion: {version}\n" + "\n".join(lines)
    )


def run(
    client: Any, config: Configuration
) -> tuple[dict[tuple[int, int], Any], list[dict[str, Any]], list[dict[str, Any]]]:
    """Ask every persona every version; incomplete or failed answers are skipped and logged."""
    settings = config.pipeline.ranking_survey
    tasks = {(task["version"], task["task_id"]): task for task in design(settings)}
    responses: list[dict[str, Any]] = []
    audit: list[dict[str, Any]] = []
    for number, persona in enumerate(settings.llm_personas, start=1):
        for version in range(1, settings.versions + 1):
            items = [task for key, task in tasks.items() if key[0] == version]
            code = f"L{number:02d}V{version}"
            entry: dict[str, Any] = {"respondent": code, "persona": persona, "version": version}
            audit.append(entry)
            try:
                result = SurveyAnswers.model_validate(
                    client.request(
                        survey_prompt(persona, version, items),
                        SurveyAnswers,
                        "survey",
                        max_output_tokens=settings.llm_max_output_tokens,
                    )
                )
            except ValueError as exc:
                entry["error"] = str(exc)
                if "budget exhausted" in str(exc):
                    return tasks, responses, audit
                continue
            if sorted(answer.task_id for answer in result.answers) != sorted(
                task["task_id"] for task in items
            ):
                entry["error"] = "Answers do not cover every task exactly once"
                continue
            entry["rationale"] = result.rationale
            responses.extend(
                {"respondent": code, "key": (version, answer.task_id), "choice": answer.choice}
                for answer in result.answers
            )
    return tasks, responses, audit


def write_outputs(
    directory: Path,
    responses: list[dict[str, Any]],
    audit: list[dict[str, Any]],
    report: dict[str, Any] | None,
    meta: dict[str, Any],
) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "responses.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["respondent", "version", "task_id", "choice"])
        for item in responses:
            writer.writerow([item["respondent"], *item["key"], item["choice"]])
    (directory / "audit.json").write_text(
        json.dumps({**meta, "respondents": audit}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if report is not None:
        (directory / "fit.json").write_text(
            json.dumps(
                {"label_origin": "llm_proxy", **meta, **report}, ensure_ascii=False, indent=2
            ),
            encoding="utf-8",
        )
    return directory


def main() -> None:
    load_environment()
    if os.getenv("LLM_PROVIDER") != "openai":
        raise SystemExit("Set LLM_PROVIDER=openai; the AI proxy survey never uses a fake client")
    from bc02.adapters.openai import OpenAIClient

    config = load_config()
    settings = config.pipeline.ranking_survey
    client = OpenAIClient(
        config.pipeline.llm.model_copy(
            update={
                "max_calls_per_run": len(settings.llm_personas) * settings.versions,
                "max_cost_usd_per_run": settings.llm_max_cost_usd,
                "prompt_version": settings.llm_prompt_version,
            }
        )
    )
    tasks, responses, audit = run(client, config)
    report = fit(tasks, responses, config) if responses else None
    meta = {
        "model": client.model,
        "prompt_version": settings.llm_prompt_version,
        "cost_usd": client.cost,
        "calls": client.calls,
        "note": "AI proxy labels; not human preference evidence and not approved weights (D3).",
    }
    directory = settings.output_dir / f"llm_{datetime.now(UTC):%Y%m%d_%H%M%S}"
    write_outputs(directory, responses, audit, report, meta)
    print(json.dumps({"output": str(directory.resolve()), "cost_usd": client.cost}))


if __name__ == "__main__":
    main()
