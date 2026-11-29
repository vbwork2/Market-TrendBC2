"""One reader across capabilities: open an article, compare, track it, then ask for news."""

import json
from datetime import datetime
from pathlib import Path

import pytest
from chat_golden_fixture import SNAPSHOT, snapshot_row
from streamlit.testing.v1 import AppTest
from test_chat import ScriptedModel

from bc02.adapters.clients import FakeEmbeddingClient
from bc02.assistant import profile as interests
from bc02.chat import assistant, commands, store
from bc02.chat.article import OUTSIDE_LABEL
from bc02.chat.context import ChatContext
from bc02.config import load_config
from bc02.pipeline.topic_profiles import story_version

USER = "lan"
MODEL_CASES = Path(__file__).parent / "fixtures/assistant_golden/v1/model_cases.jsonl"


def cite_all(ids):
    return {
        "sentences": [{"text": "Nguồn nêu thông tin đã công bố.", "citations": [i]} for i in ids],
        "missing_information": False,
        "contradictions": [],
    }


@pytest.fixture
def world(engine, monkeypatch, tmp_path):
    rows = [snapshot_row(story) for story in SNAPSHOT["stories"] if story.get("state") != "held"]
    latest: dict[str, str] = {}
    for row in rows:
        latest[row["domain_id"]] = max(latest.get(row["domain_id"], ""), row["week"])
    for row in rows:
        row["current"] = row["week"] == latest[row["domain_id"]]
        row["flag_reasons"] = []
        row["snapshot_published_at"] = None
    monkeypatch.setattr(assistant, "published_rows", lambda *args, **kwargs: rows)
    monkeypatch.setattr(assistant, "with_trails", lambda engine, rows: rows)
    config = load_config()
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    config.pipeline.chatbot.story_context_sentences = 0
    interests.create(engine, USER)
    session = store.new_session(engine, USER)

    def ask(question, model, context=None, focus=()):
        return assistant.ask(
            engine,
            config,
            model,
            FakeEmbeddingClient(),
            USER,
            session,
            question,
            now=datetime.fromisoformat(SNAPSHOT["as_of"]),
            demo=True,
            context=context or ChatContext(),
            focus=focus,
        )

    article = next(
        row for row in rows if row["domain_id"] == "o_cu" and row["country"] == "Hàn Quốc"
    )
    opened = ChatContext(
        domains=(article["domain_id"],),
        countries=(article["country"],),
        snapshots=((article["domain_id"], article["run_id"]),),
        entity=story_version(article),
    )
    return engine, config, rows, ask, article, opened


def writer_prompt(model):
    return next(prompt for stage, prompt in model.calls if stage == "chat_answer")


def test_article_focus_off_keeps_the_previous_behaviour(world) -> None:
    *_, ask, article, opened = world
    model = ScriptedModel(answers=[cite_all])
    reply = ask("Nước khác có tin nào tương tự không?", model, opened)
    assert OUTSIDE_LABEL not in writer_prompt(model)
    assert "Its item is" not in writer_prompt(model)
    assert {tuple(s["story"]) for s in reply.sources if s.get("story")} == {story_version(article)}


def test_article_then_comparison_then_tracking_then_updates(world) -> None:
    engine, config, rows, ask, article, opened = world
    config.pipeline.chatbot.companion.article_focus = True

    first = ScriptedModel(answers=[cite_all])
    reply = ask("Điều gì đáng chú ý trong bài này?", first, opened)
    # The synthetic rows have no search index, which the status reports as before.
    assert reply.status == "index_pending" and "Its item is" in writer_prompt(first)
    assert OUTSIDE_LABEL not in writer_prompt(first)
    assert reply.context.entity == story_version(article)

    second = ScriptedModel(answers=[cite_all])
    reply = ask("Nước khác có tin nào tương tự không?", second, reply.context)
    assert OUTSIDE_LABEL in writer_prompt(second)
    outside = [source for source in reply.sources if source.get("outside_article")]
    inside = [source for source in reply.sources if not source.get("outside_article")]
    assert outside and [tuple(s["story"]) for s in inside] == [story_version(article)]
    countries = {
        row["country"] for row in rows if story_version(row) in {tuple(s["story"]) for s in outside}
    }
    assert article["country"] not in countries
    # The article stays selected for the next reference.
    assert reply.context.entity == story_version(article)

    third = ScriptedModel()
    proposal = ask(
        "Theo dõi cái này giúp tôi", third, reply.context, focus=[story_version(article)]
    )
    assert proposal.status == "command" and not third.calls
    assert proposal.actions or proposal.choices
    if proposal.choices:
        proposal = ask(proposal.choices[0], third, proposal.context)
    follow = next(action for action in proposal.actions if action.operation == "follow")
    saved, message = commands.apply(engine, config, USER, follow)
    assert saved, message

    updates = ask("Có gì mới ở những mục tôi theo dõi?", third, proposal.context)
    assert updates.intent == "track_updates" and not third.calls
    # The followed offer has no story in the displayed period, and the reply says so.
    assert not [
        row
        for row in rows
        if row["current"] and any(f["entity"] == follow.target for f in row["facts"])
    ]
    assert "chưa có tin mới hay thay đổi" in updates.text and not updates.sources


def test_chat_page_saves_only_when_the_action_button_is_pressed(engine, tmp_path) -> None:
    app = AppTest.from_string(
        "import streamlit as st\n"
        "from pathlib import Path\n"
        "from bc02.chat.commands import Action\n"
        "from bc02.config import load_config\n"
        "from bc02.dashboard.chat import action_buttons\n"
        "from bc02.db.session import engine_for\n"
        "config = load_config()\n"
        "config.pipeline.dashboard.topic_workspace_db = Path(st.session_state.follows)\n"
        "payload = st.session_state.setdefault('payload', {'actions': [Action('follow', 'topic',"
        " 'o_cu/gia_goi_dich_vu', 'Giá và gói dịch vụ')]})\n"
        "action_buttons(engine_for(st.session_state.url), config, 'lan', payload, 0)\n",
        default_timeout=30,
    )
    app.session_state["url"] = str(engine.url)
    app.session_state["follows"] = str(tmp_path / "follows.db")
    app.run()
    assert not app.exception and not app.success
    assert not (tmp_path / "follows.db").exists()
    assert app.button(key="chat-action-0-0").label == "Theo dõi chủ đề: Giá và gói dịch vụ"
    app.button(key="chat-action-0-0").click().run()
    assert not app.exception and app.success[0].value.startswith("Đã theo dõi")
    assert not app.button
    config = load_config()
    config.pipeline.dashboard.topic_workspace_db = tmp_path / "follows.db"
    follows = commands.reader_follows(engine, config, "lan")
    assert follows.read()[0] == {"o_cu/gia_goi_dich_vu"}


def test_model_cases_reference_published_articles_only() -> None:
    cases = [json.loads(line) for line in MODEL_CASES.read_text(encoding="utf-8").splitlines()]
    published = {
        f"{story['story_id']}@{story['week']}"
        for story in SNAPSHOT["stories"]
        if story.get("state") != "held"
    }
    assert len({case["id"] for case in cases}) == len(cases)
    for case in cases:
        assert case["turns"] and case["criteria"] and case["failures"]
        assert case["length"] in {"short", "medium", "long"}
        assert case["article"] is None or case["article"] in published, case["id"]
