"""BC02 internal web app: operate the pipeline, review news and download reports."""

import logging
from collections import Counter
from functools import partial
from typing import Any

import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from bc02.config import Configuration, load_config
from bc02.dashboard.about import render_about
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
    render_publications,
    render_publish_gate,
    render_readiness,
    render_scope_overview,
    render_sources,
    render_stage_overview,
)
from bc02.dashboard.hub import render_hub
from bc02.dashboard.icons import render_navigation_icons
from bc02.dashboard.reports import published_report
from bc02.dashboard.repository import period_status, published_rows
from bc02.dashboard.stories import render_reader, render_story
from bc02.dashboard.theme import apply_theme, brand, empty_state, hero
from bc02.dashboard.views import render_operations, render_trends
from bc02.db.session import engine_for
from bc02.delivery.excel import NOTICE

# Pages that show AI summaries carry the same reminder as the Excel/email report.
AI_SUMMARY_PAGES = ("Tổng quan kỳ", "Danh sách tin")
logger = logging.getLogger(__name__)

PAGES = {
    "Giới thiệu": (
        "BC02 Market Trends",
        "Theo dõi xu hướng thị trường ở cữ và chăm sóc sau sinh từ các nguồn công khai đã duyệt.",
    ),
    "Kho bài đã cào": (
        "Hub quản lý bài đã cào",
        "Tìm kiếm, lọc và kiểm tra toàn bộ bài đã lưu từ các nguồn được duyệt.",
    ),
    "Tổng quan kỳ": (
        "Toàn cảnh thị trường",
        "Những tin nổi bật đã được kiểm chứng cho ở cữ và chăm sóc sau sinh.",
    ),
    "Thu thập dữ liệu": (
        "Thu thập và quản lý đầu vào",
        "Chạy thu thập, xem bài đã lưu và đối chiếu hiệu quả từng nguồn.",
    ),
    "Xử lý AI": (
        "Gộp tin và kiểm chứng nội dung",
        "Xử lý bài đã thu bằng AI, theo dõi số tin, lỗi và chi phí của lượt chạy.",
    ),
    "Kiểm tra xuất bản": (
        "Chất lượng trước khi xuất bản",
        "Xem điều kiện đạt hoặc bị giữ và kỳ đang hiển thị của từng scope.",
    ),
    "Danh sách tin": (
        "Thư viện thông tin",
        "Tìm kiếm, đối chiếu nguồn và phản hồi trên dữ liệu đã qua publish gate.",
    ),
    "Xu hướng": ("Quan sát xu hướng", "Theo dõi số tin theo chủ đề qua các kỳ đã xuất bản."),
    "Báo cáo": (
        "Báo cáo và bàn giao",
        "Tải Excel hai sheet và bản xem trước email từ cùng dữ liệu đang hiển thị.",
    ),
    "Vận hành": (
        "Điều hành luồng dữ liệu",
        "Chạy pipeline, theo dõi kết quả xuất bản và đối chiếu báo cáo hằng tuần.",
    ),
}


def navigate_to(page: str) -> None:
    """Update navigation before Streamlit constructs the sidebar widget on the next run."""
    st.session_state["navigation"] = page


def next_page(label: str, page: str) -> None:
    st.button(label, key=f"go-{page}", on_click=navigate_to, args=(page,))


def display_label(labels: dict[str, str], value: str) -> str:
    return labels.get(value, value)


def filter_rows(
    rows: list[dict[str, Any]], config: Configuration, page: str
) -> list[dict[str, Any]]:
    names = {pack.domain_id: pack.name for pack in config.domains}
    st.sidebar.divider()
    st.sidebar.caption("BỘ LỌC DỮ LIỆU")
    for field, label in [
        ("domain_id", "Scope"),
        ("run_id", "Kỳ"),
        ("dimension", "Chiều thông tin"),
        ("country", "Quốc gia"),
        ("language", "Ngôn ngữ gốc"),
        ("tier", "Tầng nguồn"),
    ]:
        options = sorted({str(row[field]) for row in rows})
        default = (
            sorted({str(row[field]) for row in rows if row["current"]})
            if field == "run_id" and page != "Xu hướng"
            else []
        )
        labels = (
            names
            if field == "domain_id"
            else config.pipeline.dimension_labels
            if field == "dimension"
            else {}
        )
        choice = st.sidebar.multiselect(
            label,
            options,
            default=default,
            format_func=partial(display_label, labels),
            key=f"filter-{page}-{field}",
        )
        if choice:
            rows = [row for row in rows if str(row[field]) in choice]
    if st.sidebar.checkbox("Cần kiểm tra", key=f"review-{page}"):
        rows = [row for row in rows if row["flags"]]
    return rows


def main() -> None:
    st.set_page_config(page_title="BC02 | Market Trends", layout="wide")
    apply_theme()
    render_navigation_icons(PAGES)
    with st.sidebar:
        brand()
    initial_page = st.query_params.get("page", "Giới thiệu")
    if initial_page == "Luồng E2E":
        initial_page = "Vận hành"
    page = st.sidebar.radio(
        "Chức năng",
        list(PAGES),
        key="navigation",
        width="stretch",
        index=list(PAGES).index(initial_page) if initial_page in PAGES else 0,
    )
    with st.sidebar.container(key="sidebar-footer"):
        st.caption("KHÔNG GIAN NỘI BỘ")
        st.write("Ở cữ & Chăm sóc sau sinh")
        st.caption("Dữ liệu thật · Xuất bản qua kiểm tra chất lượng")
    if page == "Giới thiệu":
        hero(*PAGES[page])
        st.header(page)
        with st.container(key="section-about", border=True):
            left, right = st.columns(2)
            with left:
                next_page("Mở Vận hành", "Vận hành")
            with right:
                next_page("Mở Tổng quan kỳ", "Tổng quan kỳ")
        render_about()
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
    hero(*PAGES[page])
    st.header(page)
    if page == "Kho bài đã cào":
        render_hub(DatabaseFlowData(engine, config), config)
        return
    if page == "Thu thập dữ liệu":
        data = DatabaseFlowData(engine, config)
        st.subheader("Chạy thu thập")
        with st.container(key="section-collection-run", border=True):
            render_collection_controls(engine, config)
        documents, stats, sources = st.tabs(["Bài đã thu", "Kết quả thu thập", "Danh sách nguồn"])
        with documents:
            st.subheader("Lọc dữ liệu đã cào")
            with st.container(key="section-collection-filter", border=True):
                render_filter_controls(engine, config)
            st.subheader("Kho dữ liệu đầu vào")
            with st.container(key="section-collection-inventory", border=True):
                render_inventory(data, config.pipeline.timezone)
        with stats:
            st.subheader("Kết quả thu thập")
            with st.container(key="section-collection-results", border=True):
                render_collection_stats(data, config.pipeline.timezone)
        with sources:
            st.subheader("Nguồn được cấu hình")
            with st.container(key="section-collection-sources", border=True):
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
            render_processing_stats(data, config.pipeline.timezone)
        next_page("Xem kiểm tra xuất bản", "Kiểm tra xuất bản")
        return
    if page == "Kiểm tra xuất bản":
        data = DatabaseFlowData(engine, config)
        st.caption(
            "Hệ thống tự kiểm tra sau bước AI. Trang này chỉ xem kết quả; "
            "scope chưa đạt tiếp tục giữ kỳ đã xuất bản trước đó."
        )
        st.subheader("Điều kiện xuất bản")
        with st.container(key="section-gate", border=True):
            render_publish_gate(data)
        st.subheader("Kỳ đang hiển thị")
        with st.container(key="section-publications", border=True):
            render_publications(data, config.pipeline.timezone)
            render_readiness(data)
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
            with st.container(key="section-pipeline-publication", border=True):
                render_scope_overview(data, config.pipeline.timezone)
                next_page("Mở báo cáo tuần", "Báo cáo")
            st.subheader("Làm việc theo từng chức năng")
            with st.container(key="section-pipeline-actions", border=True):
                next_page("Mở kho bài đã cào", "Kho bài đã cào")
                for column, target in zip(
                    st.columns(3),
                    ["Thu thập dữ liệu", "Xử lý AI", "Kiểm tra xuất bản"],
                    strict=True,
                ):
                    with column:
                        next_page(f"Mở {target.lower()}", target)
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
        current = [row for row in rows if row["current"]]
        if not current:
            empty_state(
                "Chưa có báo cáo để tải",
                "Chạy E2E và xem kết quả publish gate. Scope chưa đạt sẽ giữ kỳ cũ nếu có.",
            )
            return
        bundle = published_report(engine, config)
        first, second, third = st.columns(3)
        first.metric("Tin trong báo cáo", bundle.stories)
        second.metric("Scope có dữ liệu", len(bundle.periods))
        third.metric("Sheet trong Excel", 2)
        st.subheader("Báo cáo đang hiển thị")
        with st.container(key="section-report-download", border=True):
            st.caption(
                "File gồm kỳ hiện hành của từng scope. "
                "Bản tải xuống không dùng bộ lọc thư viện và không gửi email."
            )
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
                "Email xem trước không có người nhận. "
                "Việc tải file không chiếm lượt gửi email của tuần."
            )
            st.info(
                "Gửi email hằng tuần dùng job báo cáo hiện có. SMTP lần đầu và danh sách "
                "người nhận cần được xác nhận theo quy định dự án."
            )
        return
    rows = filter_rows(rows, config, page)
    if page in AI_SUMMARY_PAGES:
        st.info(NOTICE)
    if page == "Tổng quan kỳ":
        columns = st.columns(4)
        values = [
            len(rows),
            sum(bool(row["flags"]) for row in rows),
            len({row["country"] for row in rows}),
            len({row["domain_id"] for row in rows}),
        ]
        for column, label, value in zip(
            columns,
            ["Tin đã xuất bản", "Tin cần kiểm tra", "Quốc gia", "Scope có dữ liệu"],
            values,
            strict=True,
        ):
            column.metric(label, value)
    if not rows:
        empty_state(
            "Chưa có tin phù hợp để hiển thị",
            "Kiểm tra bộ lọc hoặc mở Vận hành để chạy pipeline và xem điều kiện xuất bản.",
        )
        st.write("Chưa có tin mới đạt publish gate. Scope giữ kỳ trước nếu có.")
        return
    if page == "Xu hướng":
        render_trends(rows)
    elif page == "Danh sách tin":
        render_reader(engine, rows, config)
    else:
        st.subheader("Phân bố tin đã xuất bản")
        with st.container(key="section-overview-charts", border=True):
            columns = st.columns(3)
            names = {pack.domain_id: pack.name for pack in config.domains}
            for column, field, label in zip(
                columns,
                ["domain_id", "dimension", "country"],
                ["Theo scope", "Theo chiều thông tin", "Theo quốc gia"],
                strict=True,
            ):
                column.caption(label)
                labels = (
                    names
                    if field == "domain_id"
                    else config.pipeline.dimension_labels
                    if field == "dimension"
                    else {}
                )
                column.bar_chart(
                    Counter(labels.get(str(row[field]), str(row[field])) for row in rows),
                )
        st.subheader("Tin nổi bật của kỳ")
        with st.container(key="section-overview-stories", border=True):
            st.caption("Ưu tiên tin được chọn theo xếp hạng hiện có, tối đa 5 tin mỗi scope.")
            sender = st.sidebar.text_input("Người phản hồi", key="overview_reviewer")
            for pack in config.domains:
                selected = [
                    row for row in rows if row["domain_id"] == pack.domain_id and row["selected"]
                ][:5]
                if selected:
                    st.subheader(pack.name)
                    for row in selected:
                        render_story(engine, row, config, sender)


if __name__ == "__main__":
    main()
