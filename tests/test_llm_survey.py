"""AI proxy survey: bounded calls, complete answers only, and the shared Bradley-Terry fit."""

import json
import re

import httpx
from test_openai import openai_env as openai_env

from bc02.adapters.openai import OpenAIClient
from bc02.config import load_config
from bc02.pipeline.llm_survey import run, write_outputs
from bc02.pipeline.preference_survey import design, features, fit

TRUE = [0.5, 0.3, 0.2, -0.25]


def handler_for(config, drop_task: int | None = None):
    """Fake Responses API: answers from a known utility, parsed only from the prompt's version."""
    tasks = design(config.pipeline.ranking_survey)
    calls: list[dict] = []

    def handle(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        calls.append(payload)
        assert payload["tools"] == [] and payload["store"] is False
        version = int(re.search(r"Version: (\d+)", payload["input"]).group(1))
        answers = []
        for task in (t for t in tasks if t["version"] == version):
            if task["task_id"] == drop_task:
                continue
            diff = sum(
                w * (a - b)
                for w, a, b in zip(
                    TRUE, features(task["A"], 7, 3), features(task["B"], 7, 3), strict=True
                )
            )
            answers.append({"task_id": task["task_id"], "choice": "A" if diff > 0 else "B"})
        body = {
            "status": "completed",
            "model": "test-model",
            "usage": {"input_tokens": 800, "output_tokens": 200},
            "output": [
                {
                    "type": "message",
                    "content": [
                        {
                            "type": "output_text",
                            "text": json.dumps(
                                {"answers": answers, "rationale": "Ưu tiên liên quan"}
                            ),
                        }
                    ],
                }
            ],
        }
        return httpx.Response(200, json=body)

    return handle, calls


def client(config, handler):
    return OpenAIClient(config.pipeline.llm, httpx.Client(transport=httpx.MockTransport(handler)))


def test_every_persona_answers_every_version_and_fit_recovers_order(openai_env, tmp_path) -> None:
    config = load_config()
    settings = config.pipeline.ranking_survey
    settings.bootstrap_samples = 10
    handler, calls = handler_for(config)
    tasks, responses, audit = run(client(config, handler), config)
    respondents = len(settings.llm_personas) * settings.versions
    assert len(calls) == respondents and len(audit) == respondents
    per_version = settings.tasks_per_version + settings.repeated_tasks
    assert len(responses) == respondents * per_version
    assert all(call["max_output_tokens"] == settings.llm_max_output_tokens for call in calls)
    assert settings.llm_personas[0] in calls[0]["input"]
    weights = fit(tasks, responses, config)["linear_model"]["normalized_weights"]
    assert weights is not None
    assert weights["relevance"] > weights["freshness"] > weights["sources"]
    assert weights["unreliable_penalty"] > 0
    directory = write_outputs(tmp_path, responses, audit, {"ok": True}, {"model": "test-model"})
    assert json.loads((directory / "fit.json").read_text(encoding="utf-8"))["label_origin"] == (
        "llm_proxy"
    )


def test_incomplete_answers_are_skipped_and_logged(openai_env) -> None:
    config = load_config()
    handler, _ = handler_for(config, drop_task=3)
    _, responses, audit = run(client(config, handler), config)
    assert responses == []
    assert all(entry["error"].startswith("Answers do not cover") for entry in audit)


def test_budget_stops_the_survey_without_raising(openai_env) -> None:
    config = load_config()
    config.pipeline.llm.max_calls_per_run = 2
    handler, calls = handler_for(config)
    _, responses, audit = run(client(config, handler), config)
    assert len(calls) == 2 and len({item["respondent"] for item in responses}) == 2
    assert "budget exhausted" in audit[-1]["error"] and len(audit) == 3
