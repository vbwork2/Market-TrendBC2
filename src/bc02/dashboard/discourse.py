"""Local review page for independently labelled published evidence."""

import json

import streamlit as st

from bc02.config import Configuration
from bc02.pipeline.discourse import (
    Annotation,
    agreement,
    frame_precision,
    load_annotations,
    load_codebook,
    samples,
)
from bc02.pipeline.topic_profiles import Row, catalogue, matching

STANCES = {
    "unclear": "Chưa xác định",
    "supports": "Ủng hộ",
    "disputes": "Phản bác",
    "questions": "Đặt câu hỏi",
    "reports": "Tường thuật",
}


def render_discourse(rows: list[Row], config: Configuration) -> None:
    codebook = load_codebook()
    topics = catalogue(config)
    st.info("Khu vực nghiên cứu PV-03. Nhãn chỉ dùng để rà soát và đối chiếu.")
    topic = st.selectbox(
        "Chủ đề rà soát",
        list(topics),
        format_func=lambda key: f"{topics[key].name} · {topics[key].scope_name}",
    )
    available = samples([row for row in rows if matching(topics[topic], row)])
    if not available:
        st.info("Chủ đề chưa có nhận định đã kiểm chứng để gán nhãn.")
        return
    claim_id = st.selectbox(
        "Nhận định", list(available), format_func=lambda key: available[key].text
    )
    claim = available[claim_id]
    st.caption(f"Ngôn ngữ nguồn · {claim.language}")
    st.text(claim.text)
    st.link_button("Mở nguồn để kiểm chứng", claim.url)
    st.caption("Đối chiếu bài gốc và bản tiếng Việt. Mỗi người hoàn thành phiếu độc lập.")
    with st.form("discourse-annotation"):
        frames = st.multiselect(
            "Khung diễn ngôn", list(codebook.frames), format_func=codebook.frames.__getitem__
        )
        role = st.selectbox(
            "Vai trò nguồn",
            list(codebook.source_roles),
            format_func=codebook.source_roles.__getitem__,
        )
        target = st.selectbox(
            "Nhận định đích",
            ["", *(key for key in available if key != claim_id)],
            format_func=lambda key: available[key].text if key else "Chưa xác định",
        )
        stance = st.selectbox(
            "Lập trường",
            list(STANCES),
            format_func=STANCES.__getitem__,
        )
        reviewed = st.checkbox("Đã đọc nguồn gốc và gán nhãn độc lập")
        if st.form_submit_button("Lưu phiếu vào phiên"):
            if not frames or (stance != "unclear" and not target):
                st.error("Chọn ít nhất một khung. Lập trường cần có nhận định đích.")
            else:
                record = Annotation.model_validate(
                    {
                        "claim_id": claim_id,
                        "frame_labels": frames,
                        "stance": stance,
                        "stance_target_claim_id": target or None,
                        "source_role": role,
                        "evidence_ids": [claim_id],
                        "method_version": codebook.version,
                        "review_status": "independently_reviewed" if reviewed else "pending",
                    }
                )
                st.session_state.setdefault("discourse_labels", {})[claim_id] = record
    labels = [
        item.model_dump()
        for key, item in st.session_state.get("discourse_labels", {}).items()
        if key in available
    ]
    if labels:
        st.download_button(
            "Tải phiếu gán nhãn",
            json.dumps(labels, ensure_ascii=False, indent=2),
            "pv03-labels.json",
        )
    with st.expander("So sánh hai bộ nhãn"):
        first = st.file_uploader("Phiếu của người rà soát thứ nhất", type="json", key="pv03-first")
        second = st.file_uploader("Phiếu của người rà soát thứ hai", type="json", key="pv03-second")
        if first and second:
            try:
                left = load_annotations(first.getvalue(), available, codebook)
                right = load_annotations(second.getvalue(), available, codebook)
            except ValueError:
                st.error("Phiếu không hợp lệ hoặc khác phiên bản dữ liệu đang rà soát.")
                return
            scores = agreement(left, right, available)
            if scores:
                st.dataframe(scores, hide_index=True)
                st.caption(
                    "Tỷ lệ đồng thuận mô tả trên tập đã gán nhãn. Precision cần nhãn đối soát."
                )
            else:
                st.info("Chưa có cặp phiếu độc lập trên cùng nhận định.")
            adjudicated = [
                label for label in right.values() if label.review_status == "adjudicated"
            ]
            if adjudicated:
                precision = frame_precision(left, right, available)
                if precision:
                    st.dataframe(precision, hide_index=True)
                st.subheader("Nhóm nguồn và khung diễn ngôn")
                for role, role_name in codebook.source_roles.items():
                    for frame, frame_name in codebook.frames.items():
                        group = [
                            label
                            for label in adjudicated
                            if label.source_role == role and frame in label.frame_labels
                        ]
                        if group:
                            with st.expander(
                                f"{role_name} · {frame_name} · {len(group)} nhận định"
                            ):
                                for label in group:
                                    item = available[label.claim_id]
                                    st.text(item.text)
                                    st.link_button("Mở bằng chứng", item.url)
