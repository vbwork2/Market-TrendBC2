"""A5 uses editable filters and keeps the manual brief alongside prepared evidence."""

from datetime import date

from streamlit.testing.v1 import AppTest
from test_entities import KOREAN, SEOUL_ID, VIETNAMESE
from test_insights import PRICE, step
from test_signals import NEW, OLD, POLICY, report_row

from bc02.assistant.prep import Filters, Section, parse_goal, prep_sections
from bc02.config import load_config
from bc02.dashboard.briefs import markdown_brief
from bc02.db.models import TopicSummary, WatchedQuestion
from bc02.delivery.excel import NOTICE
from bc02.pipeline.topic_profiles import story_version

GOAL = "Họp về ở cữ Hàn Quốc, giá và chính sách"


def sample_rows():
    return [
        report_row("old", OLD, facts=[PRICE | {"entity": KOREAN}], links=["https://a.example/old"]),
        report_row(
            "new",
            NEW,
            facts=[PRICE | {"entity": VIETNAMESE, "value": "3.800.000"}],
            links=["https://a.example/new"],
            published_date="2026-11-06",
            trail=[step("official", OLD), step("reporting", NEW)],
        ),
        report_row(
            "taiwan",
            NEW,
            country="Đài Loan",
            facts=[POLICY],
            links=["https://b.example/taiwan"],
        ),
    ]


def test_parse_goal_matches_scope_country_fact_kinds_entity_and_refusal():
    config = load_config()
    inferred = parse_goal(GOAL, config)
    assert inferred.domains == ("o_cu",) and inferred.countries == ("Hàn Quốc",)
    assert inferred.kinds == ("policy", "price")
    assert parse_goal(f"Giá tại {KOREAN}", config).entity_ids == (SEOUL_ID,)
    blocked = parse_goal("Nên đầu tư ở đâu?", config)
    assert blocked.refusal == "strategy"
    assert prep_sections(sample_rows(), blocked, config) == []


def test_sections_keep_filtered_facts_links_aliases_coverage_and_pending_count():
    config = load_config()
    filters = Filters(
        ("o_cu",),
        ("Hàn Quốc", "Đài Loan"),
        ("price",),
        entity_ids=(SEOUL_ID,),
        start=date(2026, 11, 1),
    )
    question = WatchedQuestion(
        status="waiting",
        context={"domains": ["o_cu"], "countries": ["Hàn Quốc"], "fact_kinds": ["price"]},
    )
    sections = {
        section.title: section.lines
        for section in prep_sections(
            sample_rows(),
            filters,
            config,
            watches=[question],
        )
    }
    assert any(
        "3.800.000 KRW" in line and "https://a.example/new" in line for line in sections["Số liệu"]
    )
    assert any("3.500.000 → 3.800.000" in line for line in sections["Thay đổi trong kỳ"])
    assert any("Đài Loan" in line for line in sections["Khoảng trống"])
    assert any("1 câu hỏi" in line for line in sections["Khoảng trống"])
    assert VIETNAMESE in sections["Thực thể liên quan"][0]
    assert "https://b.example/taiwan" not in str(sections)
    assert sections["Luồng tin chính"][0].endswith("(<https://a.example/new>)")


def test_verified_summary_requires_all_citations_to_be_in_the_filtered_snapshot():
    config = load_config()
    rows = sample_rows()
    scope, story, run = story_version(rows[1])
    summary = TopicSummary(
        topic_id="o_cu/gia_goi_dich_vu",
        domain_id=scope,
        run_id=run,
        status="verified",
        sentences=[
            {"text": "Câu đã kiểm chứng", "story_ids": [story]},
            {"text": "Câu thiếu nguồn trong phạm vi", "story_ids": [story, "taiwan"]},
        ],
    )
    result = prep_sections(rows, Filters(countries=("Hàn Quốc",)), config, summaries=[summary])
    assert result[0].lines == ("- Câu đã kiểm chứng · [Nguồn 1](<https://a.example/new>)",)


def test_prepared_markdown_is_utf8_and_manual_format_is_preserved():
    config = load_config()
    section = Section("Số liệu", ("- Giá 3.800.000 KRW · [Nguồn](<https://a.example/new>)",))
    draft = markdown_brief("Họp", [], config, prepared=[section])
    expected = "# Họp\n\n## Số liệu\n" + section.lines[0] + "\n\n" + NOTICE + "\n"
    assert draft.encode("utf-8") == expected.encode("utf-8")
    manual = [(sample_rows()[0], "Tin đã chọn")]
    assert markdown_brief("Họp", manual, config) == markdown_brief(
        "Họp", manual, config, prepared=[]
    )


def test_prep_ui_prefills_keeps_manual_items_and_blocks_strategy(engine):
    app = AppTest.from_string(
        "import streamlit as st\n"
        "from bc02.config import load_config\n"
        "from bc02.dashboard.briefs import render_draft\n"
        "from bc02.db.session import engine_for\n"
        "engine = engine_for(st.session_state.test_url)\n"
        "render_draft(st.session_state.rows, load_config(), engine)\n"
    )
    rows = sample_rows()
    manual = {story_version(row): "Đã chọn" for row in rows[:2]}
    app.session_state["rows"] = rows
    app.session_state["test_url"] = str(engine.url)
    app.session_state["chat_user"] = "fixture-owner"
    app.session_state["brief_items"] = manual.copy()
    app.run()
    assert not app.exception
    app.text_input(key="prep_goal").set_value(GOAL).run()
    assert app.multiselect(key="prep_scope").value == ["o_cu"]
    assert app.multiselect(key="prep_country").value == ["Hàn Quốc"]
    assert set(app.multiselect(key="prep_kind").value) == {"price", "policy"}
    app.button(key="prep-create").click().run()
    assert not app.exception
    assert app.session_state["brief_items"] == manual
    assert app.text_input(key="brief_title").value == GOAL
    app.text_input(key="prep_goal").set_value("Nên đầu tư ở đâu?").run()
    app.button(key="prep-create").click().run()
    assert app.warning and app.text_input(key="brief_title").value == GOAL
