"""Tổng quan nhanh: start page with this week's figures, new updates and most-carried stories.

Every block reads published snapshots and is computed by code. Counts describe the collected
sources, not the size of a market.
"""

from collections import Counter
from collections.abc import Callable

import streamlit as st
from sqlalchemy import Engine

from bc02.assistant.market_summary import MARKET_HEADING, market_for_rows, market_lines
from bc02.assistant.summaries import DROPPED_NOTE
from bc02.chat.context import ChatContext
from bc02.config import Configuration
from bc02.dashboard.briefs import select_item
from bc02.dashboard.charts import bar_chart
from bc02.dashboard.chat import hand_off
from bc02.dashboard.market import StoryActions, render_digest, render_signals
from bc02.dashboard.profile import reader_profile
from bc02.dashboard.theme import empty_state, metric_cards
from bc02.dashboard.topics import flags, open_topic, summary_links
from bc02.delivery.excel import NOTICE
from bc02.pipeline.entities import load_entities
from bc02.pipeline.insights import (
    MISSING,
    evidence_text,
    fact_changes,
    hot_stories,
    latest_new,
    latest_versions,
    new_fact_count,
    trail_of,
)
from bc02.pipeline.topic_profiles import Row, catalogue, story_version
from bc02.pipeline.trends import week_range

QUICK_PAGE = "Tổng quan nhanh"
COUNTRY_NOTE = (
    "Số tin phản ánh nguồn đã thu và đang lệch về Nhật Bản, Hàn Quốc. Không đại diện cho quy mô "
    "hay nhu cầu của thị trường."
)
HOT_NOTE = (
    "Tin của kỳ đang hiển thị, đăng trong {days} ngày trước mốc chốt kỳ, xếp theo số nhóm nguồn "
    "rồi số nguồn độc lập. Nhắc nhiều không có nghĩa là quan trọng hay có nhu cầu lớn."
)
Navigate = Callable[[str], None]


def ask_story(row: Row, navigate: Navigate) -> None:
    hand_off(
        ChatContext(
            domains=(row["domain_id"],),
            countries=(row["country"],),
            snapshots=((row["domain_id"], row["run_id"]),),
            entity=story_version(row),
        ),
        f'Tin "{row["title"]}" nói gì, nguồn nào đưa và có số liệu nào đã kiểm chứng?',
    )
    navigate("Hỏi đáp")


def render_hot(
    rows: list[Row], config: Configuration, actions: StoryActions, assistant: Engine | None
) -> None:
    settings = config.pipeline.dashboard
    names = {pack.domain_id: pack.name for pack in config.domains}
    st.subheader("Đang được nhắc nhiều")
    st.caption(HOT_NOTE.format(days=settings.hot_window_days))
    stories = hot_stories(
        rows, settings.hot_window_days, settings.hot_limit, config.pipeline.timezone
    )
    if not stories:
        st.info("Kỳ đang hiển thị chưa có tin có ngày đăng trong khoảng này.")
        return
    for index, row in enumerate(stories):
        roles = len({step["role"] for step in trail_of(row)})
        with st.container(key=f"hot-{index}", border=True):
            st.caption(
                f"{names.get(row['domain_id'], row['domain_id'])} · {row['country']} · "
                f"Đăng {row['published_date']} · {roles} nhóm nguồn · "
                f"{row.get('independent_sources', 0)} nguồn độc lập"
            )
            st.text(row["title"])
            st.text(row["summary"])
            st.caption(f"Mức bằng chứng: {evidence_text(row)}")
            if review := flags(row):
                st.caption(review)
            with st.container(horizontal=True):
                for number, url in enumerate(row["links"][:3], 1):
                    st.link_button(f"Mở nguồn {number}", url)
                actions(row, f"hot-{index}")
                if st.button("Thêm vào bản tổng hợp", key=f"hot-{index}-add"):
                    select_item(row, "Đang được nhắc nhiều", assistant)
                    st.success("Đã thêm vào bản nháp.")


def render_quick_overview(
    rows: list[Row],
    config: Configuration,
    navigate: Navigate,
    assistant: Engine | None = None,
    *,
    engine: Engine | None = None,
) -> None:
    st.info(NOTICE)
    current = latest_versions(row for row in rows if row["current"])
    topics = catalogue(config)

    def actions(row: Row, key: str) -> None:
        for code in row["topics"]:
            topic = topics.get(f"{row['domain_id']}/{code}")
            if topic:
                st.button(
                    f"Hồ sơ chủ đề · {topic.name}",
                    key=f"{key}-topic-{topic.id}",
                    on_click=open_topic,
                    args=(topic.id, navigate, None, assistant),
                )
        st.button(
            "Hỏi chatbot về mục này",
            key=f"{key}-ask",
            on_click=ask_story,
            args=(row, navigate),
        )

    if not current:
        empty_state("Chưa có kỳ xuất bản", "Trang này hiện số liệu sau khi một scope qua gate.")
    else:
        names = {pack.domain_id: pack.name for pack in config.domains}
        entities = load_entities(config)
        new = latest_new(rows)
        weeks = {row["week"] for row in current}
        st.caption(f"Kỳ mới nhất · tuần {week_range(max(weeks))}")
        if len(weeks) > 1:
            st.caption("Một số scope đang dùng kỳ đã xuất bản trước đó.")
        countries = Counter(row["country"] for row in current)
        with st.container(key="section-quick-figures", border=True):
            st.subheader("Số liệu tuần")
            metric_cards(
                [
                    ("Tin mới trong kỳ", len(new)),
                    ("Số liệu mới", new_fact_count(rows, current, entities)),
                    ("Số liệu thay đổi", len(fact_changes(rows, names, entities=entities))),
                    ("Quốc gia có tin", sum(country != MISSING for country in countries)),
                ]
            )
            bar_chart(countries, "Số tin", limit=8)
            st.caption(COUNTRY_NOTE)
    if assistant is not None:
        render_digest(
            rows,
            config,
            assistant,
            reader_profile(assistant),
            title="Từ lần trước bạn xem",
            actions=actions,
        )
    if current:
        render_signals(rows, config, assistant, actions=actions)
        render_hot(rows, config, actions, assistant)
    if current and engine is not None:
        summary = market_for_rows(engine, current, config)
        if summary and (sections := market_lines(summary, rows)):
            with st.container(key="section-market-summary", border=True):
                st.subheader(MARKET_HEADING)
                st.caption(f"Tuần {week_range(summary.week)}")
                for heading, lines in sections:
                    if lines:
                        st.markdown(f"**{heading}**")
                    for line in lines:
                        st.text(line["text"])
                        if line["links"]:
                            summary_links(line["links"])
                if dropped := summary.payload.get("dropped"):
                    st.caption(DROPPED_NOTE.format(count=dropped))
