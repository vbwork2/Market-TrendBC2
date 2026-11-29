"""Project overview and feature guide, available without the database."""

from html import escape

import streamlit as st

FEATURES = (
    (
        "Tổng quan kỳ",
        "Tin nổi bật đã kiểm chứng, phân bố theo scope và xu hướng chủ đề qua các kỳ.",
    ),
    (
        "Danh sách tin",
        "Tìm kiếm tin đã xuất bản, đối chiếu link gốc và gửi phản hồi.",
    ),
    (
        "Báo cáo",
        "Tải Excel và email xem trước. Tác vụ định kỳ xử lý giao báo cáo tuần.",
    ),
    (
        "Vận hành",
        "Chạy toàn bộ pipeline, xem tiến độ, kết quả từng scope và nhật ký giao báo cáo.",
    ),
    (
        "Pipeline chi tiết",
        "Thu thập, xử lý AI và kiểm tra xuất bản từng bước. Scope bị giữ dùng kỳ cũ nếu có.",
    ),
    (
        "Kho bài đã cào",
        "Tra cứu metadata mọi bài đã lưu, lọc theo nguồn, luồng, scope và trạng thái.",
    ),
)


def render_about(scopes: list[str]) -> None:
    st.html(
        '<dl class="about-facts">'
        f"<div><dt>Phạm vi</dt><dd>{escape(', '.join(scopes))}</dd></div>"
        "<div><dt>Đối tượng sử dụng</dt><dd>Khối Kinh doanh</dd></div>"
        "<div><dt>Đầu ra</dt><dd>Dashboard nội bộ và Excel qua email hằng tuần</dd></div>"
        "</dl>"
    )
    st.subheader("Các chức năng của BC02")
    with st.container(key="section-features", border=True):
        cards = "".join(
            '<article class="about-card">'
            f"<h3>{escape(title)}</h3><p>{escape(description)}</p></article>"
            for title, description in FEATURES
        )
        st.html(f'<div class="about-features">{cards}</div>')
