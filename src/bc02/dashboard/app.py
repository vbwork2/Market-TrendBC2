"""Four read-only views of published summaries, with explicit fixture mode."""

import os

import streamlit as st
from sqlalchemy import select
from sqlalchemy.orm import Session

from bc02.dashboard.repository import published_rows, save_feedback
from bc02.db.models import CrawlRun
from bc02.db.session import engine_for

NOTICE = "Nội dung do AI tóm tắt, cần đối chiếu nguồn gốc; không phải tư vấn y khoa hay chiến lược."


def main() -> None:
    st.set_page_config(page_title="BC02 Market Trends", layout="wide")
    st.title("BC02 Market Trends")
    st.info(NOTICE)
    demo = os.getenv("DEMO_MODE", "true").lower() == "true"
    if not demo and os.getenv("BLOCKLIST_APPROVED", "false").lower() != "true":
        st.error("Dashboard chưa được mở: blocklist chưa được duyệt.")
        st.stop()
    if demo:
        st.warning("DEMO: chỉ dữ liệu giả lập dành cho lập trình viên.")
    engine = engine_for()
    rows = published_rows(engine, demo, include_history=True)
    page = st.sidebar.radio("Trang", ["Tổng quan kỳ", "Danh sách tin", "Xu hướng", "Vận hành"])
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
            sorted({str(row[field]) for row in rows if row["current"]}) if field == "run_id" else []
        )
        choice = st.sidebar.multiselect(label, options, default=default)
        if choice:
            rows = [row for row in rows if row[field] in choice]
    if st.sidebar.checkbox("Cần kiểm tra"):
        rows = [row for row in rows if row["flags"]]
    st.header(page)
    if page == "Vận hành":
        with Session(engine) as session:
            runs = list(session.scalars(select(CrawlRun).where(CrawlRun.fixture == demo)))
            st.dataframe([{"Kỳ": run.id, "Trạng thái": run.status, **run.metrics} for run in runs])
            st.dataframe(
                [
                    {"Kỳ": run.id, "Nguồn": source, **values}
                    for run in runs
                    for source, values in run.metrics.get("sources", {}).items()
                ]
            )
        return
    if not rows:
        st.write("Chưa có tin mới đạt publish gate. Scope giữ kỳ trước nếu có.")
        return
    if page == "Xu hướng":
        st.caption("Dữ liệu mẫu chưa đủ 8–12 tuần để kết luận xu hướng.")
        counts: dict[str, int] = {}
        for row in rows:
            key = f"{row['week']} / {row['domain_id']} / {row['dimension']} / {row['country']}"
            counts[key] = counts.get(key, 0) + 1
        st.bar_chart(counts)
        return
    if page == "Tổng quan kỳ":
        st.metric("Số tin trong bộ lọc", len(rows))
        counts = {}
        for row in rows:
            scope = str(row["domain_id"])
            counts[scope] = counts.get(scope, 0) + 1
        st.bar_chart(counts)
        rows = [row for row in rows if row["selected"]]
        top_rows = []
        for scope in counts:
            top_rows.extend([row for row in rows if row["domain_id"] == scope][:5])
        rows = top_rows
    sender = st.sidebar.text_input("Người phản hồi", "developer-demo" if demo else "")
    for row in rows:
        with st.expander(f"{row['title']} | {row['domain_id']} | {row['score']:.3f}"):
            st.write(row["summary"])
            st.write(f"Ngày đăng: {row['published_date']} | Quốc gia: {row['country']}")
            st.write(row["flags"])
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
