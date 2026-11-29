"""Published news reader with searchable cards and persisted reviewer feedback."""

import math
import unicodedata
from datetime import date
from hashlib import sha256
from html import escape
from typing import Any
from urllib.parse import urlsplit

import streamlit as st
from sqlalchemy import Engine

from bc02.config import Configuration
from bc02.dashboard.information_flow import render_story_facts, render_trail
from bc02.dashboard.repository import save_feedback
from bc02.dashboard.theme import empty_state, story_card
from bc02.dashboard.time_display import period_label
from bc02.pipeline.insights import evidence_text


def normalized(value: str) -> str:
    text = unicodedata.normalize("NFKD", value.casefold().replace("đ", "d"))
    return "".join(char for char in text if not unicodedata.combining(char))


def search_stories(rows: list[dict[str, Any]], query: str) -> list[dict[str, Any]]:
    terms = normalized(query).split()
    return [
        row
        for row in rows
        if all(
            term in normalized(f"{row['title']} {row['summary']} {row['country']}")
            for term in terms
        )
    ]


def published_date(row: dict[str, Any]) -> str:
    try:
        return date.fromisoformat(str(row["published_date"])).isoformat()
    except ValueError:
        return ""


# Stored values match save_feedback.
FEEDBACK = (
    ("Hữu ích", "useful"),
    ("Không hữu ích", "not_useful"),
    ("Chọn dùng", "selected"),
)


def story_key(row: dict[str, Any]) -> str:
    return f"{row['domain_id']}-{row['story_id']}-{row['run_id']}"


def render_story_details(row: dict[str, Any], timezone: str) -> None:
    """Show the published snapshot's verification data in the card popover."""
    st.write(
        f"Ngày thu thập: {row['collected_date']} | "
        f"Số nguồn độc lập: {row['independent_sources']} | Tầng nguồn: {row['tier']}"
    )
    st.caption(f"Xuất bản trong {period_label(row['period_at'], timezone)}")
    if "relevance" in row:
        st.caption(f"Mức liên quan đến scope: {row['relevance']}/3")
    original = row.get("original")
    if original:
        # Source-language text as the verifier checked it; shown as plain text only.
        st.write("Bản gốc trước khi dịch")
        st.text("\n\n".join([original["title"], original["summary"], *original["highlights"]]))
    if row["product_specs"]:
        st.write("Thông số sản phẩm")
        st.table(
            [
                {
                    "Sản phẩm": spec["product"],
                    "Thông số": spec["attribute"],
                    "Giá trị": spec["value"],
                }
                for spec in row["product_specs"]
            ]
        )
    if row["highlights"]:
        st.write("Phản hồi nổi bật")
        for highlight in row["highlights"]:
            st.text(highlight)
    for conflict in row["contradictions"]:
        st.text(f"Dữ liệu mâu thuẫn ({conflict['field']}):")
        for item in conflict["values"]:
            st.text(f"{item['value']}: {item['source_url']}")
    # Fields loaded with evidence in the topic workspace; absent in the legacy reader.
    render_story_facts(row)
    if row.get("claims"):
        st.write("Nhận định có nguồn")
        for claim in row["claims"]:
            st.markdown(f"- {link_label(claim['text'])} · [Nguồn]({claim['source_url']})")
    if row.get("trail"):
        st.write("Nguồn theo thứ tự đăng")
        render_trail(row)


def link_label(text: str) -> str:
    """Plain claim text inside Markdown: brackets would otherwise start a link."""
    return text.replace("[", "(").replace("]", ")").replace("*", "\\*")


def record_card_feedback(engine: Engine, row: dict[str, Any], value: str, sender: str) -> None:
    """Button callback: save feedback and remember the choice so the card shows it."""
    state = f"card-feedback-{story_key(row)}"
    if not sender.strip():
        st.session_state[state] = ("missing", value)
        return
    save_feedback(engine, row, value, sender.strip())
    st.session_state[state] = ("saved", value)


def render_story_card(
    engine: Engine,
    row: dict[str, Any],
    config: Configuration,
    sender: str,
    rank: int,
    scope: str,
) -> None:
    """Show a compact published story with its source, review flag and feedback controls."""
    key = story_key(row)
    labels = config.pipeline.dimension_labels
    reasons = list(row["flag_reasons"] or row["flags"])
    meta = f"{row['country']} · {row['language']}"
    if scope:
        meta = f"{scope} · {meta}"
    with st.container(key=f"story-card-{key}", border=True):
        story_card(
            str(row["title"]),
            str(row["summary"]),
            f"#{rank} · {labels.get(row['dimension'], row['dimension'])}",
            meta,
            str(row["published_date"]),
            f"Điểm {row['score']:.3f}",
            "Tiêu điểm" if reasons else "",
        )
        if "trail" in row:
            st.caption(f"Mức bằng chứng: {evidence_text(row)}")
        with st.container(horizontal=True, gap="small", key=f"story-links-{key}"):
            if row["links"]:
                st.link_button("Nguồn", str(row["links"][0]))
            with st.popover("Chi tiết"):
                st.html(f"<strong>{escape(str(row['title']))}</strong>")
                st.text(str(row["summary"]))
                if reasons:
                    st.warning("Tiêu điểm: " + "; ".join(reasons))
                if row.get("translation_pending"):
                    st.caption("Một phần nội dung đang chờ bản dịch tiếng Việt.")
                elif row.get("original"):
                    st.caption("Bản dịch máy, bản gốc ở phần dưới.")
                render_story_details(row, config.pipeline.timezone)
                for index, url in enumerate(row["links"], 1):
                    st.link_button(f"Đọc nguồn gốc {index}", str(url))
        status, chosen = st.session_state.get(f"card-feedback-{key}", ("", ""))
        with st.container(horizontal=True, gap="small", key=f"story-rating-{key}"):
            for label, value in FEEDBACK:
                st.button(
                    label,
                    key=f"card-{key}-{value}",
                    type="primary" if status == "saved" and chosen == value else "secondary",
                    on_click=record_card_feedback,
                    args=(engine, row, value, sender),
                )
        if status == "missing":
            st.caption("Nhập tên ở ô Người phản hồi trước khi đánh giá.")
        elif status == "saved":
            names = {value: label for label, value in FEEDBACK}
            st.caption(f"Đã ghi nhận: {names[chosen]}.")


def render_story_grid(
    engine: Engine,
    rows: list[dict[str, Any]],
    config: Configuration,
    sender: str,
    *,
    start_rank: int = 1,
    show_scope: bool = False,
) -> None:
    if not rows:
        return
    names = {pack.domain_id: pack.name for pack in config.domains}
    with st.container(key=f"layout-stories-{story_key(rows[0])}"):
        for rank, row in enumerate(rows, start_rank):
            scope = names.get(row["domain_id"], row["domain_id"]) if show_scope else ""
            render_story_card(engine, row, config, sender, rank, scope)


def render_ranked_news(rows: list[dict[str, Any]], config: Configuration) -> None:
    unique: dict[str, dict[str, Any]] = {}
    for row in sorted(rows, key=lambda row: row["score"], reverse=True):
        if row["selected"]:
            unique.setdefault(row["story_id"], row)
    names = {pack.domain_id: pack.name for pack in config.domains}
    items = []
    for rank, row in enumerate(list(unique.values())[:5], 1):
        title = escape(str(row["title"]))
        url = next(iter(row["links"]), "")
        if urlsplit(url).scheme in {"https", "http"}:
            url = escape(url, quote=True)
            title = f'<a href="{url}" target="_blank" rel="noopener noreferrer">{title}</a>'
        scope = escape(names.get(row["domain_id"], row["domain_id"]))
        items.append(
            f'<li><span class="ranked-number">{rank:02d}</span>'
            f'<div class="ranked-title">{title}<small>{scope}</small></div>'
            f'<span class="ranked-score">{row["score"]:.3f}</span></li>'
        )
    if items:
        st.html(f'<ol class="ranked-news" aria-label="Xếp hạng tin nổi bật">{"".join(items)}</ol>')
    else:
        st.caption("Chưa có tin nổi bật trong phạm vi đang chọn.")


def render_reader(
    engine: Engine,
    rows: list[dict[str, Any]],
    config: Configuration,
    query: str,
    order: str,
    sender: str,
) -> None:
    filtered = search_stories(rows, query)
    if order == "Mới nhất":
        filtered.sort(key=published_date, reverse=True)
    elif order == "Tiêu điểm trước":
        filtered.sort(key=lambda row: (bool(row["flags"]), float(row["score"])), reverse=True)
    else:
        filtered.sort(key=lambda row: float(row["score"]), reverse=True)
    if not filtered:
        empty_state(
            "Không tìm thấy tin phù hợp",
            "Thử từ khóa khác hoặc bỏ bớt điều kiện trong Bộ lọc dữ liệu.",
        )
        return
    page_size = config.pipeline.dashboard.stories_per_page
    pages = math.ceil(len(filtered) / page_size)
    # Include the ordered identities so a filter or sort cannot move a selection to another story.
    signature = sha256("|".join(story_key(row) for row in filtered).encode()).hexdigest()
    page_key = f"reader_page-{signature}"
    page = st.session_state.get(page_key, 1)
    start = (page - 1) * page_size
    batch = filtered[start : start + page_size]
    names = {pack.domain_id: pack.name for pack in config.domains}
    dimensions = config.pipeline.dimension_labels
    selection = st.dataframe(
        [
            {
                "Hạng": rank,
                "Tiêu đề": row["title"],
                "Scope": names.get(row["domain_id"], row["domain_id"]),
                "Chiều thông tin": dimensions.get(row["dimension"], row["dimension"]),
                "Rà soát": "Tiêu điểm" if row["flags"] else "Không có cờ",
                "Điểm": row["score"],
            }
            for rank, row in enumerate(batch, start + 1)
        ],
        width="stretch",
        hide_index=True,
        row_height=48,
        height="content",
        column_config={
            "Hạng": st.column_config.NumberColumn(width="small"),
            "Tiêu đề": st.column_config.TextColumn(width="large"),
            "Điểm": st.column_config.NumberColumn(format="%.3f", width="small"),
        },
        key=f"reader-table-{signature}-{page}",
        on_select="rerun",
        selection_mode="single-row",
    )
    with st.container(key="reader-footer"):
        status, actions = st.columns([3, 2], vertical_alignment="center")
        status.caption(
            f"Đang xem tin {start + 1}–{start + len(batch)} / {len(filtered):,}. "
            "Chọn một dòng để xem tóm tắt, nguồn và phản hồi."
        )
        with (
            actions,
            st.container(
                horizontal=True,
                horizontal_alignment="right",
                vertical_alignment="center",
                gap="xsmall",
            ),
        ):
            st.button(
                "Trước",
                key="reader_previous",
                disabled=page <= 1,
                on_click=st.session_state.__setitem__,
                args=(page_key, page - 1),
            )
            st.selectbox(
                "Trang kết quả",
                range(1, pages + 1),
                format_func=lambda value: f"{value}/{pages}",
                key=page_key,
                label_visibility="collapsed",
                width=72,
            )
            st.button(
                "Sau",
                key="reader_next",
                disabled=page >= pages,
                on_click=st.session_state.__setitem__,
                args=(page_key, page + 1),
            )
    if selection["selection"]["rows"]:
        index = selection["selection"]["rows"][0]
        row = batch[index]
        render_story_card(
            engine,
            row,
            config,
            sender,
            start + index + 1,
            names.get(row["domain_id"], row["domain_id"]),
        )
