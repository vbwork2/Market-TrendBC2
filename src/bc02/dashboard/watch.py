"""Present private saved answers and aggregate operational counts."""

from collections.abc import Callable
from typing import Any

import streamlit as st
from sqlalchemy import Engine

from bc02.assistant.watch import checked_runs, pending, restore_context, unwatch, waiting_counts
from bc02.config import Configuration
from bc02.dashboard.chat import hand_off, render_sources
from bc02.dashboard.profile import current_user
from bc02.delivery.excel import NOTICE
from bc02.pipeline.entities import latest_suggestions, load_entities
from bc02.pipeline.insights import FACT_KINDS
from bc02.pipeline.topic_profiles import Row, story_version


def follow_up(context: dict[str, Any], question: str, navigate: Callable[[str], None]) -> None:
    hand_off(restore_context(context), question)
    navigate("Hỏi đáp")


def render_watches(
    engine: Engine,
    rows: list[Row],
    navigate: Callable[[str], None],
) -> None:
    user = current_user()
    items = pending(engine, user)
    with st.container(key="section-watched-questions", border=True):
        st.subheader("Câu hỏi của bạn")
        if not items:
            st.caption("Theo dõi câu hỏi trong Hỏi đáp để nhận cập nhật tại đây.")
            return
        versions: dict[tuple[str, ...], Row] = {story_version(row): row for row in rows}
        for item in items:
            with st.container(key=f"watch-item-{item.id}"):
                st.text(item.question)
                answer = item.answer if item.status == "answered" else None
                if not answer:
                    weeks = item.context.get("checked_weeks", checked_runs(item))
                    st.caption(f"Đang chờ · Đã kiểm tra {len(weeks)} kỳ")
                with st.container(horizontal=True, horizontal_alignment="right"):
                    if answer:
                        with st.popover(
                            "Xem câu trả lời", type="primary", key=f"watch-answer-{item.id}"
                        ):
                            answer_text = answer["text"]
                            st.markdown(answer_text)
                            render_sources(answer.get("sources", []), versions)
                            if NOTICE not in answer_text:
                                st.caption(NOTICE)
                        st.button(
                            "Hỏi tiếp",
                            key=f"watch-follow-{item.id}",
                            on_click=follow_up,
                            args=(item.context, item.question, navigate),
                        )
                    st.button(
                        "Bỏ theo dõi",
                        key=f"watch-remove-{item.id}",
                        on_click=unwatch,
                        args=(engine, user, item.id),
                    )


def render_market_operations(engine: Engine, config: Configuration) -> None:
    names = {pack.domain_id: pack.name for pack in config.domains}
    if config.pipeline.dashboard.personal_assistant:
        with st.container(key="section-watch-counts", border=True):
            st.subheader("Câu hỏi chờ")
            counts = waiting_counts(engine)
            if counts:
                st.dataframe(
                    [
                        {
                            "Scope": names.get(item["scope"], "Chưa xác định"),
                            "Quốc gia": item["country"] or "Chưa xác định",
                            "Loại số liệu": FACT_KINDS.get(item["kind"], "Chưa xác định"),
                            "Số câu": item["count"],
                        }
                        for item in counts
                    ],
                    hide_index=True,
                )
            else:
                st.caption("Chưa có câu hỏi đang chờ.")
    entities = load_entities(config)
    if not entities.entities:
        return
    with st.container(key="section-entity-suggestions", border=True):
        st.subheader("Gợi ý thực thể")
        suggestions = [
            item
            for item in latest_suggestions(engine)
            if not entities.canonical(item["name"], item["country"])
            and not entities.is_excluded(item["name"])
        ]
        names = {entity.id: entity.name for entity in entities.entities}
        if suggestions:
            st.dataframe(
                [
                    {
                        "Tên": item["name"],
                        "Quốc gia": item["country"],
                        "Số tin": item["stories"],
                        "Loại số liệu": ", ".join(
                            FACT_KINDS.get(kind, kind) for kind in item["kinds"]
                        ),
                        "Gợi ý alias": names.get(item["alias_id"], ""),
                        "Tin ví dụ 1": item["example_urls"][0],
                        "Tin ví dụ 2": item["example_urls"][1],
                    }
                    for item in suggestions
                ],
                hide_index=True,
                column_config={
                    label: st.column_config.LinkColumn(label, display_text="Mở nguồn")
                    for label in ("Tin ví dụ 1", "Tin ví dụ 2")
                },
            )
        else:
            st.caption("Chưa có ứng viên từ kỳ đã xuất bản.")
