"""Operational history and trend views backed by published pipeline data."""

from typing import Any

import streamlit as st
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.config import load_config
from bc02.dashboard.charts import trend_chart
from bc02.dashboard.theme import badge_html, empty_state, metric_cards
from bc02.dashboard.time_display import display_time, period_label
from bc02.db.models import CrawlRun, ReportDelivery
from bc02.pipeline.trends import topic_signals, week_range, weekly_topic_counts

RUN_LABELS = {
    "running": "Đang thu thập",
    "collected": "Đã thu thập",
    "partial": "Thu thập một phần",
    "empty": "Không thu được bài",
    "interrupted": "Thu thập bị gián đoạn",
    "failed": "Thu thập thất bại",
    "processing": "Đang xử lý AI",
    "processing_failed": "Xử lý AI thất bại",
    "published": "Đã xuất bản",
    "held": "Giữ kỳ cũ",
}
DELIVERY_LABELS = {
    "sent": "Đã giao cho kênh gửi",
    "pending": "Đang giao hoặc bị gián đoạn",
    "uncertain": "Chưa rõ kết quả, cần đối soát",
}


def delivery_label(delivery: ReportDelivery) -> str:
    if delivery.status == "sent" and delivery.transport == "outbox":
        return "Đã ghi outbox cục bộ"
    return DELIVERY_LABELS.get(delivery.status, delivery.status)


def render_delivery_status(
    engine: Engine, *, demo: bool, week: str | None, periods: dict[str, str]
) -> None:
    with Session(engine) as session:
        query = select(ReportDelivery).where(ReportDelivery.fixture == demo)
        if week:
            query = query.where(ReportDelivery.week == week)
        delivery = session.scalar(query.order_by(ReportDelivery.week.desc()).limit(1))
        with st.container(key="section-report-delivery", border=True):
            st.markdown("**Giao báo cáo định kỳ**")
            if delivery is None:
                st.caption("Chưa có bản ghi giao báo cáo cho lựa chọn này.")
                return
            tone = "success" if delivery.status == "sent" else "warning"
            st.html(badge_html(delivery_label(delivery), tone))
            st.caption(
                f"Tuần {week_range(delivery.week)} · "
                f"Kênh {delivery.transport} · "
                + (
                    "Cùng snapshot với bản xem trước."
                    if delivery.run_ids == periods
                    else "Bản ghi giao dùng snapshot khác hoặc chỉ gửi thông báo không có tin."
                )
            )


def render_operations(engine: Engine, periods: list[dict[str, Any]], timezone: str) -> None:
    demo = False
    with Session(engine) as session:
        runs = list(
            session.scalars(
                select(CrawlRun)
                .where(CrawlRun.fixture == demo)
                .order_by(CrawlRun.started_at.desc())
            )
        )
        metric_cards(
            [
                ("Lượt đã ghi nhận", len(runs)),
                ("Đang chạy", sum(run.status in {"running", "processing"} for run in runs)),
                (
                    "Lỗi hoặc gián đoạn",
                    sum(
                        run.status in {"failed", "partial", "interrupted", "processing_failed"}
                        for run in runs
                    ),
                ),
            ]
        )
        st.subheader("Các lần chạy")
        with st.container(key="section-logs-runs", border=True):
            if runs:
                statuses = sorted({run.status for run in runs}, key=lambda s: RUN_LABELS.get(s, s))
                selected = st.multiselect(
                    "Trạng thái lượt chạy", statuses, format_func=lambda s: RUN_LABELS.get(s, s)
                )
                shown = [run for run in runs if not selected or run.status in selected]
                st.dataframe(
                    [
                        {
                            "Thời điểm (giờ Việt Nam)": display_time(run.started_at, timezone),
                            "Trạng thái": RUN_LABELS.get(run.status, run.status),
                            "Lỗi LLM": run.metrics.get("llm_errors"),
                            "Lỗi tóm tắt thị trường": run.metrics.get("report_summaries", {})
                            .get("market", {})
                            .get("error"),
                            "Mã lượt": run.id,
                        }
                        for run in shown
                    ],
                    hide_index=True,
                    width="stretch",
                    key="run_history",
                )
                if any(
                    run.status in {"failed", "partial", "interrupted", "processing_failed"}
                    for run in shown
                ):
                    st.warning(
                        "Kiểm tra nhật ký dịch vụ theo mã lượt. "
                        "Xem lỗi từng nguồn ở mục chi tiết bên dưới."
                    )
                with st.expander("Số liệu thô theo lần chạy và nguồn"):
                    st.dataframe(
                        [{"Mã lượt": run.id, **run.metrics} for run in shown], hide_index=True
                    )
                    st.dataframe(
                        [
                            {"Mã lượt": run.id, "Nguồn": source, **values}
                            for run in shown
                            for source, values in run.metrics.get("sources", {}).items()
                        ],
                        hide_index=True,
                    )
            else:
                empty_state(
                    "Chưa có lượt chạy", "Kết quả sẽ xuất hiện sau khi pipeline ghi nhận một lượt."
                )
        st.subheader("Tổng hợp theo luồng thu thập")
        with st.container(key="section-logs-streams", border=True):
            st.dataframe(
                [
                    {
                        "Lượt thu thập": display_time(run.started_at, timezone),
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
                        "Kỳ xử lý": period_label(run.started_at, timezone),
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
            unresolved = [week_range(item.week) for item in deliveries if item.status != "sent"]
            if unresolved:
                st.warning(
                    "Cần đối soát giao báo cáo tuần "
                    + ", ".join(unresolved)
                    + ". Hệ thống không tự gửi lại để tránh trùng email."
                )
            st.dataframe(
                [
                    {
                        "Tuần": week_range(item.week),
                        "Loại": "File Excel" if item.kind == "file" else "Thông báo không có tin",
                        "Số tin": item.stories,
                        "File": item.file_name or "",
                        "Số người nhận": item.recipients,
                        "Kênh gửi": item.transport,
                        "Trạng thái giao": delivery_label(item),
                    }
                    for item in deliveries
                ],
                hide_index=True,
            )


def render_trends(rows: list[dict[str, Any]]) -> None:
    config = load_config()
    settings = config.pipeline.trends
    st.caption(
        f"Đếm tin đã qua publish gate theo tuần và chủ đề. Nhãn Tăng/Giảm so tỷ trọng (% tin "
        f"của scope có nhắc chủ đề) ở kỳ mới nhất với tỷ trọng gộp {settings.baseline_weeks} kỳ "
        f"trước, lệch từ {settings.share_change_points:g} điểm % trở lên. Cần ít nhất "
        f"{settings.min_observed_weeks} kỳ và {settings.min_week_stories} tin mỗi phía. "
        "Đây là mô tả, không phải dự báo."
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
                        "Kỳ mới nhất": week_range(item["latest_week"]),
                        "Số tin kỳ mới nhất": item["latest"],
                        "Tỷ trọng kỳ mới nhất (%)": item["share"],
                        "Tỷ trọng nền (%)": item["baseline_share"],
                        "Thay đổi (điểm %)": item["change_points"],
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
