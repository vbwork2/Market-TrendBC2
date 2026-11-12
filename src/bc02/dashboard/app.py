"""BC02 internal web app: operate the pipeline, review news and download reports."""

import logging
from collections import Counter
from functools import partial
from typing import Any

import streamlit as st
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError

from bc02.config import Configuration, load_config
from bc02.dashboard.about import render_about
from bc02.dashboard.charts import bar_chart
from bc02.dashboard.chat import render_chat
from bc02.dashboard.collection import (
    render_collection_controls,
    render_embedding_setup,
    render_filter_controls,
    render_processing_controls,
    render_workflow_controls,
)
from bc02.dashboard.data import DatabaseFlowData
from bc02.dashboard.flow import (
    render_collection_stats,
    render_inventory,
    render_processing_stats,
    render_readiness,
    render_scope_status,
    render_sources,
    render_stage_overview,
)
from bc02.dashboard.hub import render_hub
from bc02.dashboard.icons import render_navigation_groups, render_navigation_icons
from bc02.dashboard.presentation import render_system
from bc02.dashboard.reports import published_report
from bc02.dashboard.repository import period_status, published_rows
from bc02.dashboard.stories import render_reader, render_story_card
from bc02.dashboard.theme import apply_theme, design_assets, empty_state
from bc02.dashboard.views import render_operations, render_trends
from bc02.db.session import engine_for
from bc02.delivery.excel import NOTICE

# Pages that show AI summaries carry the same reminder as the Excel/email report.
AI_SUMMARY_PAGES = ("Tổng quan kỳ", "Danh sách tin")
# Highlighted stories in the overview are laid out as a grid of compact cards.
CARDS_PER_ROW = 3
logger = logging.getLogger(__name__)

# Navigation order. Each page has one heading (its name) and one short description.
PAGES = {
    "Tổng quan kỳ": "Tin nổi bật đã kiểm chứng và xu hướng chủ đề qua các kỳ đã xuất bản.",
    "Danh sách tin": "Tìm kiếm, đối chiếu nguồn và phản hồi trên tin đã qua publish gate.",
    "Hỏi đáp": "Hỏi về tin, xu hướng, so sánh kỳ và báo cáo đã xuất bản, kèm trích dẫn nguồn.",
    "Báo cáo": "Tải Excel hai sheet và email xem trước từ cùng dữ liệu đang hiển thị.",
    "Vận hành": "Chạy toàn bộ pipeline, theo dõi tiến độ, nhật ký và giao báo cáo.",
    "Thu thập dữ liệu": "Chạy thu thập, xem phễu kết quả, kho đầu vào và nguồn đã duyệt.",
    "Xử lý AI": "Gộp tin, tóm tắt và kiểm chứng; theo dõi lỗi và chi phí của lượt chạy.",
    "Kiểm tra xuất bản": "Điều kiện đạt hoặc bị giữ và kỳ đang hiển thị của từng scope.",
    "Kho bài đã cào": "Tra cứu metadata mọi bài đã lưu từ nguồn được duyệt, trước khi xuất bản.",
    "Giới thiệu": "Phạm vi, chức năng, cấu hình đang áp dụng và tài liệu của BC02.",
}
NAVIGATION = tuple(PAGES)
# Sidebar groups as (label, number of pages), in navigation order.
NAV_GROUPS = (("Dashboard & vận hành", 5), ("Pipeline chi tiết", 3), ("Kho & hệ thống", 2))
# Old links and bookmarks open the page that now holds their content.
LEGACY_PAGES = {
    "Luồng E2E": "Vận hành",
    "Xu hướng": "Tổng quan kỳ",
    "Tài liệu hệ thống": "Giới thiệu",
    "Cài đặt": "Giới thiệu",
}
FILTER_FIELDS = (
    ("domain_id", "Scope"),
    ("run_id", "Kỳ"),
    ("dimension", "Chiều thông tin"),
    ("country", "Quốc gia"),
    ("language", "Ngôn ngữ gốc"),
    ("tier", "Tầng nguồn"),
)


def navigate_to(page: str) -> None:
    """Update navigation before Streamlit constructs the sidebar widget on the next run."""
    st.session_state["navigation"] = page


def next_page(label: str, page: str) -> None:
    st.button(label, key=f"go-{page}", on_click=navigate_to, args=(page,))


def display_label(labels: dict[str, str], value: str) -> str:
    return labels.get(value, value)


def field_labels(config: Configuration, field: str) -> dict[str, str]:
    if field == "domain_id":
        return {pack.domain_id: pack.name for pack in config.domains}
    return config.pipeline.dimension_labels if field == "dimension" else {}


def filter_options(rows: list[dict[str, Any]], config: Configuration, field: str) -> list[str]:
    """Values present in the rows; every information dimension is listed even without stories."""
    values = {str(row[field]) for row in rows}
    if field != "dimension":
        return sorted(values)
    configured = list(config.pipeline.dimension_labels)
    return [*configured, *sorted(values - set(configured))]


def field_counts(rows: list[dict[str, Any]], config: Configuration, field: str) -> Counter[str]:
    """Stories per label; a dimension without stories shows 0 instead of disappearing."""
    labels = field_labels(config, field)
    counts: Counter[str] = Counter()
    if field == "dimension":
        counts.update({label: 0 for label in labels.values()})
    counts.update(labels.get(str(row[field]), str(row[field])) for row in rows)
    return counts


def filter_rows(
    rows: list[dict[str, Any]], config: Configuration, page: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return rows for the chosen periods and the same rows across every period for trends."""
    history = rows
    with st.expander("Bộ lọc dữ liệu"):
        columns = st.columns(3)
        for index, (field, label) in enumerate(FILTER_FIELDS):
            options = filter_options(rows, config, field)
            default = (
                sorted({str(row[field]) for row in rows if row["current"]})
                if field == "run_id"
                else []
            )
            choice = columns[index % 3].multiselect(
                label,
                options,
                default=default,
                format_func=partial(display_label, field_labels(config, field)),
                key=f"filter-{page}-{field}",
            )
            if choice:
                rows = [row for row in rows if str(row[field]) in choice]
                if field != "run_id":
                    history = [row for row in history if str(row[field]) in choice]
        if st.checkbox("Chỉ tin cần kiểm tra", key=f"review-{page}"):
            rows = [row for row in rows if row["flags"]]
            history = [row for row in history if row["flags"]]
    return rows, history


def render_header(page: str) -> None:
    # The keyed container is pinned below the Streamlit toolbar by dashboard.css.
    with st.container(key="page-header"):
        st.header(page)
        st.caption(PAGES[page])


def render_sidebar() -> str:
    """The sidebar holds the logo and grouped navigation only."""
    st.logo(str(design_assets() / "brand-mark.svg"), size="large")
    render_navigation_icons(NAVIGATION)
    render_navigation_groups(NAV_GROUPS)
    initial_page = st.query_params.get("page", "Giới thiệu")
    initial_page = LEGACY_PAGES.get(initial_page, initial_page)
    return str(
        st.sidebar.radio(
            "Chức năng",
            NAVIGATION,
            key="navigation",
            width="stretch",
            label_visibility="collapsed",
            index=NAVIGATION.index(initial_page) if initial_page in NAVIGATION else 0,
        )
    )


def render_overview(engine: Engine, rows: list[dict[str, Any]], config: Configuration) -> None:
    if not rows:
        empty_state(
            "Chưa có tin phù hợp để hiển thị",
            "Kiểm tra bộ lọc hoặc mở Vận hành để chạy pipeline. Scope chưa đạt giữ kỳ trước.",
        )
        return
    for column, label, value in zip(
        st.columns(4),
        ["Tin đã xuất bản", "Tin cần kiểm tra", "Quốc gia", "Scope có dữ liệu"],
        [
            len(rows),
            sum(bool(row["flags"]) for row in rows),
            len({row["country"] for row in rows}),
            len({row["domain_id"] for row in rows}),
        ],
        strict=True,
    ):
        column.metric(label, value)
    st.subheader("Phân bố tin đã xuất bản")
    with st.container(key="section-overview-charts", border=True):
        for column, (field, label) in zip(
            st.columns(3),
            [
                ("domain_id", "Theo scope"),
                ("dimension", "Theo chiều thông tin"),
                ("country", "Theo quốc gia"),
            ],
            strict=True,
        ):
            with column:
                st.markdown(f"**{label}**")
                bar_chart(field_counts(rows, config, field), "Số tin", limit=8)
    st.subheader("Tin nổi bật của kỳ")
    with st.container(key="section-overview-stories", border=True):
        note, reviewer = st.columns([3, 1], vertical_alignment="bottom")
        note.caption(
            "Ưu tiên tin được chọn theo xếp hạng hiện có, tối đa 5 tin mỗi scope. "
            "Đánh giá ngay trên thẻ; mở Chi tiết để đối chiếu nguồn."
        )
        sender = reviewer.text_input("Người phản hồi", key="overview_reviewer")
        for pack in config.domains:
            selected = [
                row for row in rows if row["domain_id"] == pack.domain_id and row["selected"]
            ][:5]
            if not selected:
                continue
            flagged = sum(bool(row["flags"]) for row in selected)
            st.markdown(
                f"#### {pack.name} · {len(selected)} tin"
                + (f" · {flagged} cần kiểm tra" if flagged else "")
            )
            for start in range(0, len(selected), CARDS_PER_ROW):
                columns = st.columns(CARDS_PER_ROW)
                for offset, row in enumerate(selected[start : start + CARDS_PER_ROW]):
                    with columns[offset]:
                        render_story_card(engine, row, config, sender, start + offset + 1)


def render_report(engine: Engine, rows: list[dict[str, Any]], config: Configuration) -> None:
    if not any(row["current"] for row in rows):
        empty_state(
            "Chưa có báo cáo để tải",
            "Chạy pipeline ở Vận hành và xem Kiểm tra xuất bản. Scope chưa đạt giữ kỳ cũ nếu có.",
        )
        return
    bundle = published_report(engine, config)
    st.subheader(f"Báo cáo đang hiển thị · {bundle.stories} tin")
    with st.container(key="section-report-download", border=True):
        st.dataframe(
            [
                {
                    "Scope": pack.name,
                    "Kỳ xuất bản": bundle.periods.get(pack.domain_id, "Chưa có kỳ đạt gate"),
                }
                for pack in config.domains
            ],
            hide_index=True,
            use_container_width=True,
        )
        left, right = st.columns(2)
        left.download_button(
            "Tải Excel · 2 sheet",
            bundle.workbook,
            bundle.filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            use_container_width=True,
        )
        right.download_button(
            "Tải email xem trước (.eml)",
            bundle.email,
            bundle.filename.replace(".xlsx", ".eml"),
            mime="message/rfc822",
            use_container_width=True,
        )
        st.caption(
            "File gồm kỳ hiện hành của từng scope, không dùng bộ lọc và không gửi email. "
            "Email xem trước không có người nhận và không chiếm lượt gửi của tuần. "
            "Email hằng tuần do job báo cáo gửi; SMTP lần đầu và người nhận cần được xác nhận."
        )


def main() -> None:
    st.set_page_config(page_title="BC02 | Market Trends", layout="wide")
    apply_theme()
    page = render_sidebar()
    render_header(page)
    if page == "Giới thiệu":
        render_about()
        render_system()
        return
    try:
        config = load_config()
        engine = engine_for()
        rows = published_rows(engine, False, include_history=True)
        periods = period_status(engine, False)
    except (OSError, ValueError, SQLAlchemyError):
        logger.exception("Dashboard initialization failed")
        st.error(
            "Không thể mở dữ liệu. Kiểm tra cấu hình, kết nối DB "
            "và khởi động lại bằng run.cmd dashboard để áp dụng migration."
        )
        st.stop()
    timezone = config.pipeline.timezone
    if page == "Hỏi đáp":
        render_chat(engine, config)
        return
    if page == "Kho bài đã cào":
        render_hub(DatabaseFlowData(engine, config), config)
        return
    if page == "Thu thập dữ liệu":
        data = DatabaseFlowData(engine, config)
        st.subheader("Chạy thu thập")
        with st.container(key="section-collection-run", border=True):
            render_collection_controls(engine, config)
            render_filter_controls(engine, config)
        results, inventory, sources = st.tabs(["Kết quả thu thập", "Kho đầu vào", "Nguồn"])
        with results, st.container(key="section-collection-results", border=True):
            render_collection_stats(data, timezone)
        with inventory, st.container(key="section-collection-inventory", border=True):
            render_inventory(data)
        with sources, st.container(key="section-collection-sources", border=True):
            render_sources(data)
        next_page("Tiếp tục xử lý AI", "Xử lý AI")
        return
    if page == "Xử lý AI":
        data = DatabaseFlowData(engine, config)
        st.subheader("Chạy xử lý AI")
        with st.container(key="section-processing-run", border=True):
            render_processing_controls(engine, config)
            render_embedding_setup(config)
        st.subheader("Kết quả xử lý AI")
        with st.container(key="section-processing-results", border=True):
            render_processing_stats(data, timezone)
        next_page("Xem kiểm tra xuất bản", "Kiểm tra xuất bản")
        return
    if page == "Kiểm tra xuất bản":
        st.caption(
            "Hệ thống tự kiểm tra sau bước AI. Trang này chỉ xem kết quả; "
            "scope chưa đạt tiếp tục giữ kỳ đã xuất bản trước đó."
        )
        render_scope_status(DatabaseFlowData(engine, config), timezone, detailed=True)
        next_page("Mở báo cáo đã xuất bản", "Báo cáo")
        return
    if page == "Vận hành":
        pipeline, logs = st.tabs(["Chạy pipeline", "Nhật ký"])
        with pipeline:
            data = DatabaseFlowData(engine, config)
            st.subheader("Một lượt chạy, từ nguồn đến báo cáo")
            with st.container(key="e2e-run", border=True):
                render_workflow_controls(engine, config)
                render_readiness(data)
            st.subheader("Tiến độ theo bước")
            with st.container(key="section-pipeline-progress", border=True):
                render_stage_overview(data)
            st.subheader("Kết quả xuất bản theo scope")
            render_scope_status(data, timezone)
        with logs:
            render_operations(engine, periods)
        return
    for item in periods:
        shown = (
            f"đang hiển thị kỳ tuần {item['shown_week']}"
            if item["shown_week"]
            else "chưa có kỳ nào được xuất bản"
        )
        if item["no_news"]:
            st.info(f"{item['name']}: tuần {item['latest_week']} không có tin mới; {shown}.")
        elif not item["published"]:
            st.warning(
                f"{item['name']}: kỳ tuần {item['latest_week']} chưa đạt publish gate; {shown}."
            )
    if page == "Báo cáo":
        render_report(engine, rows, config)
        return
    rows, history = filter_rows(rows, config, page)
    st.info(NOTICE)
    if page == "Danh sách tin":
        if rows:
            render_reader(engine, rows, config)
        else:
            empty_state(
                "Chưa có tin phù hợp để hiển thị",
                "Kiểm tra bộ lọc hoặc mở Vận hành để chạy pipeline. Scope chưa đạt giữ kỳ trước.",
            )
        return
    current, trends = st.tabs(["Kỳ hiện tại", "Xu hướng"])
    with current:
        render_overview(engine, rows, config)
    with trends:
        if history:
            render_trends(history)
        else:
            empty_state("Chưa có kỳ đã xuất bản", "Xu hướng cần ít nhất một kỳ đạt publish gate.")


if __name__ == "__main__":
    main()
