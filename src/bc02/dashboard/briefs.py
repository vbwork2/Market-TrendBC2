"""Compose an editable session draft from references to published story versions."""

from typing import Any

import streamlit as st
from sqlalchemy import Engine

from bc02.config import Configuration
from bc02.dashboard.profile import record_event
from bc02.dashboard.time_display import display_time
from bc02.delivery.excel import NOTICE
from bc02.pipeline.topic_profiles import (
    Row,
    StoryVersion,
    evidence_rows,
    story_version,
    timeline_date,
)
from bc02.pipeline.trends import week_range


def select_item(row: Row, kind: str, assistant: Engine | None = None) -> None:
    items = st.session_state.setdefault("brief_items", {})
    version = story_version(row)
    if version not in items:
        record_event(assistant, "add_brief", row["story_id"], row)
        items[version] = kind


def markdown_brief(
    title: str, items: list[tuple[Row, str]], config: Configuration, note: str = ""
) -> str:
    timezone = config.pipeline.timezone
    names = {pack.domain_id: pack.name for pack in config.domains}
    periods: dict[str, None] = {}
    points, chronology, gaps = [], [], []
    sources: dict[str, int] = {}
    for row, kind in items:
        name = names[row["domain_id"]]
        published = row.get("snapshot_published_at") or "Chưa ghi nhận giờ xuất bản thực tế"
        periods[
            f"- {name} · tuần {week_range(row['week'])} · {display_time(published, timezone)}"
        ] = None
        label, date = timeline_date(row)
        chronology.append(
            f"- {label}{' ' + display_time(date, timezone) if date else ''} · {row['title']}"
        )
        if row.get("fixture"):
            periods["- Dữ liệu fixture · Demo cục bộ"] = None
        for claim in evidence_rows(row):
            links = []
            for url in claim["links"]:
                number = sources.setdefault(url, len(sources) + 1)
                links.append(f"[Nguồn {number}](<{url}>)")
            points.append(f"- **{kind}** · {claim['text']} · {' · '.join(links)}")
        if row["flags"] or not date:
            flags = row["flag_reasons"] or row["flags"] or ["Chưa xác định thời điểm"]
            gaps.append(f"- {row['title']} · " + " · ".join(flags))
        if row["independent_sources"] < 2:
            gaps.append(f"- {row['title']} · Chưa đủ chứng cứ xác nhận độc lập từ nhiều nguồn.")
    sections = [
        f"# {title.strip() or 'Bản tổng hợp BC02'}",
        "## Phạm vi và mốc chốt\n" + "\n".join(periods),
        "## Điểm mới và bằng chứng đã chọn\n" + "\n".join(points),
        "## Diễn biến\n" + "\n".join(chronology),
        "## Điều chưa rõ\n" + "\n".join(gaps or ["- Chưa ghi nhận cờ trong các mục đã chọn."]),
        "## Nguồn\n" + "\n".join(f"- [{number}](<{url}>)" for url, number in sources.items()),
    ]
    if note.strip():
        sections.append("## Ghi chú của người soạn\n" + note.strip())
    return "\n\n".join([*sections, NOTICE]) + "\n"


def edit_item(key: StoryVersion, shift: int) -> None:
    items: dict[StoryVersion, str] = st.session_state["brief_items"]
    if shift == 0:
        items.pop(key, None)
        return
    order = list(items)
    index = order.index(key)
    other = index + shift
    if 0 <= other < len(order):
        order[index], order[other] = order[other], order[index]
        st.session_state["brief_items"] = {version: items[version] for version in order}


def render_draft(rows: list[dict[str, Any]], config: Configuration) -> None:
    st.caption("Bản nháp ở trong phiên này. Hãy tải bản Markdown trước khi tải lại trang.")
    selected = st.session_state.get("brief_items", {})
    versions = {story_version(row): row for row in rows}
    items = [(versions[key], kind) for key, kind in selected.items() if key in versions]
    if len(items) < len(selected):
        st.warning("Một số mục không còn trong dữ liệu đã xuất bản và được bỏ khỏi bản tải.")
    if not items:
        st.info("Chọn “Thêm vào bản tổng hợp” ở Cập nhật của tôi hoặc hồ sơ Chủ đề.")
        return
    title = st.text_input("Tiêu đề bản tổng hợp", "Bản tổng hợp BC02", key="brief_title")
    with st.container(key="brief-editor", border=True):
        for index, (row, kind) in enumerate(items):
            key = story_version(row)
            with st.expander(f"{index + 1}. {row['title']}"):
                st.caption(kind)
                st.text(row["summary"])
                for n, url in enumerate(row["links"], 1):
                    st.link_button(f"Mở nguồn {n}", url)
                for label, shift in (("Chuyển lên", -1), ("Chuyển xuống", 1), ("Bỏ mục", 0)):
                    st.button(
                        label,
                        key=f"brief-{key}-{shift}",
                        on_click=edit_item,
                        args=(key, shift),
                        disabled=(shift == -1 and index == 0)
                        or (shift == 1 and index == len(items) - 1),
                    )
    note = st.text_area("Ghi chú của người soạn", key="brief_note")
    draft = markdown_brief(title, items, config, note)
    with st.expander("Xem trước bản tổng hợp"):
        st.markdown(draft)
    st.download_button(
        "Tải bản Markdown",
        draft.encode("utf-8"),
        "FIXTURE_BC02-ban-tong-hop.md"
        if any(row.get("fixture") for row, _ in items)
        else "BC02-ban-tong-hop.md",
        mime="text/markdown",
        on_click="ignore",
        type="primary",
    )
