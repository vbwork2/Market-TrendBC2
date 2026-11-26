"""Local line icons for the sidebar."""

from base64 import b64encode
from collections.abc import Iterable, Sequence

import streamlit as st

ICON_PATHS = {
    "Giới thiệu": "M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18ZM12 11v5m0-8h.01",
    "Kho bài đã cào": "M3 6h18v4H3zM5 10v9h14v-9m-9 4h4",
    "Tổng quan kỳ": "M4 4h7v7H4zM15 4h5v7h-5zM4 15h7v5H4zM15 15h5v5h-5z",
    "Thu thập dữ liệu": "M12 3v12m-4-4 4 4 4-4M4 15v5h16v-5",
    "Xử lý AI": "M12 2 9 9 2 12l7 3 3 7 3-7 7-3-7-3-3-7Z",
    "Kiểm tra xuất bản": "M12 3 4 6v5c0 5 3 8 8 10 5-2 8-5 8-10V6l-8-3ZM8 12l3 3 5-5",
    "Danh sách tin": "M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01",
    "Hỏi đáp": "M4 5h16v11H9l-5 4V5Zm4 5h8m-8 3h5",
    "Báo cáo": "M6 3h8l4 4v14H6V3Zm8 0v5h4M9 12h6m-6 4h6",
    "Vận hành": "M3 12h4l3-7 4 14 3-7h4",
    # Topic workspace group (added 14-15/11/2026; Tổng quan nhanh 19/11/2026).
    "Tổng quan nhanh": "M13 2 4 14h7l-1 8 9-12h-7l1-8Z",
    "Cập nhật của tôi": "M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9m4 13h4",
    "Chủ đề": "M4 9h16M4 15h16M10 3 8 21M16 3l-2 18",
    "Số liệu thị trường": "M3 20h18M7 16v-6m5 6V6m5 10v-3",
    "Bản tổng hợp": "M4 20h4L19 9l-4-4L4 16v4Zm9-13 4 4",
    "Rà soát diễn ngôn": "M9 6h11M9 12h11M9 18h11M4 6l1 1 2-2M4 12l1 1 2-2M4 18l1 1 2-2",
    "Của tôi": "M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM5 21v-2a7 7 0 0 1 14 0v2",
}


ICON_PATHS["Tôi"] = ICON_PATHS["Của tôi"]
ICON_PATHS["Trợ lý"] = ICON_PATHS["Hỏi đáp"]


def icon_url(page: str, color: str) -> str:
    # Use a data image so Streamlit's HTML sanitizer can keep the local vector.
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="{ICON_PATHS[page]}"/></svg>'
    )
    return "data:image/svg+xml;base64," + b64encode(svg.encode()).decode()


def render_navigation_icons(pages: Iterable[str]) -> None:
    # Both sidebar modes use the current order of available pages.
    rules = "\n".join(
        f'.st-key-navigation [data-testid="stRadioOption"]:has(input[value="{index}"]), '
        f'.st-key-navigation-rail .st-key-rail-entry-{index} [data-testid^="stBaseButton-"] '
        f'{{ --nav-icon: url("{icon_url(page, "black")}"); }}'
        for index, page in enumerate(pages)
        if page in ICON_PATHS
    )
    st.html(f"<style>{rules}</style>")


def render_navigation_groups(groups: Sequence[tuple[str, int]]) -> None:
    """Label the first option of each group and space groups apart."""
    rules, start = [], 1
    for index, (label, size) in enumerate(groups):
        option = f'.st-key-navigation [role="radiogroup"] > div:nth-child({start})'
        # Labels are project constants; quotes and backslashes are still escaped for CSS.
        text = label.replace("\\", "\\\\").replace('"', '\\"')
        rules.append(f'{option}::before {{ content: "{text}"; }}')
        if index:
            rules.append(f"{option} {{ margin-top: var(--space-4); }}")
        start += size
    st.html(f"<style>{chr(10).join(rules)}</style>")
