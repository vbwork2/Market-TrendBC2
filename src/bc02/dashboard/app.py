"""Four read-only views of published summaries, with explicit fixture mode."""

import os
from collections import Counter

import streamlit as st
from sqlalchemy import select
from sqlalchemy.orm import Session

from bc02.config import load_config
from bc02.dashboard.collection import render_collection_controls
from bc02.dashboard.data import DatabaseFlowData
from bc02.dashboard.flow import render_flow
from bc02.dashboard.repository import period_status, published_rows, save_feedback
from bc02.db.models import CrawlRun, ReportDelivery
from bc02.db.session import engine_for
from bc02.pipeline.trends import topic_signals, weekly_topic_counts

NOTICE = "Nội dung do AI tóm tắt, cần đối chiếu nguồn gốc; không phải tư vấn y khoa hay chiến lược."


def main() -> None:
    st.set_page_config(page_title="BC02 Market Trends", layout="wide")
    st.title("BC02 Market Trends")
    st.info(NOTICE)
    demo = os.getenv("DEMO_MODE", "true").lower() == "true"
    if not demo and os.getenv("BLOCKLIST_APPROVED", "false").lower() != "true":
        st.error("Dashboard chưa được mở: blocklist chưa được duyệt.")
        st.stop()
    engine = engine_for()
    rows = published_rows(engine, demo, include_history=True)
    page = st.sidebar.radio(
        "Trang", ["Luồng E2E", "Tổng quan kỳ", "Danh sách tin", "Xu hướng", "Vận hành"]
    )
    # The flow page reads live run metrics, so only the other pages carry the DEMO label.
    if demo and page != "Luồng E2E":
        st.warning("DEMO: chỉ dữ liệu giả lập dành cho lập trình viên.")
    if page == "Luồng E2E":
        # Stage metrics only; article content still comes solely from published snapshots.
        st.header(page)
        config = load_config()
        render_collection_controls(engine, config, demo)
        render_flow(DatabaseFlowData(engine, config))
        return
    for field, label in [
        ("domain_id", "Scope"),
        ("run_id", "Kỳ"),
        ("dimension", "Chiều thông tin"),
        ("country", "Quốc gia"),
        ("language", "Ngôn ngữ gốc"),
        ("tier", "Tầng nguồn"),
    ]:
        options = sorted({str(row[field]) for row in rows})
        # Trends need every published period, so only other pages default to the current one.
        default = (
            sorted({str(row[field]) for row in rows if row["current"]})
            if field == "run_id" and page != "Xu hướng"
            else []
        )
        choice = st.sidebar.multiselect(label, options, default=default)
        if choice:
            rows = [row for row in rows if row[field] in choice]
    if st.sidebar.checkbox("Cần kiểm tra"):
        rows = [row for row in rows if row["flags"]]
    st.header(page)
    periods = period_status(engine, demo)
    if page == "Vận hành":
        with Session(engine) as session:
            runs = list(session.scalars(select(CrawlRun).where(CrawlRun.fixture == demo)))
            st.subheader("Tổng hợp theo luồng thu thập")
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
            st.dataframe(
                [
                    {
                        "Scope": item["name"],
                        "Số tuần có cập nhật": item["covered_weeks"],
                        "Tổng số tuần": item["total_weeks"],
                    }
                    for item in periods
                ]
            )
            st.subheader("Email báo cáo hằng tuần")
            deliveries = session.scalars(
                select(ReportDelivery)
                .where(ReportDelivery.fixture == demo)
                .order_by(ReportDelivery.week.desc())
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
                    }
                    for item in deliveries
                ]
            )
            st.subheader("Các lần chạy")
            st.dataframe([{"Kỳ": run.id, "Trạng thái": run.status, **run.metrics} for run in runs])
            st.dataframe(
                [
                    {"Kỳ": run.id, "Nguồn": source, **values}
                    for run in runs
                    for source, values in run.metrics.get("sources", {}).items()
                ]
            )
        return
    for item in periods:
        shown = f"đang hiển thị kỳ tuần {item['shown_week']}" if item["shown_week"] else ""
        if item["no_news"]:
            st.info(
                f"{item['name']}: tuần {item['latest_week']} không có tin mới. "
                f"Tin mới sẽ gộp sang kỳ sau; {shown or 'chưa có kỳ nào được xuất bản'}."
            )
        elif not item["published"]:
            st.warning(
                f"{item['name']}: kỳ tuần {item['latest_week']} chưa đạt publish gate; "
                f"{shown or 'chưa có kỳ nào được xuất bản'}."
            )
    if not rows:
        st.write("Chưa có tin mới đạt publish gate. Scope giữ kỳ trước nếu có.")
        return
    if page == "Xu hướng":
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
            series = weekly_topic_counts(rows, pack.domain_id, config)
            if series:
                st.line_chart(series)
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
                ]
            )
        return
    if page == "Tổng quan kỳ":
        st.metric("Số tin trong bộ lọc", len(rows))
        counts: dict[str, int] = {}
        for row in rows:
            scope = str(row["domain_id"])
            counts[scope] = counts.get(scope, 0) + 1
        columns = st.columns(3)
        for column, field, label in zip(
            columns,
            ("domain_id", "dimension", "country"),
            ("Theo scope", "Theo chiều thông tin", "Theo quốc gia"),
            strict=True,
        ):
            column.caption(label)
            column.bar_chart(Counter(str(row[field]) for row in rows))
        rows = [row for row in rows if row["selected"]]
        top_rows = []
        for scope in counts:
            top_rows.extend([row for row in rows if row["domain_id"] == scope][:5])
        rows = top_rows
    sender = st.sidebar.text_input("Người phản hồi", "developer-demo" if demo else "")
    for row in rows:
        with st.expander(f"{row['title']} | {row['domain_id']} | {row['score']:.3f}"):
            st.write(row["summary"])
            st.write(
                f"Chiều thông tin: {row['dimension']} | Quốc gia: {row['country']} | "
                f"Ngôn ngữ gốc: {row['language']}"
            )
            st.write(
                f"Ngày đăng: {row['published_date']} | Ngày thu thập: {row['collected_date']} | "
                f"Số nguồn độc lập: {row['independent_sources']}"
            )
            if row["product_specs"]:
                st.write("Thông số sản phẩm:")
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
                st.write("Phản hồi nổi bật:")
                for highlight in row["highlights"]:
                    st.write(f"- {highlight}")
            for conflict in row["contradictions"]:
                st.write(f"Dữ liệu mâu thuẫn ({conflict['field']}):")
                for item in conflict["values"]:
                    st.write(f"- {item['value']}: {item['source_url']}")
            if row["flags"]:
                st.warning("Cần kiểm tra: " + "; ".join(row["flag_reasons"] or row["flags"]))
            for url in row["links"]:
                st.link_button("Nguồn gốc", str(url))
            for label, value in [
                ("Hữu ích", "useful"),
                ("Không hữu ích", "not_useful"),
                ("Chọn dùng", "selected"),
            ]:
                if st.button(label, key=f"{row['domain_id']}-{row['story_id']}-{value}"):
                    if sender.strip():
                        save_feedback(engine, row, value, sender.strip())
                        st.success("Đã ghi nhận phản hồi.")
                    else:
                        st.warning("Nhập người phản hồi trước khi gửi.")


if __name__ == "__main__":
    main()
