"""Project overview and feature guide, available without the database."""

from html import escape

import streamlit as st

from bc02.dashboard.icons import icon_url
from bc02.dashboard.theme import design_color

FEATURES = (
    (
        "Thu thập dữ liệu",
        "Thu thập văn bản từ nguồn đã duyệt. Xem thống kê nguồn và tra cứu trong Kho bài đã cào.",
        "Thu thập dữ liệu",
    ),
    (
        "Xử lý AI",
        "Lọc và gộp tin trùng, tóm tắt bằng tiếng Việt, kiểm chứng với bài gốc và xếp hạng.",
        "Xử lý AI",
    ),
    (
        "Kiểm tra xuất bản",
        "Xem vì sao từng phạm vi đạt hoặc bị giữ. Phạm vi bị giữ tiếp tục dùng kỳ cũ nếu có.",
        "Kiểm tra xuất bản",
    ),
    (
        "Tổng quan kỳ, Danh sách tin và Xu hướng",
        "Xem tin đã xuất bản, đối chiếu link gốc, gửi phản hồi và theo dõi chủ đề qua các kỳ.",
        "Xu hướng",
    ),
    (
        "Báo cáo",
        "Tải Excel hai sheet và email xem trước. Tác vụ định kỳ xử lý giao báo cáo tuần.",
        "Báo cáo",
    ),
    (
        "Vận hành",
        "Chạy toàn bộ pipeline, xem tiến độ, kiểm tra nhật ký và đối soát trạng thái giao báo cáo.",
        "Vận hành",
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
    with st.container(key="section-features", border=True):
        st.subheader("Các chức năng của BC02")
        accent = design_color("accent")
        cards = "".join(
            '<article class="about-card">'
            f'<img class="about-icon" alt="" aria-hidden="true" '
            f'src="{icon_url(icon, accent)}">'
            f"<h3>{escape(title)}</h3><p>{escape(description)}</p></article>"
            for title, description, icon in FEATURES
        )
        st.html(f'<div class="about-features">{cards}</div>')
