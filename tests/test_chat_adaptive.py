"""chatbot.adaptive: length rules, cross-source insight and the router's `need` (TODO 7.5 B)."""

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_chat import say
from test_chat_agent import ScriptedAgent
from test_chat_golden import ask_golden, corpus  # noqa: F401

from bc02.chat.assistant import (
    ADAPTIVE_RULES,
    INSIGHT_VERIFY_RULE,
    NEED_RULES,
    NeedRoute,
    Route,
    answer_version,
)
from bc02.chat.plan import PlannedNeedRoute, PlannedRoute
from bc02.config import ChatAdaptiveSettings, load_config
from bc02.db.models import ChatMessage

QUESTION = "Thị trường chăm sóc sau sinh tại Nhật Bản gần đây có điểm gì đáng chú ý?"
ROUTE = {"intent": "article"}


def prompts(engine, monkeypatch, corpus, **flags):  # noqa: F811
    # The brief layout also checks observations with the cross-source rule; keep it off
    # so these tests measure the adaptive flag alone.
    flags.setdefault("brief_layout", False)
    route = ROUTE | ({"need": "lookup"} if flags.get("route_need") else {})
    model = ScriptedAgent([], route=route, answers=[say("Giá trong kỳ.")])
    with Session(engine) as session:
        before = set(session.scalars(select(ChatMessage.id)))
    ask_golden(engine, monkeypatch, corpus, model, QUESTION, **flags)
    with Session(engine) as session:
        (log,) = session.scalars(select(ChatMessage).where(ChatMessage.id.not_in(before)))
    stages = {}
    for stage, prompt in model.calls:
        stages.setdefault(stage, prompt)
    assert log.payload["status"] != "provider_error", log.payload
    return stages, log.payload


def test_adaptive_settings_default_to_off_and_keep_the_version():
    chat = load_config().pipeline.chatbot
    chat.companion.brief_layout = False
    assert chat.adaptive == ChatAdaptiveSettings()
    assert not chat.adaptive.enabled and not chat.adaptive.route_need
    base = answer_version(chat)
    assert "adaptive" not in base and "need" not in base
    chat = chat.model_copy(deep=True)
    chat.adaptive.enabled = chat.adaptive.route_need = True
    assert answer_version(chat) == f"{base}+adaptive-v3+need-v1"


@pytest.mark.parametrize("agent_enabled", [False, True], ids=["router", "agent"])
def test_adaptive_rules_reach_the_writer_and_the_verifier_only_when_enabled(
    engine,
    monkeypatch,
    corpus,  # noqa: F811
    agent_enabled,
):
    off, off_log = prompts(engine, monkeypatch, corpus, agent_enabled=agent_enabled)
    assert "chat_answer" in off, off_log
    on, _ = prompts(engine, monkeypatch, corpus, agent_enabled=agent_enabled, adaptive_enabled=True)
    assert ADAPTIVE_RULES not in off["chat_answer"]
    assert INSIGHT_VERIFY_RULE not in off["chat_verification"]
    assert ADAPTIVE_RULES in on["chat_answer"]
    assert INSIGHT_VERIFY_RULE in on["chat_verification"]
    # The flag only adds the adaptive rules to the prompts.
    assert on["chat_answer"].replace(ADAPTIVE_RULES, "") == off["chat_answer"]
    assert on["chat_verification"].replace(INSIGHT_VERIFY_RULE, "") == off["chat_verification"]


def test_adaptive_rules_keep_the_limits_that_protect_facts_and_policy():
    # A fact question keeps its conditions, so it has no fixed sentence cap.
    assert "conditions needed to read them" in ADAPTIVE_RULES
    assert "in as few cited sentences as that takes" in ADAPTIVE_RULES
    assert "staff qualifications in a dedicated cited sentence" in ADAPTIVE_RULES
    assert "list that concrete detail in missing_parts" in INSIGHT_VERIFY_RULE
    # Follow-ups are buttons built by the dashboard from cited data, never model text.
    assert "never write suggestions or invitations to ask more" in ADAPTIVE_RULES
    assert "Do not infer causes, forecasts or advice" in ADAPTIVE_RULES
    # A recommendation is still a strategy problem and an unsupported cause stays unsupported.
    assert "use strategy for a recommendation" in INSIGHT_VERIFY_RULE


def test_router_asks_for_need_and_logs_it_only_when_enabled(
    engine,
    monkeypatch,
    corpus,  # noqa: F811
):
    off, off_log = prompts(engine, monkeypatch, corpus, agent_enabled=False)
    on, on_log = prompts(engine, monkeypatch, corpus, agent_enabled=False, route_need=True)
    assert NEED_RULES not in off["chat_route"] and "need" not in off_log
    assert NEED_RULES in on["chat_route"]
    assert on_log["need"] == "lookup"
    # Asking for the need adds no other rule to the router prompt.
    assert on["chat_route"].replace(NEED_RULES, "") == off["chat_route"]


def test_need_schema_is_optional_for_old_routes_and_required_when_asked_for():
    fields = {
        "intent": "article",
        "domain_ids": [],
        "weeks": [],
        "countries": [],
        "search_query": "q",
        "remember": [],
    }
    assert Route.model_validate(fields).intent == "article"
    with pytest.raises(ValueError, match="need"):
        NeedRoute.model_validate(fields)
    with pytest.raises(ValueError, match="need"):
        PlannedNeedRoute.model_validate(fields | {"parts": []})
    with pytest.raises(ValueError, match="need"):
        NeedRoute.model_validate(fields | {"need": "advice"})
    assert NeedRoute.model_validate(fields | {"need": "trend"}).need == "trend"
    # The planned variant keeps the planned route's behaviour for isinstance checks.
    planned = PlannedNeedRoute.model_validate(fields | {"parts": [], "need": "compare"})
    assert isinstance(planned, PlannedRoute) and isinstance(planned, Route)
