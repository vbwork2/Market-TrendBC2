"""E2E flow page: each pipeline stage with real metrics, empty states and missing inputs."""

from typing import Any

import streamlit as st

from bc02.dashboard.data import CollectionView, FlowData, ProcessingView, RawInventory
from bc02.dashboard.theme import step_cards
from bc02.dashboard.time_display import (
    DATETIME_COLUMN_FORMAT,
    display_time,
    local_time,
    publication_table,
)
from bc02.pipeline.filtering import FILTER_LABELS, REASON_LABELS

DONE, PARTIAL, MISSING = "Đạt", "Một phần", "Chưa đạt"
HELD_LABELS = {
    "claim_rejected": "Verifier bác một claim",
    "verification_rejected": "Verifier bác toàn bộ bản tóm tắt",
    "invalid_verification_evidence": "Verifier trích dẫn sai nguồn",
    "invalid_claim_indices": "Verifier bỏ sót hoặc lặp claim",
    "invalid_evidence_id_or_source": "Trích dẫn sai đoạn nguồn",
    "missing_claims": "Tóm tắt không có claim",
    "output_token_limit": "Chạm giới hạn token đầu ra",
    "response_incomplete": "Phản hồi không hoàn tất",
    "budget_exhausted": "Hết ngân sách lượt chạy",
    "local_validation": "Kiểm tra cục bộ (schema, chủ đề, trích dẫn)",
}


def stage_states(
    enabled: int,
    collection: CollectionView | None,
    inventory: RawInventory,
    processing: ProcessingView | None,
    published: int,
    scope_count: int,
) -> list[tuple[str, str, str]]:
    saved = collection.total("saved") if collection else 0
    errors = int(processing.metrics.get("llm_errors", 0)) if processing else 0
    passed = sum(processing.publication.values()) if processing else 0
    return [
        ("Nguồn", DONE if enabled else MISSING, f"{enabled} nguồn bật"),
        (
            "Thu thập",
            MISSING if collection is None else DONE if saved else PARTIAL,
            "Chưa chạy" if collection is None else f"{saved} bài lưu ở lần gần nhất",
        ),
        (
            "Kho thô",
            DONE if inventory.eligible else PARTIAL if inventory.total else MISSING,
            f"{inventory.eligible} bài chờ LLM",
        ),
        (
            "Xử lý AI",
            MISSING
            if processing is None or processing.status == "processing_failed"
            else PARTIAL
            if errors or processing.status == "processing"
            else DONE,
            "Chưa chạy"
            if processing is None
            else "Xử lý thất bại"
            if processing.status == "processing_failed"
            else "Đang xử lý"
            if processing.status == "processing"
            else f"{errors} lỗi LLM",
        ),
        (
            "Publish gate",
            scope_state(passed, scope_count),
            "Chưa có kết quả"
            if not processing or not processing.gate
            else f"{passed}/{scope_count} scope đạt",
        ),
        (
            "Dashboard và Excel",
            scope_state(published, scope_count),
            f"{published}/{scope_count} scope có kỳ đã xuất bản",
        ),
    ]


def scope_state(ready: int, total: int) -> str:
    return MISSING if not ready else DONE if ready == total else PARTIAL


def percent(value: float) -> str:
    return f"{value:.1%}"


def render_stage_overview(data: FlowData) -> None:
    publications = data.publications()
    states = stage_states(
        sum(source.enabled for source in data.sources()),
        data.latest_collection(),
        data.raw_inventory(),
        data.latest_processing(),
        sum(item.published_run_id is not None for item in publications),
        len(publications),
    )
    step_cards(states)


def render_readiness(data: FlowData) -> None:
    readiness = data.readiness()
    with st.expander(
        f"Cấu hình chạy thật ({sum(item.ready for item in readiness)}/{len(readiness)} mục đạt)",
        expanded=not all(item.ready for item in readiness),
    ):
        st.caption(
            "Kiểm tra cấu hình tại máy chủ. Kết nối dịch vụ và publish gate được kiểm tra khi chạy."
        )
        st.dataframe(
            [
                {
                    "": DONE if item.ready else MISSING,
                    "Điều kiện": item.label,
                    "Hiện tại": item.detail,
                }
                for item in readiness
            ],
            hide_index=True,
        )


def render_scope_overview(data: FlowData, timezone: str) -> None:
    processing = data.latest_processing()
    if processing:
        st.caption(
            f"Lượt xử lý gần nhất {display_time(processing.started_at, timezone)} (giờ Hà Nội)"
        )
    for item in data.publications():
        st.markdown(f"**{item.name}**")
        checks = processing.gate.get(item.domain_id, ()) if processing else ()
        if checks:
            failed = [check for check in checks if not check.passed]
            if failed:
                st.caption(
                    "Bị giữ · " + " · ".join(f"{check.label} ({check.value})" for check in failed)
                )
            elif processing and processing.publication.get(item.domain_id):
                st.caption("Qua publish gate ở lượt gần nhất")
            else:
                st.caption("Chưa có kỳ xuất bản từ lượt gần nhất")
        else:
            st.caption("Chưa có kết quả publish gate ở lượt gần nhất")
        if item.published_at:
            st.write(
                "Dashboard và Excel lấy kỳ đã xuất bản ngày "
                f"{local_time(item.published_at, timezone):%d/%m/%Y} (giờ Hà Nội)."
            )
        else:
            st.write("Chưa có kỳ thật để hiển thị hoặc đưa vào Excel.")


def render_sources(data: FlowData) -> None:
    sources = data.sources()
    enabled = [source for source in sources if source.enabled]
    streams = sorted({source.stream for source in enabled})
    left, middle, right = st.columns(3)
    left.metric("Nguồn đang bật", f"{len(enabled)}/{len(sources)}")
    middle.metric("Luồng nguồn", len(streams), help=", ".join(streams))
    right.metric("Feed theo từ khóa", sum(source.query_feeds for source in enabled))
    st.dataframe(
        [
            {
                "Nguồn": source.name,
                "Nhóm": source.group,
                "Luồng": source.stream,
                "Khu vực": source.region,
                "Ngôn ngữ": ", ".join(source.languages),
                "Tier": source.tier,
                "Bật": source.enabled,
                "Feed từ khóa": source.query_feeds,
            }
            for source in sources
        ],
        hide_index=True,
    )


def render_collection_stats(data: FlowData, timezone: str) -> None:
    collection = data.latest_collection()
    if collection is None:
        st.info("Chưa có lần thu thập thật. Dùng nút Chạy thu thập thật ở phía trên để bắt đầu.")
    else:
        st.caption(
            f"Lần gần nhất: {display_time(collection.started_at, timezone)} (giờ Hà Nội)"
            f" · {collection.run_id}"
        )
        st.bar_chart(
            {
                "1 Tìm thấy": collection.total("discovered"),
                "2 Quá cũ": collection.total("too_old"),
                "3 Lạc đề": collection.total("off_topic"),
                "4 Đã tải": collection.total("fetched"),
                "5 Đã lưu": collection.total("saved"),
            },
            horizontal=True,
        )
        st.dataframe(
            [
                {
                    "Nguồn": funnel.source_id,
                    "Tìm thấy": funnel.discovered,
                    "Quá cũ": funnel.too_old,
                    "Lạc đề": funnel.off_topic,
                    "Đã tải": funnel.fetched,
                    "Lỗi": funnel.failed,
                    "Đã lưu": funnel.saved,
                    "Trúng chủ đề": percent(funnel.topical_rate),
                    "Ghi chú": funnel.error[:120],
                }
                for funnel in sorted(collection.sources, key=lambda item: -item.saved)
            ],
            hide_index=True,
        )


def render_inventory(data: FlowData, timezone: str) -> None:
    inventory = data.raw_inventory()
    publications = data.publications()
    left, middle, right = st.columns(3)
    left.metric("Bài thô", inventory.total)
    middle.metric("Chưa xử lý", inventory.unprocessed)
    right.metric(
        "Chờ LLM",
        inventory.eligible,
        help="Ứng viên qua bộ lọc scope và thị trường. Xử lý AI sẽ kiểm tra lại nội dung.",
    )
    if inventory.by_scope:
        names = {item.domain_id: item.name for item in publications}
        st.caption("Scope ứng viên qua bộ lọc, trước khi AI kiểm chứng")
        st.bar_chart(
            {names.get(scope, scope): count for scope, count in inventory.by_scope.items()},
            horizontal=True,
        )
    st.subheader("Bài đã thu thập")
    if inventory.by_filter:
        st.caption(
            " · ".join(
                f"{label}: {inventory.by_filter.get(key, 0)}"
                for key, label in FILTER_LABELS.items()
            )
        )
    if inventory.by_filter.get("unassessed"):
        st.info("Có bài chưa lọc hoặc kết quả lọc đã cũ. Bấm Lọc lại dữ liệu đã cào để cập nhật.")
    selected = st.selectbox(
        "Kết quả lọc",
        ["candidate", "review", "excluded", "unassessed", "all"],
        format_func=lambda key: FILTER_LABELS.get(key, "Tất cả"),
        key="raw_filter_status",
    )
    names = {item.domain_id: item.name for item in publications}
    scope = st.selectbox(
        "Scope nội dung",
        ["all", *names],
        format_func=lambda key: names.get(key, "Tất cả"),
        key="raw_filter_scope",
    )
    query = st.text_input("Tìm tiêu đề hoặc URL", key="raw_filter_query")
    documents = data.collected_documents(
        None if selected == "all" else selected,
        None if scope == "all" else scope,
        query,
        newest_published=True,
    )
    if documents:
        st.caption(
            f"{len(documents)}/{inventory.total} bài, xếp theo ngày đăng mới nhất. "
            "Đây là dữ liệu đầu vào, chưa phải báo cáo đã xuất bản. "
            "Từ khóa là bộ lọc sơ bộ, chưa chứng minh xu hướng. "
            "Các mốc thời gian hiển thị theo giờ Hà Nội (UTC+7)."
        )
        rows = [
            {
                "Tiêu đề": doc.title,
                "Link gốc": doc.url,
                "Nguồn": doc.source,
                "Ngày đăng": doc.published,
                "Thu thập": local_time(doc.collected_at, timezone),
                "Gặp gần nhất": local_time(doc.last_seen_at, timezone),
                "Ngôn ngữ": doc.language,
                "Scope gợi ý": ", ".join(doc.scopes),
                "Scope ứng viên": ", ".join(names.get(s, s) for s in doc.eligible_scopes),
                "Kết quả lọc": FILTER_LABELS[doc.filter_status],
                "Lý do": "; ".join(REASON_LABELS.get(r, r) for r in doc.filter_reasons),
                "Xử lý": "Đã đưa vào xử lý AI"
                if doc.processed
                else "Chờ xử lý AI"
                if doc.filter_status == "candidate"
                else "Chờ rà soát"
                if doc.filter_status == "review"
                else "Chưa lọc"
                if doc.filter_status == "unassessed"
                else "Không đưa vào xử lý AI",
            }
            for doc in documents
        ]
        st.dataframe(
            publication_table(rows, timezone),
            column_config={
                "Tiêu đề": st.column_config.TextColumn("Tiêu đề", width="large"),
                "Link gốc": st.column_config.LinkColumn(
                    "Link gốc", display_text="Mở nguồn", width="small"
                ),
                "Thu thập": st.column_config.DatetimeColumn(format=DATETIME_COLUMN_FORMAT),
                "Gặp gần nhất": st.column_config.DatetimeColumn(format=DATETIME_COLUMN_FORMAT),
            },
            hide_index=True,
        )
    else:
        st.info("Không có bài khớp bộ lọc. Chọn Tất cả để xem kho hoặc lọc lại dữ liệu đã cào.")


def render_processing_stats(data: FlowData, timezone: str) -> None:
    processing = data.latest_processing()
    readiness = data.readiness()
    if processing is None:
        llm = next(item for item in readiness if item.id == "llm")
        st.warning(
            "Chưa có kỳ xử lý thật. Cần LLM đã duyệt (" + llm.detail + "), rồi chạy "
            "`make process`. Tin chỉ được publish khi LLM kiểm chứng lần 2 với bài gốc."
        )
    else:
        metrics: dict[str, Any] = processing.metrics
        st.caption(
            f"Kỳ gần nhất: {display_time(processing.started_at, timezone)} (giờ Hà Nội)"
            f" · {processing.run_id}"
        )
        columns = st.columns(4)
        for column, (label, key) in zip(
            columns * 2,
            [
                ("Bài mới", "articles"),
                ("Quá cũ", "too_old"),
                ("Lần gọi LLM", "llm_attempts"),
                ("Lỗi LLM", "llm_errors"),
                ("Chưa kiểm chứng", "unverified"),
                ("Hoãn do hạn mức", "deferred"),
                ("Chi phí (USD)", "llm_cost"),
                ("Chờ xử lý lúc chạy", "pending"),
            ],
            strict=True,
        ):
            column.metric(label, metrics.get(key, 0))
        held = metrics.get("held_by_reason") or {}
        st.caption(
            f"Phân loại ngắn loại {metrics.get('triage_rejected', 0)} tin không liên quan"
            f" · {metrics.get('repaired', 0)} tin qua kiểm chứng sau một lần sửa."
            " Gate vẫn tính mọi tin bị giữ là lỗi LLM."
        )
        if held:
            st.dataframe(
                [
                    {"Lý do bị giữ": HELD_LABELS.get(reason, reason), "Số tin": count}
                    for reason, count in sorted(held.items(), key=lambda item: -item[1])
                ],
                hide_index=True,
            )


def render_publish_gate(data: FlowData) -> None:
    processing = data.latest_processing()
    readiness = data.readiness()
    if processing is None or not processing.gate:
        streams_check = next(item for item in readiness if item.id == "streams")
        st.info(
            "Chưa có kết quả publish gate cho dữ liệu thật. Với cấu hình hiện tại, luồng nguồn "
            f"đang là {streams_check.detail}"
            + ("." if streams_check.ready else ", nên scope sẽ bị giữ lại.")
        )
    else:
        for scope, checks in processing.gate.items():
            passed = processing.publication.get(scope, False)
            st.markdown(f"**{scope}**: {'xuất bản' if passed else 'giữ kỳ cũ'}")
            st.dataframe(
                [
                    {
                        "": DONE if check.passed else MISSING,
                        "Điều kiện": check.label,
                        "Giá trị": str(check.value),
                        "Ngưỡng": check.threshold,
                    }
                    for check in checks
                ],
                hide_index=True,
            )


def render_publications(data: FlowData, timezone: str) -> None:
    publications = data.publications()
    for item in publications:
        if item.published_run_id and item.published_at:
            st.success(
                f"{item.name}: đang hiện kỳ {local_time(item.published_at, timezone):%d/%m/%Y}"
                f" ({item.published_run_id})"
            )
        else:
            st.info(f"{item.name}: chưa có kỳ thật nào được xuất bản.")
    st.caption("Các trang Tổng quan, Danh sách tin và Xu hướng chỉ hiện dữ liệu thật đã xuất bản.")


def render_flow(data: FlowData, timezone: str, overview: bool = True) -> None:
    """Compose the complete read-only flow for diagnostics and integration checks."""
    if overview:
        render_stage_overview(data)
    render_readiness(data)
    st.subheader("Nguồn được cấu hình")
    render_sources(data)
    st.subheader("Kết quả thu thập")
    render_collection_stats(data, timezone)
    st.subheader("Kho dữ liệu đầu vào")
    render_inventory(data, timezone)
    st.subheader("Kết quả xử lý AI")
    render_processing_stats(data, timezone)
    st.subheader("Điều kiện xuất bản")
    render_publish_gate(data)
    st.subheader("Kỳ đang hiển thị")
    render_publications(data, timezone)
