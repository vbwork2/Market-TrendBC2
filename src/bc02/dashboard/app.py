"""BC02 internal web app: operate the pipeline, review news and download reports."""

import logging
import os
from collections import Counter
from contextlib import nullcontext
from dataclasses import dataclass
from datetime import datetime
from functools import partial
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import streamlit as st
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from streamlit.delta_generator import DeltaGenerator

from bc02 import config as configuration
from bc02.adapters.clients import EmbeddingClient
from bc02.assistant.profile import create as create_profile
from bc02.chat.assistant import ChatModel
from bc02.config import Configuration
from bc02.dashboard import auth
from bc02.dashboard.about import render_about
from bc02.dashboard.admin_page import render_admin_sections
from bc02.dashboard.artifact_workspace import (
    ADMIN_PAGES,
    mark_navigation,
    render_artifact_workspace,
    render_workspace_status,
)
from bc02.dashboard.auth import logout, require_login
from bc02.dashboard.briefs import render_draft
from bc02.dashboard.charts import bar_chart, scope_chart
from bc02.dashboard.chat import render_chat
from bc02.dashboard.collection import (
    render_collection_controls,
    render_embedding_setup,
    render_filter_controls,
    render_processing_controls,
    render_workflow_controls,
)
from bc02.dashboard.data import DatabaseFlowData
from bc02.dashboard.discourse import render_discourse
from bc02.dashboard.entry import render_landing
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
from bc02.dashboard.market import render_market
from bc02.dashboard.overview import QUICK_PAGE, render_quick_overview
from bc02.dashboard.presentation import render_system
from bc02.dashboard.profile import (
    IDENTITY_NOTE,
    PROFILE_PAGE,
    current_user,
    reader_profile,
    render_personal_info,
    render_report_settings,
    render_user_profile,
    workspace_follows,
)
from bc02.dashboard.reports import published_report, report_week_options
from bc02.dashboard.repository import (
    PublicationRevision,
    period_status,
    publication_revision,
    published_rows,
    with_trails,
)
from bc02.dashboard.stories import (
    published_date,
    render_ranked_news,
    render_reader,
    render_story_grid,
)
from bc02.dashboard.theme import apply_theme, brand_mark, empty_state, metric_cards
from bc02.dashboard.time_display import period_label, period_labels
from bc02.dashboard.topics import paginate, render_topics, render_updates
from bc02.dashboard.views import render_delivery_status, render_operations, render_trends
from bc02.dashboard.watch import render_market_operations, render_watches
from bc02.dashboard.workspace import (
    DESCRIPTIONS,
    DIMENSION_PAGES,
    DISCOURSE_PAGE,
    PARENT,
    TREND_PAGE,
    VIEWS,
    available_sections,
    dimension_filter,
    render_stream_ranking,
    resolve,
    stream_filter,
)
from bc02.db.session import database_url, engine_for, fixture_database_url
from bc02.delivery.excel import NOTICE
from bc02.pipeline.entities import refresh_approved
from bc02.pipeline.topic_profiles import catalogue, changes
from bc02.pipeline.trends import week_range, week_start

# Pages that show AI summaries carry the same reminder as the Excel/email report.
AI_SUMMARY_PAGES = ("Tổng quan kỳ", "Danh sách tin")
READER_PAGES = (*AI_SUMMARY_PAGES, "Báo cáo")
logger = logging.getLogger(__name__)

# Each page has one heading (its name) and one short description.
PAGES = {
    "Tổng quan kỳ": "Tin nổi bật đã kiểm chứng và xu hướng chủ đề qua các kỳ đã xuất bản.",
    "Danh sách tin": "Tìm kiếm, đối chiếu nguồn và phản hồi trên tin đã qua publish gate.",
    "Hỏi đáp": "Hỏi về tin, xu hướng, so sánh kỳ và báo cáo đã xuất bản, kèm trích dẫn nguồn.",
    "Báo cáo": "Chọn kỳ đã xuất bản để xem email tổng hợp và tải báo cáo Excel.",
    "Vận hành": "Chạy toàn bộ pipeline, theo dõi tiến độ, nhật ký và giao báo cáo.",
    "Thu thập dữ liệu": "Chạy thu thập, xem phễu kết quả, kho đầu vào và nguồn đã duyệt.",
    "Xử lý AI": "Gộp tin, tóm tắt và kiểm chứng; theo dõi lỗi và chi phí của lượt chạy.",
    "Kiểm tra xuất bản": "Điều kiện đạt hoặc bị giữ và kỳ đang hiển thị của từng scope.",
    "Kho bài đã cào": "Tra cứu metadata mọi bài đã lưu từ nguồn được duyệt, trước khi xuất bản.",
    "Giới thiệu": "Phạm vi, chức năng, cấu hình đang áp dụng và tài liệu của BC02.",
}
# Old links and bookmarks open the page that now holds their content.
LEGACY_PAGES = {
    "Luồng E2E": "Vận hành",
    "Xu hướng": "Tổng quan kỳ",
    "Tài liệu hệ thống": "Giới thiệu",
    "Cài đặt": "Giới thiệu",
    "Hồ sơ của tôi": PROFILE_PAGE,
}
WORKSPACE_PAGES = {
    QUICK_PAGE: "Số liệu tuần, cập nhật mới và tin đang được nhắc nhiều trong các kỳ đã xuất bản.",
    "Cập nhật của tôi": "Theo dõi thay đổi có nguồn trong các chủ đề quan tâm.",
    "Chủ đề": "Tìm chủ đề, xem diễn biến, luồng thông tin và bằng chứng qua các kỳ.",
    "Số liệu thị trường": "Giá, quy mô, chính sách và dịch vụ đã kiểm chứng, so theo quốc gia.",
    "Bản tổng hợp": "Soạn bản nháp từ bằng chứng đã chọn và tải Markdown.",
    PROFILE_PAGE: "Cập nhật thông tin, mối quan tâm, nội dung theo dõi và người nhận báo cáo.",
}
PAGE_SECTIONS = {
    "Theo dõi thị trường": (
        QUICK_PAGE,
        "Tổng quan kỳ",
        "Danh sách tin",
        "Cập nhật của tôi",
        "Chủ đề",
        "Số liệu thị trường",
        PROFILE_PAGE,
    ),
    "Hỏi đáp & báo cáo": ("Hỏi đáp", "Bản tổng hợp", "Báo cáo"),
    "Vận hành hệ thống": (
        "Vận hành",
        "Thu thập dữ liệu",
        "Kho bài đã cào",
        "Xử lý AI",
        "Kiểm tra xuất bản",
        DISCOURSE_PAGE,
    ),
    "Tài liệu": ("Giới thiệu",),
}
NAV_GROUPS = tuple((section, len(pages)) for section, pages in PAGE_SECTIONS.items())
SIDEBAR_VARIANTS = {"inset": "Inset", "floating": "Floating", "sidebar": "Sidebar"}
SIDEBAR_LAYOUTS = {"expanded": "Mặc định", "compact": "Thu gọn", "full": "Toàn màn hình"}
# Use the native sidebar control to dismiss the drawer after mobile navigation.
MOBILE_DRAWER_SCRIPT = """
<script>
(() => {
    const root = document.documentElement;
    if (root.dataset.bc02DrawerReady) return;
    root.dataset.bc02DrawerReady = "true";

    function closeDrawer(event) {
        if (!matchMedia("(width < 768px)").matches || !(event.target instanceof Element)) return;
        const escape = event.type === "keydown" && event.key === "Escape";
        const destination = event.target.closest(
            '.st-key-navigation [data-testid="stRadioOption"], ' +
            '.st-key-navigation-rail button[data-testid^="stBaseButton-"]'
        );
        const backdrop = event.target.matches('[data-testid="stMain"]');
        if (event.type === "keydown" ? !escape : !(destination || backdrop)) return;
        if (document.querySelector('[role="dialog"]')) return;

        requestAnimationFrame(() => {
            const sidebar = document.querySelector(
                '[data-testid="stSidebar"][data-collapsed="false"]'
            );
            sidebar?.querySelector('[data-testid="stSidebarCollapseButton"] button')?.click();
        });
    }

    for (const type of ["click", "change", "keydown"]) {
        document.addEventListener(type, closeDrawer, true);
    }
})();
</script>
"""
# Fixture demo mode only opens pages that read published data.
DEMO_PAGES = (*READER_PAGES, "Hỏi đáp", *WORKSPACE_PAGES, DISCOURSE_PAGE, TREND_PAGE)
FILTER_FIELDS = (
    ("domain_id", "Scope"),
    ("run_id", "Kỳ"),
    ("dimension", "Chiều thông tin"),
    ("country", "Quốc gia"),
    ("language", "Ngôn ngữ gốc"),
    ("tier", "Tầng nguồn"),
)


@st.cache_resource(max_entries=4)
def dashboard_engine(database: str) -> Engine:
    return engine_for(database)


@st.cache_data(max_entries=8, show_spinner=False)
def published_reader_rows(
    database: str,
    revision: PublicationRevision,
    demo: bool = False,
    topic_workspace: bool = False,
    timezone: str = "",
    translation_settings: tuple[Any, ...] = (),
    source_roles_revision: int = 0,
) -> list[dict[str, Any]]:
    """Cache only published data, keyed by the database and its publication revision."""
    engine = dashboard_engine(database)
    rows = published_rows(engine, demo, include_history=True, evidence=topic_workspace)
    if topic_workspace:
        # Source order per story feeds the information-flow views; metadata only.
        with_trails(engine, rows)
    return rows


@st.cache_data(max_entries=8, show_spinner=False)
def reader_periods(
    database: str, revision: PublicationRevision, demo: bool, timezone: str, week: str
) -> list[dict[str, Any]]:
    return period_status(dashboard_engine(database), demo)


def reader_data(
    database: str,
    revision: PublicationRevision,
    demo: bool,
    product: bool,
    timezone: str,
    translation_settings: tuple[Any, ...],
    source_roles_revision: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rows = published_reader_rows(
        database, revision, demo, product, timezone, translation_settings, source_roles_revision
    )
    week = week_start(datetime.now(ZoneInfo(timezone)).date())
    return rows, reader_periods(database, revision, demo, timezone, week)


def navigate_to(page: str, *, reopen: bool = False) -> None:
    """Select the view before Streamlit renders navigation on the next run."""
    if reopen:
        page = st.session_state.get(f"view-of-{page}", page)
    if page != PROFILE_PAGE:
        st.session_state.pop("return_to_pending_chat", None)
    if page == PROFILE_PAGE:
        st.session_state[f"mine-section-{page}"] = "Thông tin cá nhân"
    st.session_state["active_page"] = page
    st.query_params["page"] = page
    # The approved workspace follows a server-side page change once, then its own links.
    mark_navigation()


def sync_sidebar_page(reopen: bool = False) -> None:
    navigate_to(st.session_state["navigation"], reopen=reopen)


def toggle_sidebar() -> None:
    st.session_state["sidebar_compact"] = not st.session_state.get("sidebar_compact", False)


def close_layout_settings() -> None:
    st.session_state["workspace_layout_open"] = False


def reset_workspace_layout() -> None:
    st.session_state["workspace_sidebar_variant"] = "inset"
    st.session_state["workspace_collapse_mode"] = "compact"
    st.session_state["sidebar_compact"] = False


@st.dialog("Bố cục giao diện", width="small", on_dismiss=close_layout_settings)
def layout_settings(variant: str, layout: str) -> None:
    with st.container(key="workspace-layout-options"):
        chosen_variant = st.radio(
            "Kiểu thanh bên",
            tuple(SIDEBAR_VARIANTS),
            index=tuple(SIDEBAR_VARIANTS).index(variant),
            format_func=SIDEBAR_VARIANTS.__getitem__,
            horizontal=True,
            key=f"sidebar-variant-{variant}",
            width="stretch",
        )
        chosen_layout = st.radio(
            "Chế độ hiển thị",
            tuple(SIDEBAR_LAYOUTS),
            index=tuple(SIDEBAR_LAYOUTS).index(layout),
            format_func=SIDEBAR_LAYOUTS.__getitem__,
            horizontal=True,
            key=f"sidebar-layout-{layout}",
            width="stretch",
        )
        if st.button("Đặt lại", key="reset-workspace-layout", type="primary", width="stretch"):
            reset_workspace_layout()
            st.rerun()
        if (chosen_variant, chosen_layout) != (variant, layout):
            st.session_state["workspace_sidebar_variant"] = chosen_variant
            st.session_state["sidebar_compact"] = chosen_layout != "expanded"
            if chosen_layout != "expanded":
                st.session_state["workspace_collapse_mode"] = chosen_layout
            st.rerun()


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


def period_options(rows: list[dict[str, Any]], timezone: str) -> dict[str, str]:
    """Order snapshots by period and distinguish runs with the same displayed timestamp."""
    timestamps = {row["run_id"]: (row["period_at"], row["period_executed_at"]) for row in rows}
    dates = {
        run: timestamps[run][0] for run in sorted(timestamps, key=lambda r: (*timestamps[r], r))
    }
    return dict(reversed(period_labels(dates, timezone).items()))


def filter_rows(
    rows: list[dict[str, Any]], config: Configuration, page: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return rows for the chosen periods and the same rows across every period for trends."""
    history = rows
    periods = period_options(rows, config.pipeline.timezone)
    available_rows = rows
    confirm = page == "Danh sách tin"
    with (
        st.popover("Bộ lọc dữ liệu"),
        st.form(f"reader-filters-{page}") if confirm else nullcontext(),
    ):
        columns = st.columns(2)
        for index, (field, label) in enumerate(FILTER_FIELDS):
            if field == "run_id":
                available = {row["run_id"] for row in available_rows}
                current = {row["run_id"] for row in available_rows if row["current"]}
                options = [run for run in periods if run in available]
                default = [run for run in options if run in current]
                labels = periods
            else:
                options = filter_options(available_rows, config, field)
                default = []
                labels = field_labels(config, field)
            choice = columns[index % 2].multiselect(
                label,
                options,
                default=default,
                format_func=partial(display_label, labels),
                key=f"filter-{page}-{field}",
            )
            if choice:
                rows = [row for row in rows if str(row[field]) in choice]
                if field != "run_id":
                    history = [row for row in history if str(row[field]) in choice]
        if st.checkbox("Chỉ tin Tiêu điểm", key=f"review-{page}"):
            rows = [row for row in rows if row["flags"]]
            history = [row for row in history if row["flags"]]
        if confirm:
            dates = st.date_input("Khoảng ngày đăng", value=[], key="reader_date_range")
            if isinstance(dates, tuple) and len(dates) == 2:
                first, last = (day.isoformat() for day in dates)
                rows = [row for row in rows if first <= published_date(row) <= last]
            st.form_submit_button("Áp dụng bộ lọc", key=f"apply-filters-{page}")
    return rows, history


@st.dialog("Chuyển đến trang", width="small")
def page_picker(pages: tuple[str, ...], reopen: bool = False) -> None:
    selected = st.selectbox(
        "Tên trang BC02",
        pages,
        index=None,
        placeholder="Nhập tên trang…",
    )
    if selected:
        navigate_to(selected, reopen=reopen)
        st.rerun()


def pick_view(key: str) -> None:
    navigate_to(st.session_state[key])


def render_header(
    page: str, pages: tuple[str, ...], views: tuple[str, ...] = ()
) -> DeltaGenerator | None:
    top = PARENT.get(page) if views else None
    description = (
        DESCRIPTIONS[top]
        if top
        else "Gán nhãn và đối chiếu nhận định đã kiểm chứng trong nghiên cứu PV-03."
        if page == DISCOURSE_PAGE
        else WORKSPACE_PAGES.get(page) or PAGES[page]
    )
    filters = None
    compact = st.session_state.get("sidebar_compact", False)
    variant = st.session_state.get("workspace_sidebar_variant", "inset")
    layout = st.session_state.get("workspace_collapse_mode", "compact") if compact else "expanded"
    with st.container(key="page-header", gap="small"):
        with st.container(
            key="workspace-toolbar", horizontal=True, gap="small", vertical_alignment="center"
        ):
            st.button(
                "Mở rộng" if compact else "Thu gọn",
                key="sidebar-toggle",
                icon=":material/left_panel_close:",
                shortcut="Ctrl+B",
                on_click=toggle_sidebar,
            )
            st.html(
                f'<span class="workspace-shell" data-layout="{variant}" '
                f'data-sidebar="{layout}" aria-hidden="true"></span>',
                width="content",
            )
            if page == "Tổng quan kỳ":
                with st.container(key="workspace-top-links", horizontal=True, gap="small"):
                    for entry in (*AI_SUMMARY_PAGES, "Hỏi đáp", "Báo cáo"):
                        st.button(
                            entry,
                            key=f"workspace-link-{entry}",
                            type="tertiary",
                            on_click=navigate_to,
                            args=(entry,),
                        )
            if st.button(
                "Tìm trang",
                key="workspace-page-picker",
                icon=":material/search:",
                shortcut="Ctrl+K",
            ):
                close_layout_settings()
                page_picker(pages, reopen=bool(views))
            if st.button(
                "Bố cục", key="workspace-settings", icon=":material/settings:", type="tertiary"
            ):
                st.session_state["workspace_layout_open"] = True
            if st.session_state.get("workspace_layout_open", False):
                layout_settings(variant, layout)
        if page == "Tổng quan kỳ":
            title, actions = st.columns([3, 2], vertical_alignment="center")
            with (
                actions,
                st.container(
                    horizontal=True,
                    gap="small",
                    horizontal_alignment="right",
                    vertical_alignment="center",
                ),
            ):
                filters = st.container(width="content")
                st.button(
                    "Mở báo cáo",
                    key="overview_report",
                    type="primary",
                    on_click=navigate_to,
                    args=("Báo cáo",),
                )
        else:
            title = st.container(gap="xsmall")
        with title:
            st.header(top or page)
            st.caption(description)
            if len(views) > 1:
                st.segmented_control(
                    "Mục trong trang",
                    views,
                    default=page,
                    required=True,
                    key=f"views-{page}",
                    on_change=pick_view,
                    args=(f"views-{page}",),
                    label_visibility="collapsed",
                )
    return filters


def render_sidebar(
    topic_workspace: bool,
    discourse_review: bool,
    personal_assistant: bool = False,
    start_page: str = "Giới thiệu",
    draw: bool = True,
    *,
    allow_admin: bool,
) -> tuple[str, tuple[str, ...], tuple[str, ...]]:
    """Open any available page directly and keep existing entry links working.

    With draw=False only the page is resolved: the approved workspace draws its own navigation,
    so the native sidebar never appears, not even for one frame.
    """
    if draw:
        st.sidebar.html(
            f'<div class="sidebar-brand">{brand_mark()}'
            "<span><b>Market Trends</b><small>BC02 · Maternity &amp; Care</small></span></div>"
            + MOBILE_DRAWER_SCRIPT,
            unsafe_allow_javascript=True,
        )
    available = set(PAGES)
    if topic_workspace:
        available.update(WORKSPACE_PAGES)
        if not personal_assistant:
            available.discard(PROFILE_PAGE)
        if discourse_review:
            available.add(DISCOURSE_PAGE)
        available.add(TREND_PAGE)
    if not allow_admin:
        available.difference_update(ADMIN_PAGES)
    if topic_workspace:
        return render_workspace_sidebar(available, start_page, draw)
    sections = {
        section: kept
        for section, pages in PAGE_SECTIONS.items()
        if (kept := tuple(page for page in pages if page in available))
    }
    page_sections = {page: section for section, pages in sections.items() for page in pages}
    initial = st.query_params.get("page", start_page)
    initial_page = LEGACY_PAGES.get(initial, initial)
    if initial_page in sections:
        initial_page = sections[initial_page][0]
    previous = st.session_state.get("sidebar_page", initial_page)
    page: str = st.session_state.pop("active_page", previous)
    if page not in page_sections:
        page = "Tổng quan kỳ"
    if initial == "Xu hướng" and "sidebar_page" not in st.session_state:
        st.session_state.setdefault("overview_tab", "Xu hướng")
    st.session_state["sidebar_page"] = page
    render_navigation_icons(page_sections)
    if st.session_state.get("sidebar_compact", False):
        positions = {entry: index for index, entry in enumerate(page_sections)}
        with st.sidebar.container(key="navigation-rail", gap="small"):
            for group, (section, pages) in enumerate(sections.items()):
                with st.container(key=f"rail-group-{group}", gap=None):
                    st.html(f'<span class="rail-group-heading">{escape(section)}</span>')
                    for entry in pages:
                        st.button(
                            entry,
                            key=f"rail-entry-{positions[entry]}",
                            help=entry,
                            type="secondary" if entry == page else "tertiary",
                            width="stretch",
                            on_click=navigate_to,
                            args=(entry,),
                        )
    else:
        render_navigation_groups([(name, len(pages)) for name, pages in sections.items() if pages])
        if st.session_state.get("navigation") != page:
            st.session_state["navigation"] = page
        st.sidebar.radio(
            "Trang làm việc",
            tuple(page_sections),
            key="navigation",
            index=None,
            width="stretch",
            on_change=sync_sidebar_page,
            label_visibility="collapsed",
        )
    return page, tuple(page_sections), ()


def render_workspace_sidebar(
    available: set[str], start_page: str, draw: bool = True
) -> tuple[str, tuple[str, ...], tuple[str, ...]]:
    """Open workspace pages and resolve older links to their current views."""
    sections = available_sections(available)
    pages = {top: views for tops in sections.values() for top, views in tops.items()}
    initial = st.query_params.get("page", start_page)
    opened = resolve(initial, pages) or resolve(LEGACY_PAGES.get(initial, ""), pages)
    requested = st.session_state.pop("active_page", None)
    page = (
        (resolve(requested, pages) if requested else None)
        or (opened if not draw else None)
        or st.session_state.get("sidebar_page")
        or opened
    )
    if page not in PARENT or PARENT[page] not in pages or page not in pages[PARENT[page]]:
        page = pages[next(iter(pages))][0]
    top = PARENT[page]
    st.session_state["sidebar_page"] = page
    st.session_state[f"view-of-{top}"] = page
    tops = tuple(pages)
    if not draw:
        return page, tops, pages[top]
    render_navigation_icons(
        top if top in ("Tôi", "Trợ lý") else "Chủ đề" if leaves[0] == TREND_PAGE else leaves[0]
        for top, leaves in pages.items()
    )
    if st.session_state.get("sidebar_compact", False):
        with st.sidebar.container(key="navigation-rail", gap="small"):
            for group, (section, entries) in enumerate(sections.items()):
                with st.container(key=f"rail-group-{group}", gap=None):
                    st.html(f'<span class="rail-group-heading">{escape(section)}</span>')
                    for entry in entries:
                        st.button(
                            entry,
                            key="profile-nav"
                            if entry == PROFILE_PAGE
                            else f"rail-entry-{tops.index(entry)}",
                            help=entry,
                            type="secondary" if entry == top else "tertiary",
                            width="stretch",
                            on_click=navigate_to,
                            args=(entry,),
                            kwargs={"reopen": True},
                        )
    else:
        render_navigation_groups([(name, len(entries)) for name, entries in sections.items()])
        if st.session_state.get("navigation") != top:
            st.session_state["navigation"] = top
        st.sidebar.radio(
            "Trang làm việc",
            tops,
            key="navigation",
            index=None,
            width="stretch",
            on_change=sync_sidebar_page,
            args=(True,),
            label_visibility="collapsed",
        )
    if PROFILE_PAGE in available:
        st.sidebar.button(
            st.session_state.get("account_display")
            or st.session_state.get("account_name")
            or "Người dùng",
            key="sidebar-account",
            on_click=navigate_to,
            args=(PROFILE_PAGE,),
        )
    return page, tops, pages[top]


def render_overview(engine: Engine, rows: list[dict[str, Any]], config: Configuration) -> None:
    if not rows:
        empty_state(
            "Chưa có tin phù hợp để hiển thị",
            "Kiểm tra bộ lọc hoặc mở Vận hành để chạy pipeline. Scope chưa đạt giữ kỳ trước.",
        )
        st.info(NOTICE)
        return
    coverage = {row["domain_id"] for row in rows}
    metric_cards(
        [
            ("Tin đã xuất bản", len(rows)),
            ("Tin Tiêu điểm", sum(bool(row["flags"]) for row in rows)),
            (
                "Quốc gia xác định",
                len({row["country"] for row in rows if row["country"] != "[Chưa có thông tin]"}),
            ),
            ("Scope có tin trong bộ lọc", f"{len(coverage)}/{len(config.domains)}"),
        ]
    )
    with st.container(key="overview-panels"):
        left, right = st.columns([7, 5])
        with left, st.container(key="section-overview-scopes", border=True):
            st.subheader("Tin đã xuất bản theo scope")
            st.caption("Số tin trong kỳ và phạm vi đang chọn.")
            counts = field_counts(rows, config, "domain_id")
            scope_chart({pack.name: counts[pack.name] for pack in config.domains})
        with right, st.container(key="section-overview-ranked", border=True):
            st.subheader("Tin nổi bật")
            st.caption("Các tin được chọn có điểm xếp hạng cao nhất.")
            render_ranked_news(rows, config)

    st.info(NOTICE)
    with st.expander("Chi tiết phân bố và kỳ báo cáo"):
        shown_periods = list(period_options(rows, config.pipeline.timezone).values())
        st.caption(" · ".join(shown_periods))
        countries, dimensions, sources = st.columns(3)
        with countries:
            st.markdown("**Theo quốc gia**")
            bar_chart(field_counts(rows, config, "country"), "Số tin", limit=8)
        with dimensions:
            st.markdown("**Theo chiều thông tin**")
            bar_chart(field_counts(rows, config, "dimension"), "Số tin")
        with sources:
            hosts: Counter[str] = Counter()
            for row in rows:
                hosts.update({host for url in row["links"] if (host := urlsplit(url).hostname)})
            st.markdown("**Theo tên miền nguồn**")
            st.caption("Tối đa 8 tên miền. Mỗi tin được đếm một lần tại mỗi tên miền đã dẫn.")
            bar_chart(dict(hosts.most_common(8)), "Số tin")
    with st.expander("Xem và phản hồi tin nổi bật theo scope"):
        note, reviewer = st.columns([3, 1], vertical_alignment="bottom")
        note.caption(
            "Ưu tiên tin được chọn theo xếp hạng hiện có, tối đa 5 tin mỗi scope. "
            "Đánh giá ngay trên thẻ; mở Chi tiết để đối chiếu nguồn."
        )
        dashboard = config.pipeline.dashboard
        sender = (
            current_user() if dashboard.topic_workspace and dashboard.personal_assistant else ""
        )
        if sender:
            reviewer.text(f"Người phản hồi · {sender}")
        else:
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
                + (f" · {flagged} tin Tiêu điểm" if flagged else "")
            )
            render_story_grid(engine, selected, config, sender)


def render_report(
    engine: Engine,
    rows: list[dict[str, Any]],
    config: Configuration,
    *,
    topic_preview: bool = False,
    demo: bool = False,
    approved: bool = False,
) -> None:
    dashboard = config.pipeline.dashboard
    if dashboard.topic_workspace and dashboard.personal_assistant and current_user() == "admin":
        profile = reader_profile(engine)
        if profile and profile.report_audience:
            st.text(f"Người đọc theo hồ sơ · {profile.report_audience}")
        if profile and profile.report_group:
            st.text(f"Nhóm email theo hồ sơ · {profile.report_group}")
        if message := st.session_state.pop("report_notice", None):
            st.success(message)
        with st.expander("Cài đặt người nhận"):
            if profile:
                render_report_settings(engine, current_user(), profile)
            else:
                st.button("Mở thông tin cá nhân", on_click=navigate_to, args=(PROFILE_PAGE,))
    if not rows:
        empty_state(
            "Chưa có báo cáo để tải",
            "Chạy pipeline ở Vận hành và xem Kiểm tra xuất bản. Scope chưa đạt giữ kỳ cũ nếu có.",
        )
        return
    options = report_week_options(rows)
    if approved:
        selected = st.session_state.get("report_week")
        week = selected if selected in options else options[0]
    else:
        week = st.selectbox(
            "Kỳ báo cáo",
            options,
            format_func=lambda value: f"Tuần {week_range(value)}" if value else "Kỳ hiện hành",
            key="report_week",
        )
    bundle = published_report(engine, config, week=week or None, snapshots=rows, demo=demo)
    title = f"Tuần {week_range(week)}" if week else "Kỳ hiện hành"
    st.subheader(title)
    metric_cards([("Tin trong báo cáo", bundle.stories), ("Scope có báo cáo", len(bundle.periods))])
    with st.container(key="section-report-download", border=True):
        st.dataframe(
            [
                {
                    "Scope": pack.name,
                    "Kỳ xuất bản (giờ Việt Nam)": period_label(
                        bundle.period_dates[pack.domain_id], config.pipeline.timezone
                    ),
                }
                for pack in config.domains
                if pack.domain_id in bundle.period_dates
            ],
            hide_index=True,
            use_container_width=True,
        )
        left, right = st.columns(2)
        left.download_button(
            "Tải Excel · 3 sheet",
            bundle.workbook,
            bundle.filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            on_click="ignore",
            type="primary",
            use_container_width=True,
        )
        right.download_button(
            "Tải email xem trước (.eml)",
            bundle.email,
            bundle.filename.replace(".xlsx", ".eml"),
            mime="message/rfc822",
            on_click="ignore",
            use_container_width=True,
        )
    if current_user() == "admin":
        render_delivery_status(engine, demo=demo, week=week, periods=bundle.periods)
    st.subheader("Xem trước email tổng hợp")
    st.caption("Bản xem trước không gửi email hoặc ghi nhận lượt gửi.")
    with st.container(key="section-report-email", border=True):
        st.html(
            f'<div class="report-email-subject"><strong>Tiêu đề</strong> '
            f'{escape(bundle.subject)}</div><div class="report-email-body">'
            f"{escape(bundle.email_body.rstrip())}</div>"
        )
    if topic_preview:
        selected = [row for row in rows if bundle.periods.get(row["domain_id"]) == row["run_id"]]
        with st.expander("Chủ đề và thay đổi trong kỳ"):
            delta = changes(rows, catalogue(config).values(), selected)
            if not delta:
                st.caption("Chưa ghi nhận thay đổi trong các snapshot của báo cáo.")
            for item in paginate(
                delta, "report-topic-page", config.pipeline.dashboard.stories_per_page
            ):
                st.caption(f"{item.topic.scope_name} · {item.topic.name} · {item.kind}")
                st.text(item.row["summary"])
                for number, url in enumerate(item.row["links"], 1):
                    st.link_button(f"Mở nguồn {number}", url)
        st.caption(NOTICE)


def main(fixture_clients: tuple[ChatModel, EmbeddingClient] | None = None) -> None:
    st.set_page_config(
        page_title="BC02 | Market Trends", layout="wide", initial_sidebar_state="auto"
    )
    apply_theme()
    if not auth.authenticated_user() and not (
        st.query_params.get("view") == "login"
        or st.query_params.get("page")
        or st.query_params.get("layout") == "native"
    ):
        render_landing()
        return
    demo = os.getenv("BC02_FIXTURE_DEMO") == "1"
    resolve_database = fixture_database_url if demo else database_url
    user = require_login(lambda: dashboard_engine(resolve_database()))
    if not user:
        return
    try:
        config = configuration.load_config()
    except (OSError, ValueError):
        st.error("Không thể đọc cấu hình BC02.")
        st.button("Đăng xuất", key="error-logout", on_click=logout)
        return
    product = config.pipeline.dashboard.topic_workspace
    if demo and not product:
        st.info("Bật workspace chủ đề để mở chế độ fixture.")
        st.button("Đăng xuất", key="error-logout", on_click=logout)
        return
    review = product and config.pipeline.dashboard.discourse_review
    personal = product and config.pipeline.dashboard.personal_assistant
    quick = product and config.pipeline.dashboard.start_page == "quick_overview"
    # The approved workspace replaces the native sidebar and header on every page.
    approved = product and st.query_params.get("layout") != "native"
    workspace_status = render_workspace_status() if approved else None
    page, pages, views = render_sidebar(
        product,
        review,
        personal,
        QUICK_PAGE if quick else "Giới thiệu",
        draw=not approved,
        allow_admin=user == "admin",
    )
    if not approved and not personal:
        st.sidebar.button("Đăng xuất", key="sidebar-logout", on_click=logout)
    # Keep the selected tab or report week while its widget is off-screen.
    for owner, key in (
        ("Cập nhật của tôi", "update_date_picker"),
        ("Báo cáo", "report_week"),
        ("Thu thập dữ liệu", "collection_tab"),
        ("Vận hành", "operations_tab"),
        ("Tổng quan kỳ", "overview_tab"),
    ):
        if page != owner and key in st.session_state:
            st.session_state[key] = st.session_state[key]
    for key in (
        "update_mode",
        "update_scope",
        "update_topics",
        "update_country",
        "update_page",
        "topic_search",
        "topic_scope",
        "catalogue_page",
        "brief_title",
        "brief_note",
    ):
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]
    if personal:
        for key in ("update_kind", "market_scope", "market_kind", "market_country"):
            if key in st.session_state:
                st.session_state[key] = st.session_state[key]
    overview_filters = None if approved else render_header(page, pages, views)
    if page == "Giới thiệu" and not approved:
        render_about([pack.name for pack in config.domains])
        if personal:
            st.caption(IDENTITY_NOTE)
        render_system()
        return
    try:
        database = resolve_database()
        engine = dashboard_engine(database)
        # Entities readers added from the chatbot join config/entities.yaml for this run.
        refresh_approved(engine)
        if personal:
            create_profile(engine, user)
            profile = reader_profile(engine)
            if profile is not None:
                st.session_state.setdefault("account_name", profile.full_name)
                st.session_state.setdefault("account_display", profile.display_name)
        rows, periods = (
            reader_data(
                database,
                publication_revision(engine, demo=demo),
                demo,
                product,
                config.pipeline.timezone,
                (config.pipeline.country_aliases, config.pipeline.translation.foreign_terms),
                Path("config/discourse.yaml").stat().st_mtime_ns if product else 0,
            )
            if page in READER_PAGES
            or page in WORKSPACE_PAGES
            or page in (DISCOURSE_PAGE, TREND_PAGE)
            # Chat answers in the workspace show verified facts and follow-ups from these rows.
            or (product and page == "Hỏi đáp")
            # The approved workspace draws its reading pages from these rows on every page.
            or approved
            else ([], [])
        )
        native = (
            render_artifact_workspace(rows, periods, engine, config, demo, navigate_to, page)
            if approved
            else None
        )
    except (OSError, ValueError, SQLAlchemyError):
        logger.exception("Dashboard initialization failed")
        if workspace_status is not None:
            workspace_status.empty()
        st.error(
            "Không thể mở dữ liệu. Kiểm tra cấu hình, kết nối DB "
            "và khởi động lại bằng run.cmd dashboard để áp dụng migration."
        )
        st.button("Đăng xuất", key="error-logout", on_click=logout)
        st.stop()
    context = PageContext(config, demo, product, personal, engine, rows, periods, fixture_clients)
    if not approved:
        render_page(page, context, overview_filters)
        return
    if native is None:
        return
    # Streamlit actions follow the workspace page header.
    if native in ADMIN_PAGES:
        if user == "admin" and not demo:
            render_admin_sections(
                engine, config, rows, demo=demo, review=review, active_page=native
            )
    else:
        render_page(native, context, None, approved=True)


@dataclass(frozen=True)
class PageContext:
    """Everything a native page needs after the configuration and data are loaded."""

    config: Configuration
    demo: bool
    product: bool
    personal: bool
    engine: Engine
    rows: list[dict[str, Any]]
    periods: list[dict[str, Any]]
    fixture_clients: tuple[ChatModel, EmbeddingClient] | None


def render_page(
    page: str,
    context: PageContext,
    overview_filters: DeltaGenerator | None,
    approved: bool = False,
) -> None:
    """Draw one native page; the approved workspace calls it below its own page header."""
    config, demo, product, personal = (
        context.config,
        context.demo,
        context.product,
        context.personal,
    )
    engine, rows, periods = (
        context.engine,
        context.rows,
        context.periods,
    )
    fixture_clients = context.fixture_clients
    if (
        page == PROFILE_PAGE
        and current_user()
        and st.session_state.pop("return_to_pending_chat", False)
    ):
        if st.session_state.get("chat_suggestion"):
            navigate_to("Hỏi đáp")
            st.rerun()
    timezone = config.pipeline.timezone
    if demo:
        if not approved:
            st.warning("Dữ liệu fixture · Demo cục bộ")
        if page not in DEMO_PAGES:
            st.info("Chế độ fixture chỉ mở các trang đọc.")
            return
    if page == DISCOURSE_PAGE:
        render_discourse(rows, config)
        return
    if personal and page in (PROFILE_PAGE, "Cập nhật của tôi"):
        with st.container(key="my-workspace"):
            if message := st.session_state.pop("profile_notice", None):
                st.success(message)
            sections = ["Cập nhật", "Câu hỏi", "Hồ sơ", "Thông tin cá nhân"]
            section_key = f"mine-section-{page}"
            st.session_state.setdefault(
                section_key, "Thông tin cá nhân" if page == PROFILE_PAGE else "Cập nhật"
            )
            with st.container(key="my-navigation"):
                section = st.segmented_control(
                    "Tôi",
                    sections,
                    key=section_key,
                    label_visibility="collapsed",
                    required=True,
                )
            if section == "Thông tin cá nhân":
                render_personal_info(engine, config)
            elif section == "Hồ sơ":
                render_user_profile(engine, config, rows)
            elif section == "Câu hỏi":
                if current_user():
                    render_watches(engine, rows, navigate_to)
                else:
                    st.info("Đăng nhập để xem câu hỏi đang theo dõi.")
            else:
                follows = workspace_follows(
                    config, engine.url.render_as_string(hide_password=False)
                )

                def manage(tab: str) -> None:
                    st.session_state[section_key] = "Hồ sơ"
                    st.session_state["profile-tabs"] = tab

                render_updates(
                    rows,
                    periods,
                    config,
                    follows.for_profile(current_user()),
                    navigate_to,
                    engine,
                    show_watches=False,
                    manage=manage,
                )

        return
    assistant_engine = engine if personal else None
    if product and PARENT.get(page) in DIMENSION_PAGES:
        rows = dimension_filter(rows, config, "view-dimension")
    if page == TREND_PAGE:
        if rows:
            render_trends(rows)
        else:
            empty_state("Chưa có kỳ đã xuất bản", "Xu hướng cần ít nhất một kỳ đạt publish gate.")
        st.info(NOTICE)
        return
    if page == QUICK_PAGE:
        render_quick_overview(rows, config, navigate_to, assistant_engine, engine=engine)
        return
    if page in ("Cập nhật của tôi", "Chủ đề"):
        database = engine.url.render_as_string(hide_password=False)
        follows = workspace_follows(config, database).for_profile(
            current_user() if personal else ""
        )
        if page == "Cập nhật của tôi":
            render_updates(rows, periods, config, follows, navigate_to, assistant_engine)
        else:
            render_topics(rows, config, follows, navigate_to, assistant_engine)
        return
    if page == "Số liệu thị trường":
        render_market(rows, config, navigate_to, assistant_engine)
        return
    if page == "Bản tổng hợp":
        render_draft(rows, config, assistant_engine)
        return
    if page == "Hỏi đáp":
        render_chat(
            engine,
            config,
            rows=rows,
            demo=demo,
            fixture_clients=fixture_clients if demo else None,
            navigate=navigate_to,
        )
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
        results, inventory, sources = st.tabs(
            ["Kết quả thu thập", "Kho đầu vào", "Nguồn"], key="collection_tab", on_change="rerun"
        )
        if results.open:
            with results, st.container(key="section-collection-results", border=True):
                render_collection_stats(data, timezone)
        elif inventory.open:
            with inventory, st.container(key="section-collection-inventory", border=True):
                render_inventory(data)
        elif sources.open:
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
        pipeline, logs = st.tabs(
            ["Chạy pipeline", "Nhật ký"], key="operations_tab", on_change="rerun"
        )
        if pipeline.open:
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
                render_market_operations(engine, config)
        elif logs.open:
            with logs:
                render_operations(engine, period_status(engine, False), timezone)
        return
    for item in periods:
        shown = (
            f"đang hiển thị {period_label(item['shown_at'], timezone)}"
            if item["shown_at"]
            else "chưa có kỳ nào được xuất bản"
        )
        if item["no_news"]:
            st.info(
                f"{item['name']} · Tuần {week_range(item['latest_week'])} không có tin mới. "
                f"Dashboard {shown}."
            )
        elif not item["published"]:
            st.warning(
                f"{item['name']} · {period_label(item['latest_at'], timezone)} "
                f"chưa đạt publish gate. Dashboard {shown}."
            )
    if page == "Báo cáo":
        render_report(engine, rows, config, topic_preview=product, demo=demo, approved=approved)
        return
    if page == "Danh sách tin":
        with st.container(key="reader-toolbar", horizontal=True, vertical_alignment="center"):
            query = st.text_input(
                "Tìm trong tin đã xuất bản",
                key="story_search",
                placeholder="Tìm tiêu đề, tóm tắt hoặc quốc gia…",
                label_visibility="collapsed",
                width=300,
            )
            order = st.selectbox(
                "Sắp xếp",
                ["Điểm cao nhất", "Mới nhất", "Tiêu điểm trước"],
                label_visibility="collapsed",
                width=148,
            )
            rows, _ = filter_rows(rows, config, page)
            with st.popover("Người phản hồi"):
                sender = current_user() if personal else ""
                if sender:
                    st.text(sender)
                else:
                    sender = st.text_input("Người phản hồi", key="reviewer_name")
        if product:
            rows = dimension_filter(rows, config, "news-dimension")
            rows, stream, view = stream_filter(rows)
            if view == VIEWS[1]:
                render_stream_ranking(rows, config, stream)
                st.info(NOTICE)
                return
        render_reader(engine, rows, config, query, order, sender)
        st.info(NOTICE)
        return
    assert overview_filters is not None
    with overview_filters:
        rows, history = filter_rows(rows, config, page)
    with st.container(key="overview-views"):
        current, trends = st.tabs(
            ["Kỳ hiện tại", "Xu hướng"], key="overview_tab", on_change="rerun"
        )
        if current.open:
            with current:
                render_overview(engine, rows, config)
        elif trends.open:
            with trends:
                if history:
                    render_trends(history)
                else:
                    empty_state(
                        "Chưa có kỳ đã xuất bản", "Xu hướng cần ít nhất một kỳ đạt publish gate."
                    )
                st.info(NOTICE)


if __name__ == "__main__":
    main()
