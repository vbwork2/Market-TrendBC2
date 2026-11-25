"""Workspace navigation approved on 20/11/2026 and the filters shared by its reading pages.

Reading pages and the admin group follow the prototype. Each page groups older views,
which keep their names so links, next-step buttons and bookmarks still open them.
"""

from collections import Counter
from statistics import median
from typing import Any

import streamlit as st

from bc02.config import Configuration
from bc02.dashboard.hub import STREAM_LABELS
from bc02.dashboard.overview import QUICK_PAGE
from bc02.dashboard.profile import PROFILE_PAGE

Row = dict[str, Any]
TREND_PAGE = "Xu hướng chủ đề"
DISCOURSE_PAGE = "Rà soát diễn ngôn"
SECTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "Đọc thị trường": {
        "Tổng quan": (QUICK_PAGE, "Tổng quan kỳ"),
        "Của tôi": ("Cập nhật của tôi",),
        "Xu hướng": (TREND_PAGE, "Chủ đề"),
        "Thị trường": ("Số liệu thị trường",),
        "Tin & nguồn": ("Danh sách tin",),
        "Hỏi đáp": ("Hỏi đáp",),
        "Báo cáo": ("Báo cáo", "Bản tổng hợp"),
        PROFILE_PAGE: (PROFILE_PAGE,),
    },
    "Quản trị": {
        "Luồng thông tin": ("Thu thập dữ liệu", "Kho bài đã cào"),
        "Vận hành hệ thống": (
            "Vận hành",
            "Xử lý AI",
            "Kiểm tra xuất bản",
            DISCOURSE_PAGE,
            "Giới thiệu",
        ),
    },
}
DESCRIPTIONS = {
    "Tổng quan": "Nhận định tuần, số liệu chính và tin đáng chú ý của kỳ đã xuất bản.",
    "Của tôi": "Cập nhật trong chủ đề, thực thể và hồ sơ bạn theo dõi.",
    "Xu hướng": "Tỷ trọng chủ đề qua các kỳ và danh mục chủ đề, lọc theo chiều thông tin.",
    "Thị trường": "Giá, chính sách, dịch vụ và quy mô đã kiểm chứng, so theo quốc gia.",
    "Tin & nguồn": "Tìm, lọc và xếp hạng tin đã qua publish gate theo 4 luồng tin.",
    "Hỏi đáp": "Hỏi về tin, xu hướng, so sánh kỳ và báo cáo đã xuất bản, kèm trích dẫn nguồn.",
    "Báo cáo": "Email tổng hợp, Excel và bản tổng hợp từ các kỳ đã xuất bản.",
    PROFILE_PAGE: "Chọn hồ sơ dùng trong Hỏi đáp và quản lý theo dõi, người nhận báo cáo.",
    "Luồng thông tin": "Thu thập theo luồng nguồn, phễu lọc và kho bài đã lưu.",
    "Vận hành hệ thống": "Chạy pipeline, xử lý AI, kiểm tra xuất bản và cấu hình đang áp dụng.",
}
PARENT = {
    leaf: top for pages in SECTIONS.values() for top, leaves in pages.items() for leaf in leaves
}
# Xu hướng and Thị trường share one dimension choice, as in the prototype.
DIMENSION_PAGES = ("Xu hướng", "Thị trường")
VIEWS = ("Danh sách", "Xếp hạng theo luồng")


def available_sections(available: set[str]) -> dict[str, dict[str, tuple[str, ...]]]:
    """Pages with at least one available view, grouped by section."""
    result = {}
    for section, pages in SECTIONS.items():
        kept = {
            top: leaves
            for top, all_leaves in pages.items()
            if (leaves := tuple(leaf for leaf in all_leaves if leaf in available))
        }
        if kept:
            result[section] = kept
    return result


def resolve(name: str, pages: dict[str, tuple[str, ...]]) -> str | None:
    """Open a named view, or the first view if the name only identifies a page."""
    top = PARENT.get(name)
    if top is not None and name in pages.get(top, ()):
        return name
    return pages[name][0] if name in pages else None


def row_streams(row: Row) -> set[str]:
    return {str(step["stream"]) for step in row.get("trail", []) if step.get("stream")}


def dimension_filter(rows: list[Row], config: Configuration, key: str) -> list[Row]:
    """Always visible dimension chips; counts are stories of the current period."""
    labels = config.pipeline.dimension_labels
    counts = Counter(row["dimension"] for row in rows if row["current"])
    choice = st.segmented_control(
        "Chiều thông tin",
        ["", *labels],
        default="",
        required=True,
        format_func=lambda value: (
            f"{labels[value]} · {counts[value]}"
            if value
            else f"Tất cả · {sum(counts[value] for value in labels)}"
        ),
        key=key,
        width="stretch",
    )
    if choice:
        st.caption(f"Đang xem chiều “{labels[choice]}”. Số sau tên chiều là tin của kỳ hiện hành.")
        return [row for row in rows if row["dimension"] == choice]
    return rows


def stream_filter(rows: list[Row]) -> tuple[list[Row], str, str]:
    """Stream tabs with counts and the list/ranking switch of Tin & nguồn."""
    counts = Counter(stream for row in rows for stream in row_streams(row))
    stream = st.segmented_control(
        "Luồng tin",
        ["", *STREAM_LABELS],
        default="",
        required=True,
        format_func=lambda value: (
            f"{STREAM_LABELS[value]} · {counts[value]}" if value else f"Cả 4 luồng · {len(rows)}"
        ),
        key="news-stream",
        width="stretch",
    )
    view = st.segmented_control("Cách xem", VIEWS, default=VIEWS[0], required=True, key="news-view")
    if stream:
        rows = [row for row in rows if stream in row_streams(row)]
    return rows, stream or "", view or VIEWS[0]


def show_stream_list(stream: str) -> None:
    st.session_state["news-stream"] = stream
    st.session_state["news-view"] = VIEWS[0]


def render_stream_ranking(rows: list[Row], config: Configuration, stream: str) -> None:
    """Rank stories by the existing score within each stream; the formula is unchanged."""
    ranked = sorted(rows, key=lambda row: float(row["score"]), reverse=True)
    overall = {id(row): rank for rank, row in enumerate(ranked, 1)}
    by_stream = {key: [row for row in ranked if key in row_streams(row)] for key in STREAM_LABELS}
    top = st.selectbox("Số tin mỗi luồng", (5, 10, 20), index=1, key="news-rank-top", width=160)
    # The stream whose best story sits lowest overall is the one a single list hides.
    best = [(overall[id(items[0])], key) for key, items in by_stream.items() if items]
    if best and (low := max(best))[0] > 10:
        rank, key = low
        st.info(
            f"{STREAM_LABELS[key]} có {len(by_stream[key])} tin, nhưng tin điểm cao nhất của luồng "
            f"này chỉ đứng hạng {rank} trong xếp hạng chung. Xếp riêng theo luồng để không bỏ "
            "sót tin tốt nhất của từng luồng."
        )
    names = {pack.domain_id: pack.name for pack in config.domains}
    dimensions = config.pipeline.dimension_labels
    shown = [stream] if stream else list(STREAM_LABELS)
    columns = st.columns(1 if stream else 2)
    for index, key in enumerate(shown):
        items = by_stream[key]
        with columns[index % len(columns)], st.container(border=True, key=f"rank-{key}"):
            scores = [float(row["score"]) for row in items]
            st.markdown(f"**{STREAM_LABELS[key]}**")
            st.caption(
                f"{len(items)} tin · trung vị điểm {median(scores):.2f}" if items else "0 tin"
            )
            if not items:
                continue
            st.dataframe(
                [
                    {
                        "Hạng": rank,
                        "Tiêu đề": row["title"],
                        "Scope": names.get(row["domain_id"], row["domain_id"]),
                        "Chiều thông tin": dimensions.get(row["dimension"], row["dimension"]),
                        "Điểm": float(row["score"]),
                        "Hạng chung": overall[id(row)],
                    }
                    for rank, row in enumerate(items[:top], 1)
                ],
                column_config={
                    "Điểm": st.column_config.ProgressColumn(
                        min_value=0.0, max_value=1.0, format="%.2f"
                    )
                },
                hide_index=True,
                width="stretch",
            )
            if len(items) > top:
                st.button(
                    f"Xem cả {len(items)} tin của luồng",
                    key=f"rank-all-{key}",
                    on_click=show_stream_list,
                    args=(key,),
                )
    st.caption(
        "Điểm là điểm xếp hạng hiện có (0–1), không đổi công thức. Tin có bài từ hai luồng xuất "
        "hiện ở cả hai bảng. “Hạng chung” là thứ hạng trong mọi luồng với cùng bộ lọc."
    )
