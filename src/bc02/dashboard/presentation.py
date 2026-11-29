"""Read-only configuration, project documents and presentation links."""

import re
from urllib.parse import urlsplit

import streamlit as st
import streamlit.components.v1 as components

from bc02.config import load_config


def is_slide_embed_url(url: str) -> bool:
    """Accept only published embed URLs from the supported presentation services."""
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.username or parts.password or parts.port:
        return False
    if parts.hostname == "docs.google.com":
        return bool(re.fullmatch(r"/presentation/d/e/[A-Za-z0-9_-]+/embed", parts.path))
    if parts.hostname == "www.canva.com":
        return bool(re.fullmatch(r"/design/[A-Za-z0-9_-]+/[A-Za-z0-9_-]+/view", parts.path)) and (
            parts.query == "embed"
        )
    return False


def render_system() -> None:
    """Configuration in force, project documents and slides; read-only, no database."""
    try:
        config = load_config()
    except (OSError, ValueError):
        st.error("Không thể đọc cấu hình. Kiểm tra các tệp trong thư mục config.")
        return
    gate = config.pipeline.publish_gate
    settings: list[tuple[str, int | str]] = [
        ("Phạm vi theo dõi", sum(pack.status == "active" for pack in config.domains)),
        ("Luồng nguồn yêu cầu", gate.min_source_streams_per_scope),
        ("Cửa sổ kiểm tra nguồn", f"{gate.source_stream_window_days} ngày"),
        ("Chu kỳ thu thập", f"{config.pipeline.crawler.poll_interval_minutes} phút"),
    ]
    st.subheader("Cấu hình đang áp dụng")
    with st.container(key="section-settings", border=True):
        for column, (label, value) in zip(
            st.columns(4),
            settings,
            strict=True,
        ):
            column.metric(label, value)
        st.caption(
            "Scope: "
            + ", ".join(pack.name for pack in config.domains if pack.status == "active")
            + f" · Múi giờ: {config.pipeline.timezone}. Đây là quy tắc cấu hình, không phải số đo."
            " Cấu hình nằm trong config/; kết nối và bí mật đặt qua biến môi trường, "
            "trang này không hiển thị khóa, mật khẩu hay người nhận email."
        )
    st.subheader("Tài liệu và slide")
    with st.container(key="section-presentation-docs", border=True):
        st.write(
            "Tài liệu trong dự án: `docs/MVP_spec.md`, `docs/evaluation_protocol.md`, "
            "`docs/research_evidence.md` và `docs/requirements_traceability.md`. "
            "Đọc chỉ tiêu nghiệm thu cùng trạng thái phê duyệt trong tài liệu."
        )
        url = st.text_input(
            "Liên kết nhúng slide",
            key="slide_embed_url",
            help="URL nhúng đã xuất bản của Google Slides hoặc Canva; chỉ lưu trong phiên này.",
        )
        if url:
            try:
                valid = is_slide_embed_url(url.strip())
            except ValueError:
                valid = False
            if valid:
                st.link_button("Mở slide trong tab mới", url.strip())
                if st.checkbox("Hiển thị slide tại đây"):
                    components.iframe(url.strip(), height=520, scrolling=True)
            else:
                st.warning(
                    "Dùng URL nhúng HTTPS từ Google Slides hoặc Canva; liên kết chia sẻ "
                    "thông thường cần chuyển sang dạng nhúng."
                )
