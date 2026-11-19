"""Market facts board: verified numbers from published stories, compared by kind and country."""

from collections.abc import Callable
from typing import Any

import streamlit as st
from sqlalchemy import Engine

from bc02.chat.context import ChatContext
from bc02.config import Configuration
from bc02.dashboard.briefs import select_item
from bc02.dashboard.chat import hand_off
from bc02.dashboard.profile import configure_filters, reader_profile
from bc02.dashboard.stories import normalized
from bc02.delivery.excel import NOTICE
from bc02.pipeline.insights import (
    FACT_KINDS,
    SIGNAL_NOTE,
    coverage,
    fact_changes,
    fact_rows,
    report_signals,
)
from bc02.pipeline.topic_profiles import Row, story_version
from bc02.pipeline.trends import week_range

Navigate = Callable[[str], None]
SOURCE_NOTE = (
    "Số liệu do AI trích từ bài gốc, đã qua bước kiểm chứng của từng tin. Hệ thống không quy "
    "đổi tiền tệ và không gộp các đơn vị hoặc thời điểm khác nhau."
)


def ask_fact(fact: Row, row: Row, navigate: Navigate) -> None:
    hand_off(
        ChatContext(
            domains=(row["domain_id"],),
            countries=(row["country"],),
            snapshots=((row["domain_id"], row["run_id"]),),
            entity=story_version(row),
        ),
        f"Số liệu {fact['entity']}: {fact['value']} {fact['unit']} áp dụng khi nào, điều kiện "
        "gì, và nguồn nào nêu?",
    )
    navigate("Hỏi đáp")


def table_rows(facts: list[Row]) -> list[dict[str, Any]]:
    return [
        {
            "Loại": fact["kind_label"],
            "Thực thể": fact["entity"],
            "Giá trị": fact["value"],
            "Đơn vị": fact["unit"],
            "Thời điểm áp dụng": fact["as_of"],
            "Quốc gia": fact["country"],
            "Scope": fact["scope"],
            "Tin": fact["title"],
            "Kỳ": week_range(fact["week"]),
            "Nguồn": fact["url"],
            "Cần kiểm tra": "Có" if fact["flagged"] or fact["incomplete"] else "",
        }
        for fact in facts
    ]


def change_rows(changes: list[Row]) -> list[dict[str, Any]]:
    return [
        {
            "Loại": change["kind_label"],
            "Thực thể": change["entity"],
            "Quốc gia": change["country"],
            "Scope": change["scope"],
            "Kỳ trước": week_range(change["before_week"]),
            "Giá trị trước": change["before"],
            "Áp dụng trước": change["before_as_of"],
            "Kỳ mới": week_range(change["after_week"]),
            "Giá trị mới": change["after"],
            "Áp dụng mới": change["after_as_of"],
            "Đơn vị": change["unit"],
            "Chiều": change["direction"] or "Không so sánh số",
            "Nguồn mới": change["row"]["links"][0] if change["row"]["links"] else "",
        }
        for change in changes
    ]


def render_signals(rows: list[Row], config: Configuration, assistant: Engine | None = None) -> None:
    """Rule-based notable items of the latest week; the same list goes to Excel and email."""
    signals = report_signals(rows, config)
    names = {pack.domain_id: pack.name for pack in config.domains}
    versions = {story_version(row): row for row in rows}
    st.subheader("Điều đáng chú ý")
    st.caption(SIGNAL_NOTE)
    if not signals:
        st.info("Kỳ mới nhất của các scope chưa có mục nào đạt các quy tắc trên.")
        return
    for index, item in enumerate(signals):
        with st.container(key=f"signal-{index}", border=True):
            st.caption(
                f"{item['kind']} · {names.get(item['domain_id'], item['domain_id'])} · "
                f"{item['country']} · Tuần {week_range(item['week'])}"
            )
            st.text(item["headline"])
            details = [f"Độ chắc: {item['certainty']}"]
            if item["roles"]:
                details.append("Nhóm nguồn: " + ", ".join(item["roles"]))
            if item["gap"]:
                details.append(f"Còn thiếu: {item['gap']}")
            st.caption(" · ".join(details))
            with st.container(horizontal=True):
                for number, url in enumerate(item["links"][:3], 1):
                    st.link_button(f"Mở nguồn {number}", url)
                if st.button("Thêm vào bản tổng hợp", key=f"signal-add-{index}"):
                    select_item(versions[item["version"]], item["kind"], assistant)
                    st.success("Đã thêm vào bản nháp.")


def render_market(
    rows: list[Row], config: Configuration, navigate: Navigate, assistant: Engine | None = None
) -> None:
    names = {pack.domain_id: pack.name for pack in config.domains}
    st.info(NOTICE)
    st.caption(SOURCE_NOTE)
    profile = reader_profile(assistant)
    if assistant is not None:
        configure_filters(
            "market",
            {
                "scope": [domain for domain in profile.domains if domain in names]
                if profile
                else [],
                "country": profile.countries if profile else [],
                "kind": [FACT_KINDS[kind] for kind in profile.fact_kinds if kind in FACT_KINDS]
                if profile
                else [],
            },
        )
    current_only = st.toggle("Chỉ kỳ đang hiển thị của mỗi scope", key="market_current")
    scoped = [row for row in rows if row["current"]] if current_only else rows
    facts = fact_rows(scoped, names)
    if not facts:
        st.info(
            "Chưa có số liệu đã kiểm chứng trong các kỳ đã xuất bản. Số liệu xuất hiện khi tin "
            "nêu giá, quy mô, nhu cầu, vốn, chính sách, dịch vụ hoặc công nghệ kèm bằng chứng."
        )
        return
    with st.container(horizontal=True):
        scope = st.multiselect(
            "Scope", list(names), format_func=names.__getitem__, key="market_scope"
        )
        kinds = st.multiselect("Loại số liệu", list(FACT_KINDS.values()), key="market_kind")
        countries = st.multiselect(
            "Quốc gia",
            sorted({fact["country"] for fact in facts} | set(profile.countries if profile else [])),
            key="market_country",
        )
    query = st.text_input("Tìm theo thực thể, giá trị hoặc tiêu đề tin", key="market_query")
    terms = normalized(query).split()
    shown = [
        fact
        for fact in facts
        if (not scope or fact["domain_id"] in scope)
        and (not kinds or fact["kind_label"] in kinds)
        and (not countries or fact["country"] in countries)
        and all(
            term in normalized(f"{fact['entity']} {fact['value']} {fact['title']}")
            for term in terms
        )
    ]
    with st.container(horizontal=True):
        st.metric("Số liệu", len(shown), border=True)
        st.metric("Tin nguồn", len({fact["version"] for fact in shown}), border=True)
        st.metric("Quốc gia", len({fact["country"] for fact in shown}), border=True)
        st.metric(
            "Thiếu đơn vị hoặc thời điểm", sum(fact["incomplete"] for fact in shown), border=True
        )
    if not shown:
        st.info("Không có số liệu phù hợp với bộ lọc.")
        return
    st.subheader("Độ phủ bằng chứng theo quốc gia")
    st.caption(
        "Số trong ô là số liệu đã kiểm chứng. Ô 0 nghĩa là kho chưa có số liệu loại đó cho quốc "
        "gia, không có nghĩa thị trường không có."
    )
    _, matrix = coverage(shown)
    st.dataframe(matrix, hide_index=True, key="market-coverage")
    changed = [
        change
        for change in fact_changes(rows, names)
        if (not scope or change["domain_id"] in scope)
        and (not kinds or change["kind_label"] in kinds)
        and (not countries or change["country"] in countries)
    ]
    st.subheader("Số liệu thay đổi giữa các kỳ")
    st.caption(
        "Cùng scope, quốc gia, loại, thực thể và đơn vị nhưng giá trị khác kỳ trước. Chỉ ghi "
        "tăng hoặc giảm khi cả hai là số nguyên cùng đơn vị; kiểm tra thời điểm áp dụng."
    )
    if changed:
        st.dataframe(
            change_rows(changed),
            hide_index=True,
            column_config={
                "Nguồn mới": st.column_config.LinkColumn("Nguồn mới", display_text="Mở nguồn")
            },
            key="market-changes",
        )
    else:
        st.caption("Chưa ghi nhận số liệu thay đổi trong phạm vi đang xem.")
    st.subheader("Bảng số liệu")
    st.caption("Chọn một dòng để thêm tin vào bản tổng hợp hoặc hỏi tiếp.")
    event = st.dataframe(
        table_rows(shown),
        hide_index=True,
        column_config={"Nguồn": st.column_config.LinkColumn("Nguồn", display_text="Mở nguồn")},
        on_select="rerun",
        selection_mode="single-row",
        key="market-facts",
    )
    selected = list(getattr(getattr(event, "selection", None), "rows", None) or [])
    if not selected or selected[0] >= len(shown):
        return
    fact = shown[selected[0]]
    row = next(item for item in rows if story_version(item) == fact["version"])
    with st.container(key="market-selected", border=True):
        st.caption(f"{fact['kind_label']} · {fact['country']} · {fact['scope']}")
        st.text(f"{fact['entity']}: {fact['value']} {fact['unit']} · Áp dụng {fact['as_of']}")
        st.text(row["title"])
        with st.container(horizontal=True):
            if st.button("Thêm tin vào bản tổng hợp", key="market-add"):
                select_item(row, "Số liệu", assistant)
                st.success("Đã thêm vào bản nháp.")
            st.button(
                "Hỏi về số liệu này",
                key="market-ask",
                on_click=ask_fact,
                args=(fact, row, navigate),
            )
