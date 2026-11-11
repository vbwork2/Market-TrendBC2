"""Operational history and trend views backed by published pipeline data."""

from typing import Any

import streamlit as st
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.config import load_config
from bc02.dashboard.charts import trend_chart
from bc02.db.models import CrawlRun, ReportDelivery
from bc02.pipeline.trends import topic_signals, weekly_topic_counts


def render_operations(engine: Engine, periods: list[dict[str, Any]]) -> None:
    demo = False
    with Session(engine) as session:
        runs = list(session.scalars(select(CrawlRun).where(CrawlRun.fixture == demo)))
        st.subheader("Tổng hợp theo luồng thu thập")
        with st.container(key="section-logs-streams", border=True):
            st.dataframe(
                [
                    {
                        "Kỳ": run.id,
                        "Luồng": stream,
                        "Số nguồn": values["sources"],
                        "Thu được": values["collected"],
                        "Bị loại": values["rejected"],
                        "Còn lại": values["kept"],
                        "Tỷ lệ bị loại (%)": values["rejected_rate"],
                        "Quá cũ": values["too_old"],
                        "Lạc chủ đề": values["off_topic"],
                        "Quá ngắn": values["too_short"],
                        "Tải lỗi": values["failed"],
                        "Hết hạn mức tải": values["over_budget"],
                        "Lý do khác": values["other"],
                        "Nguồn lỗi": values["errors"],
                    }
                    for run in runs
                    for stream, values in run.metrics.get("streams", {}).items()
                    if "collected" in values
                ]
            )
            st.dataframe(
                [
                    {
                        "Kỳ xử lý": run.id,
                        "Luồng": stream,
                        "Bài chờ xử lý": values["pending"],
                        "Quá cũ": values["too_old"],
                        "Vào bước gộp tin": values["articles"],
                    }
                    for run in runs
                    for stream, values in run.metrics.get("streams", {}).items()
                    if "pending" in values
                ]
            )
        st.subheader("Tỷ lệ tuần có cập nhật")
        with st.container(key="section-logs-coverage", border=True):
            for column, item in zip(st.columns(len(periods) or 1), periods, strict=False):
                column.metric(
                    item["name"],
                    f"{item['covered_weeks']}/{item['total_weeks']} tuần",
                    help="Số tuần có cập nhật trên tổng số tuần đã theo dõi.",
                )
        st.subheader("Email báo cáo hằng tuần")
        with st.container(key="section-logs-deliveries", border=True):
            deliveries = list(
                session.scalars(
                    select(ReportDelivery)
                    .where(ReportDelivery.fixture == demo)
                    .order_by(ReportDelivery.week.desc())
                )
            )
            unresolved = [item.week for item in deliveries if item.status != "sent"]
            if unresolved:
                st.warning(
                    "Cần đối soát giao báo cáo tuần "
                    + ", ".join(unresolved)
                    + ". Hệ thống không tự gửi lại để tránh trùng email."
                )
            st.dataframe(
                [
                    {
                        "Tuần": item.week,
                        "Loại": "File Excel" if item.kind == "file" else "Thông báo không có tin",
                        "Số tin": item.stories,
                        "File": item.file_name or "",
                        "Số người nhận": item.recipients,
                        "Kênh gửi": item.transport,
                        "Trạng thái giao": {
                            "sent": "Đã giao cho kênh gửi",
                            "pending": "Đang gửi hoặc bị gián đoạn",
                            "uncertain": "Chưa rõ kết quả, cần đối soát",
                        }.get(item.status, item.status),
                    }
                    for item in deliveries
                ]
            )
        st.subheader("Các lần chạy")
        with st.container(key="section-logs-runs", border=True):
            st.dataframe(
                [{"Kỳ": run.id, "Trạng thái": run.status} for run in runs],
                hide_index=True,
                use_container_width=True,
            )
            with st.expander("Số liệu thô theo lần chạy và nguồn"):
                st.dataframe([{"Kỳ": run.id, **run.metrics} for run in runs])
                st.dataframe(
                    [
                        {"Kỳ": run.id, "Nguồn": source, **values}
                        for run in runs
                        for source, values in run.metrics.get("sources", {}).items()
                    ]
                )
    return


def render_trends(rows: list[dict[str, Any]]) -> None:
    config = load_config()
    settings = config.pipeline.trends
    st.caption(
        f"Đếm tin đã qua publish gate theo tuần và chủ đề. Nhãn Tăng/Giảm chỉ hiện khi scope "
        f"có ít nhất {settings.min_observed_weeks} kỳ; kỳ mới nhất so với trung bình "
        f"{settings.baseline_weeks} kỳ trước. Đây là số đếm, không phải dự báo."
    )
    signals = topic_signals(rows, config)
    for pack in config.domains:
        if not any(row["domain_id"] == pack.domain_id for row in rows):
            continue
        st.subheader(pack.name)
        with st.container(key=f"section-trend-{pack.domain_id}", border=True):
            series = weekly_topic_counts(rows, pack.domain_id, config)
            if series:
                trend_chart(series, list(pack.topics.values()))
            st.dataframe(
                [
                    {
                        "Chủ đề": item["label"],
                        "Trạng thái": item["status"],
                        "Kỳ mới nhất": item["latest_week"],
                        "Số tin kỳ mới nhất": item["latest"],
                        "Trung bình nền": item["baseline"],
                        "Số kỳ quan sát": item["observed_weeks"],
                        "Quốc gia": ", ".join(f"{k}: {v}" for k, v in item["countries"].items()),
                        "Link đối chiếu": " ".join(item["links"]),
                    }
                    for item in signals
                    if item["domain_id"] == pack.domain_id
                ],
                hide_index=True,
                use_container_width=True,
            )
    return
