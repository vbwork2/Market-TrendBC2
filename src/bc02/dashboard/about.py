"""Project overview and feature guide, available without the database."""

from html import escape

import streamlit as st

from bc02.dashboard.icons import icon_url
from bc02.dashboard.theme import design_color

FEATURES = (
    (
        "Tổng quan kỳ",
        "Tin nổi bật đã kiểm chứng, phân bố theo scope và xu hướng chủ đề qua các kỳ.",
        "Tổng quan kỳ",
    ),
    (
        "Danh sách tin",
        "Tìm kiếm tin đã xuất bản, đối chiếu link gốc và gửi phản hồi.",
        "Danh sách tin",
    ),
    (
        "Báo cáo",
        "Tải Excel hai sheet và email xem trước. Tác vụ định kỳ xử lý giao báo cáo tuần.",
        "Báo cáo",
    ),
    (
        "Vận hành",
        "Chạy toàn bộ pipeline, xem tiến độ, kết quả từng scope và nhật ký giao báo cáo.",
        "Vận hành",
    ),
    (
        "Pipeline chi tiết",
        "Thu thập, xử lý AI và kiểm tra xuất bản từng bước. Scope bị giữ dùng kỳ cũ nếu có.",
        "Xử lý AI",
    ),
    (
        "Kho bài đã cào",
        "Tra cứu metadata mọi bài đã lưu, lọc theo nguồn, luồng, scope và trạng thái.",
        "Kho bài đã cào",
    ),
)


def render_about() -> None:
    st.html(
        '<dl class="about-facts">'
        "<div><dt>Phạm vi</dt><dd>Ở cữ và Chăm sóc sau sinh</dd></div>"
        "<div><dt>Đối tượng sử dụng</dt><dd>Khối Kinh doanh</dd></div>"
        "<div><dt>Đầu ra</dt><dd>Dashboard nội bộ và Excel qua email hằng tuần</dd></div>"
        "</dl>"
    )
    st.subheader("Các chức năng của BC02")
    with st.container(key="section-features", border=True):
        accent = design_color("accent")
        cards = "".join(
            '<article class="about-card">'
            f'<img class="about-icon" alt="" aria-hidden="true" '
            f'src="{icon_url(icon, accent)}">'
            f"<h3>{escape(title)}</h3><p>{escape(description)}</p></article>"
            for title, description, icon in FEATURES
        )
        st.html(f'<div class="about-features">{cards}</div>')
