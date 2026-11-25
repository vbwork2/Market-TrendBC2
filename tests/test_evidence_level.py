"""Code-assigned evidence levels and the display order of most-carried stories."""

from streamlit.testing.v1 import AppTest
from test_insights import step, story

from bc02.pipeline.insights import EvidenceLevel, evidence_level, evidence_text, hot_stories
from bc02.pipeline.topic_profiles import story_version

PERIOD = "2026-11-16T01:00:00+00:00"


def row(**extra):
    return story("s1", "r1", PERIOD, **extra)


def test_each_rule_gives_its_level_and_the_first_match_wins():
    community = [step("community", None), step("community", None, "b.example")]
    cases = [
        (row(flags=["unreliable_source", "Cần kiểm tra"], trail=[step("official", None)]), "E0"),
        (row(trail=community, links=[source["url"] for source in community]), "E0"),
        (row(trail=[step("official", None), step("research", None, "b.example")]), "E3"),
        (row(trail=[step("official", None), step("peer_reviewed", None, "b.example")]), "E3"),
        (row(trail=[step("peer_reviewed", None)]), "E4"),
        (row(trail=[step("research", None), step("reporting", None, "b.example")]), "E4"),
        (row(trail=[step("reporting", None)], independent_sources=2), "E2"),
        (row(trail=[step("reporting", None)], independent_sources=1), "E1"),
    ]
    assert [evidence_level(item).code for item, _ in cases] == [code for _, code in cases]


def test_check_flag_alone_keeps_the_source_level():
    # 'Cần kiểm tra' mostly marks missing units; it is shown separately, not as E0.
    flagged = row(flags=["Cần kiểm tra"], trail=[step("official", None)])
    assert evidence_level(flagged) == EvidenceLevel(
        "E3", "Chính thức", "Có nguồn từ cơ quan công quyền"
    )


def test_story_without_known_sources_is_one_source_with_the_reason():
    assert evidence_level(row()) == EvidenceLevel("E1", "Một nguồn", "Thiếu thông tin nguồn")
    assert evidence_text(row()) == "E1 Một nguồn (Thiếu thông tin nguồn)"


def test_a_missing_source_role_prevents_the_community_only_label():
    source = step("community", None)
    partial = row(trail=[source], links=[source["url"], "https://unknown.example/1"])
    assert evidence_level(partial).code == "E1"


def test_chat_citations_show_evidence_from_the_exact_snapshot():
    official = row(trail=[step("official", None)])
    later = official | {"run_id": "r2", "trail": [step("research", None)]}
    versions = {story_version(item): item for item in [official, later]}
    citation = {
        "n": 1,
        "kind": "story",
        "title": official["title"],
        "url": official["links"][0],
        "story": list(story_version(official)),
    }
    app = AppTest.from_string(
        "import streamlit as st\n"
        "from bc02.dashboard.chat import render_sources\n"
        "render_sources(st.session_state.citations, st.session_state.versions)\n",
    )
    app.session_state["citations"] = [citation]
    app.session_state["versions"] = versions
    app.run()
    assert not app.exception
    # The badge must come from snapshot r1 (official), not the later r2 (research).
    assert [item.value for item in app.caption] == ["Bằng chứng E3 Chính thức"]


def test_hot_stories_rank_by_roles_then_sources_then_date_within_the_window():
    two_roles = [step("reporting", None), step("official", None, "b.example")]
    one_role = [step("reporting", None)]
    stories = [
        story("a", "r", PERIOD, published_date="2026-11-12", trail=two_roles),
        story("b", "r", PERIOD, published_date="2026-11-15", trail=one_role, independent_sources=3),
        story("c", "r", PERIOD, published_date="2026-11-13", trail=one_role, independent_sources=3),
        story("d", "r", PERIOD, published_date="2026-11-01", trail=two_roles),
        story("e", "r", PERIOD, published_date="2026-11-15", trail=two_roles, current=False),
        story("f", "r", PERIOD, published_date="[Chưa có thông tin]", trail=two_roles),
    ]
    assert [item["story_id"] for item in hot_stories(stories, 7, 5)] == ["a", "b", "c"]
    assert len(hot_stories(stories, 7, 2)) == 2
    assert hot_stories([], 7, 5) == []


def test_hot_window_uses_seven_calendar_days_in_the_report_timezone():
    cutoff = "2026-11-15T18:00:00+00:00"
    rows = [
        story("start", "r", cutoff, published_date="2026-11-10"),
        story("end", "r", cutoff, published_date="2026-11-16"),
        story("older", "r", cutoff, published_date="2026-11-09"),
    ]
    assert [item["story_id"] for item in hot_stories(rows, 7, 5, "Asia/Ho_Chi_Minh")] == [
        "end",
        "start",
    ]
