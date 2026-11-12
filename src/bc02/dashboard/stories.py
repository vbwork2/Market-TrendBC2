"""Published news reader with searchable cards and persisted reviewer feedback."""

import math
import unicodedata
from datetime import date
from hashlib import sha256
from typing import Any

import streamlit as st
from sqlalchemy import Engine

from bc02.config import Configuration
from bc02.dashboard.repository import save_feedback
from bc02.dashboard.theme import empty_state, story_card, story_content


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


# Reviewer feedback choices as (label, stored value, icon); stored values match save_feedback.
FEEDBACK = (
    ("Hữu ích", "useful", ":material/thumb_up:"),
    ("Không hữu ích", "not_useful", ":material/thumb_down:"),
    ("Chọn dùng", "selected", ":material/bookmark_add:"),
)


def story_key(row: dict[str, Any]) -> str:
    return f"{row['domain_id']}-{row['story_id']}-{row['run_id']}"


def render_story_details(row: dict[str, Any]) -> None:
    """Verification data shared by the full story view and the compact card."""
    st.write(
        f"Ngày thu thập: {row['collected_date']} | "
        f"Số nguồn độc lập: {row['independent_sources']} | Tầng nguồn: {row['tier']}"
    )
    st.caption(f"Kỳ xử lý: {row['run_id']}")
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


def record_card_feedback(engine: Engine, row: dict[str, Any], value: str, sender: str) -> None:
    """Button callback: save feedback and remember the choice so the card shows it."""
    state = f"card-feedback-{story_key(row)}"
    if not sender.strip():
        st.session_state[state] = ("missing", value)
        return
    save_feedback(engine, row, value, sender.strip())
    st.session_state[state] = ("saved", value)


def render_story_card(
    engine: Engine, row: dict[str, Any], config: Configuration, sender: str, rank: int
) -> None:
    """Compact card for the overview: short summary, score, flag and one-click feedback."""
    key = story_key(row)
    labels = config.pipeline.dimension_labels
    reasons = list(row["flag_reasons"] or row["flags"])
    with st.container(key=f"story-card-{key}", border=True):
        story_card(
            str(row["title"]),
            str(row["summary"]),
            f"#{rank} · {labels.get(row['dimension'], row['dimension'])}",
            f"{row['country']} · {row['language']} · {row['published_date']}",
            f"Điểm {row['score']:.3f}",
            "Cần kiểm tra" if reasons else "",
        )
        with st.container(horizontal=True, gap="small", key=f"story-links-{key}"):
            if row["links"]:
                st.link_button("Nguồn", str(row["links"][0]), icon=":material/open_in_new:")
            with st.popover("Chi tiết", icon=":material/info:"):
                st.markdown(f"**{row['title']}**")
                st.text(str(row["summary"]))
                if reasons:
                    st.warning("Cần kiểm tra: " + "; ".join(reasons))
                if row.get("original"):
                    st.caption("Bản dịch máy, bản gốc ở phần dưới.")
                render_story_details(row)
                for index, url in enumerate(row["links"], 1):
                    st.link_button(f"Đọc nguồn gốc {index}", str(url))
        status, chosen = st.session_state.get(f"card-feedback-{key}", ("", ""))
        with st.container(horizontal=True, gap="small", key=f"story-rating-{key}"):
            for label, value, icon in FEEDBACK:
                st.button(
                    label,
                    key=f"card-{key}-{value}",
                    icon=icon,
                    type="primary" if status == "saved" and chosen == value else "secondary",
                    on_click=record_card_feedback,
                    args=(engine, row, value, sender),
                )
        if status == "missing":
            st.caption("Nhập tên ở ô Người phản hồi trước khi đánh giá.")
        elif status == "saved":
            names = {value: label for label, value, _ in FEEDBACK}
            st.caption(f"Đã ghi nhận: {names[chosen]}.")


def render_story(engine: Engine, row: dict[str, Any], config: Configuration, sender: str) -> None:
    names = {pack.domain_id: pack.name for pack in config.domains}
    labels = config.pipeline.dimension_labels
    key = story_key(row)
    with st.container(border=True):
        story_content(
            str(row["title"]),
            str(row["summary"]),
            f"{names.get(row['domain_id'], row['domain_id'])} / "
            f"{labels.get(row['dimension'], row['dimension'])}",
        )
        original = row.get("original")
        st.caption(
            f"{row['country']} · {row['language']} · Ngày đăng: {row['published_date']} · "
            f"Điểm: {row['score']:.3f}"
            + (" · Bản dịch máy, xem bản gốc trong phần đối chiếu" if original else "")
        )
        if row["flags"]:
            st.warning("Cần kiểm tra: " + "; ".join(row["flag_reasons"] or row["flags"]))
        with st.expander("Thông tin đối chiếu và dữ liệu bổ sung"):
            render_story_details(row)
        for index, url in enumerate(row["links"], 1):
            st.link_button(f"Đọc nguồn gốc {index}", str(url))
        columns = st.columns(3)
        for column, (label, value, _) in zip(columns, FEEDBACK, strict=True):
            if column.button(label, key=f"{key}-{value}", use_container_width=True):
                if not sender.strip():
                    st.warning("Nhập tên ở ô Người phản hồi trước khi gửi.")
                else:
                    save_feedback(engine, row, value, sender.strip())
                    st.success("Đã ghi nhận phản hồi.")


def render_reader(engine: Engine, rows: list[dict[str, Any]], config: Configuration) -> None:
    with st.container(key="section-reader-search", border=True):
        search, sort, reviewer = st.columns([3, 1, 1])
        query = search.text_input(
            "Tìm trong tin đã xuất bản",
            key="story_search",
            placeholder="Tiêu đề, tóm tắt, quốc gia…",
        )
        order = sort.selectbox("Sắp xếp", ["Điểm cao nhất", "Mới nhất", "Cần kiểm tra trước"])
        sender = reviewer.text_input("Người phản hồi", key="reviewer_name")
        filtered = search_stories(rows, query)
        if order == "Mới nhất":
            filtered.sort(key=published_date, reverse=True)
        elif order == "Cần kiểm tra trước":
            filtered.sort(key=lambda row: (bool(row["flags"]), float(row["score"])), reverse=True)
        else:
            filtered.sort(key=lambda row: float(row["score"]), reverse=True)
        st.caption(f"{len(filtered)} tin phù hợp / {len(rows)} tin trong bộ lọc")
        if not filtered:
            empty_state(
                "Không tìm thấy tin phù hợp",
                "Thử từ khóa khác hoặc bỏ bớt điều kiện trong Bộ lọc dữ liệu.",
            )
            return
        pages = math.ceil(len(filtered) / config.pipeline.dashboard.stories_per_page)
        # Including the result identities resets pagination after a filter or publication change.
        identity = "|".join(
            f"{row['story_id']}:{row['domain_id']}:{row['run_id']}" for row in filtered
        )
        page_key = sha256(identity.encode()).hexdigest()
        page = st.selectbox("Trang kết quả", range(1, pages + 1), key=f"reader_page-{page_key}")
        start = (page - 1) * config.pipeline.dashboard.stories_per_page
    for row in filtered[start : start + config.pipeline.dashboard.stories_per_page]:
        render_story(engine, row, config, sender)
