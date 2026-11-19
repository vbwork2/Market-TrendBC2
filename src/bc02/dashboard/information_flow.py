"""Information flow of a topic: which source groups published, in which order, about what."""

from collections import Counter
from typing import Any

import streamlit as st

from bc02.config import Configuration
from bc02.dashboard.charts import bar_chart, stacked_weeks
from bc02.dashboard.hub import STREAM_LABELS
from bc02.pipeline.discourse import load_codebook
from bc02.pipeline.insights import (
    FACT_KINDS,
    aspect_weeks,
    first_sources,
    pathway,
    pathways,
    role_dimensions,
    role_weeks,
    spread,
    trail_of,
)
from bc02.pipeline.topic_profiles import Row, story_version

FLOW_NOTE = (
    "Thứ tự dựa trên ngày đăng của từng bài nguồn mà hệ thống ghi nhận. Bài đăng trước không "
    "chứng minh bài sau đã dẫn lại hoặc chịu ảnh hưởng. Số bài không đại diện cho mức quan tâm "
    "của thị trường."
)


def trail_table(row: Row, roles: dict[str, str]) -> list[dict[str, Any]]:
    return [
        {
            "Thứ tự": index,
            "Ngày đăng": (step["published_at"] or "")[:10] or "Chưa xác định",
            "Nhóm nguồn": roles.get(step["role"], step["role"]),
            "Nguồn": step["source"],
            "Trang": step["host"],
            "Ngôn ngữ": step["language"],
            "Kênh thu thập": STREAM_LABELS.get(step["stream"], step["stream"]),
            "Liên kết": step["url"],
        }
        for index, step in enumerate(trail_of(row), 1)
    ]


def render_trail(row: Row, roles: dict[str, str] | None = None) -> None:
    """Ordered source table for one story; empty when the trail was not loaded."""
    roles = roles or load_codebook().source_roles
    steps = trail_table(row, roles)
    if not steps:
        st.caption("Chưa có dữ liệu nguồn theo thứ tự cho tin này.")
        return
    facts = spread(row)
    days = f" trong {facts['days']} ngày" if facts["days"] else ""
    path = " → ".join(pathway(row, roles))
    st.caption(
        f"{len(steps)} bài từ {facts['hosts']} trang · ngôn ngữ {', '.join(facts['languages'])}"
        f"{days}" + (f" · {path}" if path else "")
    )
    st.dataframe(
        steps,
        hide_index=True,
        column_config={"Liên kết": st.column_config.LinkColumn("Liên kết", display_text="Mở")},
        key=f"trail-{story_version(row)}",
    )


def render_story_facts(row: Row) -> None:
    """Verified facts of one story; nothing when the snapshot holds none."""
    if not row.get("facts"):
        return
    st.caption("Số liệu đã kiểm chứng")
    st.dataframe(
        [
            {
                "Loại": FACT_KINDS.get(fact["kind"], fact["kind"]),
                "Thực thể": fact["entity"],
                "Giá trị": fact["value"],
                "Đơn vị": fact["unit"],
                "Thời điểm áp dụng": fact["as_of"],
            }
            for fact in row["facts"]
        ],
        hide_index=True,
        key=f"story-facts-{story_version(row)}",
    )


def render_flow(items: list[Row], config: Configuration, key: str) -> None:
    roles = load_codebook().source_roles
    st.caption(FLOW_NOTE)
    traced = [row for row in items if trail_of(row)]
    if not traced:
        st.info("Chưa có dữ liệu nguồn theo thứ tự cho các mốc tin trong khoảng đã chọn.")
        return
    multi_language = sum(len(spread(row)["languages"]) > 1 for row in traced)
    multi_role = sum(len(set(pathway(row, roles))) > 1 for row in traced)
    with st.container(horizontal=True):
        st.metric("Mốc tin có nguồn", len(traced), border=True)
        st.metric(
            "Trang nguồn khác nhau",
            len({step["host"] for row in traced for step in trail_of(row)}),
            border=True,
        )
        st.metric("Tin xuất hiện ở nhiều ngôn ngữ", multi_language, border=True)
        st.metric("Tin qua nhiều nhóm nguồn", multi_role, border=True)
    st.subheader("Nhóm nguồn đưa tin theo tuần")
    series, undated = role_weeks(traced, roles)
    stacked_weeks(series, "Nhóm nguồn", "Số tin")
    if undated:
        st.caption(f"{undated} mốc tin chưa xác định thời điểm, không đưa vào biểu đồ.")
    st.subheader("Nhóm nguồn đăng đầu tiên")
    bar_chart(dict(first_sources(traced, roles)), "Số tin")
    st.subheader("Thứ tự xuất hiện giữa các nhóm nguồn")
    sequences = pathways(traced, roles)
    if sequences:
        st.dataframe(sequences, hide_index=True, key=f"flow-paths-{key}")
    else:
        st.caption("Chưa có tin nào được nhiều nhóm nguồn khác nhau cùng đưa.")
    aspects = aspect_weeks(traced)
    if aspects:
        st.subheader("Khía cạnh có số liệu theo tuần")
        st.caption("Số tin có ít nhất một số liệu đã kiểm chứng thuộc từng loại.")
        stacked_weeks(aspects, "Loại số liệu", "Số tin")
    st.subheader("Nhóm nguồn và chiều thông tin")
    st.dataframe(
        role_dimensions(traced, roles, config.pipeline.dimension_labels),
        hide_index=True,
        key=f"flow-dimensions-{key}",
    )
    st.subheader("Đường đi của từng mốc tin")
    ordered = sorted(traced, key=lambda row: -len(trail_of(row)))
    counts = Counter(len(trail_of(row)) for row in ordered)
    st.caption(
        f"Sắp theo số bài nguồn. {counts.get(1, 0)} mốc tin chỉ có một bài nguồn."
        if counts.get(1)
        else "Sắp theo số bài nguồn."
    )
    for row in ordered[: config.pipeline.dashboard.stories_per_page]:
        with st.expander(row["title"]):
            render_trail(row, roles)
