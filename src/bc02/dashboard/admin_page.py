"""Single "Vận hành hệ thống" page: every former admin page as one section, same controls."""

from html import escape
from typing import Any

import streamlit as st
from sqlalchemy import Engine

from bc02.config import Configuration
from bc02.dashboard.about import render_about
from bc02.dashboard.artifact_workspace import admin_views
from bc02.dashboard.collection import (
    render_collection_controls,
    render_embedding_setup,
    render_filter_controls,
    render_processing_controls,
    render_workflow_controls,
)
from bc02.dashboard.data import DatabaseFlowData
from bc02.dashboard.discourse import render_discourse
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
from bc02.dashboard.presentation import render_system
from bc02.dashboard.profile import IDENTITY_NOTE
from bc02.dashboard.repository import period_status
from bc02.dashboard.views import render_operations
from bc02.dashboard.watch import render_market_operations

Row = dict[str, Any]


def section_head(title: str, description: str) -> None:
    st.html(
        f'<div class="aw-section-head"><h2>{escape(title)}</h2><p>{escape(description)}</p></div>'
    )


def render_admin_sections(
    engine: Engine,
    config: Configuration,
    rows: list[Row],
    *,
    demo: bool,
    review: bool,
    active_page: str = "Vận hành",
) -> None:
    """Draw each operations section in its own tab; navigation alone never starts a job."""
    if demo:
        st.info("Chế độ fixture chỉ mở các trang đọc.")
        return
    timezone = config.pipeline.timezone
    data = DatabaseFlowData(engine, config)
    views = admin_views(config)
    titles = [title for title, _, _ in views]
    default_tab = active_page if active_page in titles else titles[0]
    tabs = st.tabs(titles, default=default_tab, key="admin-sections-tabs")
    for tab, (title, description, slug) in zip(tabs, views, strict=True):
        with tab, st.container(key=f"admin-{slug}"):
            section_head(title, description)
            if slug == "van-hanh":
                with st.container(key="e2e-run", border=True):
                    render_workflow_controls(engine, config)
                    render_readiness(data)
                st.subheader("Tiến độ theo bước")
                with st.container(key="section-pipeline-progress", border=True):
                    render_stage_overview(data)
                render_market_operations(engine, config)
                st.subheader("Nhật ký")
                render_operations(engine, period_status(engine, False), timezone)
            elif slug == "thu-thap":
                with st.container(key="section-collection-run", border=True):
                    render_collection_controls(engine, config)
                    render_filter_controls(engine, config)
                results, inventory, sources = st.tabs(
                    ["Kết quả thu thập", "Kho đầu vào", "Nguồn"],
                    key="collection_tab",
                    on_change="rerun",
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
            elif slug == "kho-bai":
                render_hub(data, config)
            elif slug == "xu-ly-ai":
                with st.container(key="section-processing-run", border=True):
                    render_processing_controls(engine, config)
                    render_embedding_setup(config)
                with st.container(key="section-processing-results", border=True):
                    render_processing_stats(data, timezone)
            elif slug == "xuat-ban":
                st.caption(
                    "Hệ thống tự kiểm tra sau bước AI. Mục này chỉ xem kết quả; "
                    "scope chưa đạt tiếp tục giữ kỳ đã xuất bản trước đó."
                )
                render_scope_status(data, timezone, detailed=True)
            elif slug == "dien-ngon" and review:
                render_discourse(rows, config)
            elif slug == "gioi-thieu":
                render_about([pack.name for pack in config.domains])
                if config.pipeline.dashboard.personal_assistant:
                    st.caption(IDENTITY_NOTE)
                render_system()
