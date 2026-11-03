"""E2E flow page: each pipeline stage with real metrics, empty states and missing inputs."""

from typing import Any

import streamlit as st

from bc02.dashboard.data import CollectionView, FlowData, ProcessingView, RawInventory
from bc02.dashboard.theme import step_cards

DONE, PARTIAL, MISSING = "Đạt", "Một phần", "Chưa đạt"


def stage_states(
    enabled: int,
    collection: CollectionView | None,
    inventory: RawInventory,
    processing: ProcessingView | None,
    published: int,
) -> list[tuple[str, str, str]]:
    saved = collection.total("saved") if collection else 0
    errors = int(processing.metrics.get("llm_errors", 0)) if processing else 0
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
            MISSING if processing is None else PARTIAL if errors else DONE,
            "Chưa chạy" if processing is None else f"{errors} lỗi LLM",
        ),
        (
            "Publish gate",
            DONE if processing and any(processing.publication.values()) else MISSING,
            "Chưa có kỳ" if processing is None else processing.status,
        ),
        ("Dashboard", DONE if published else MISSING, f"{published} scope có kỳ thật"),
    ]


def percent(value: float) -> str:
    return f"{value:.1%}"


def render_stage_overview(data: FlowData) -> None:
    states = stage_states(
        sum(source.enabled for source in data.sources()),
        data.latest_collection(),
        data.raw_inventory(),
        data.latest_processing(),
        sum(item.published_run_id is not None for item in data.publications()),
    )
    step_cards(states)


def render_readiness(data: FlowData) -> None:
    readiness = data.readiness()
    with st.expander(
        f"Điều kiện chạy thật: {sum(item.ready for item in readiness)}/{len(readiness)} đạt",
        expanded=not all(item.ready for item in readiness),
    ):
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


def render_sources(data: FlowData) -> None:
    sources = data.sources()
    enabled = [source for source in sources if source.enabled]
    st.subheader("Nguồn được cấu hình")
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


def render_collection_stats(data: FlowData) -> None:
    collection = data.latest_collection()
    st.subheader("Kết quả thu thập")
    if collection is None:
        st.info("Chưa có lần thu thập thật. Dùng nút Chạy thu thập thật ở phía trên để bắt đầu.")
    else:
        st.caption(
            f"Lần gần nhất: {collection.started_at:%Y-%m-%d %H:%M} UTC · {collection.run_id}"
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


def render_inventory(data: FlowData) -> None:
    inventory = data.raw_inventory()
    publications = data.publications()
    st.subheader("Kho dữ liệu đầu vào")
    left, middle, right = st.columns(3)
    left.metric("Bài thô", inventory.total)
    middle.metric("Chưa xử lý", inventory.unprocessed)
    right.metric(
        "Chờ LLM",
        inventory.eligible,
        help="Bài chưa xử lý có scope gợi ý theo từ khóa; bài không có scope không gửi LLM.",
    )
    if inventory.by_scope:
        names = {item.domain_id: item.name for item in publications}
        st.caption("Scope gợi ý theo từ khóa, trước khi LLM chấm")
        st.bar_chart(
            {names.get(scope, scope): count for scope, count in inventory.by_scope.items()},
            horizontal=True,
        )
    st.subheader("Bài đã thu thập")
    documents = data.collected_documents()
    if documents:
        st.caption(
            f"{len(documents)}/{inventory.total} bài gần nhất. Đây là dữ liệu đầu vào, "
            "chưa phải báo cáo đã xuất bản; scope chỉ là gợi ý theo từ khóa."
        )
        st.dataframe(
            [
                {
                    "Tiêu đề": doc.title,
                    "Link gốc": doc.url,
                    "Nguồn": doc.source,
                    "Ngày đăng": doc.published,
                    "Thu thập (UTC)": doc.collected_at,
                    "Gặp gần nhất (UTC)": doc.last_seen_at,
                    "Ngôn ngữ": doc.language,
                    "Scope gợi ý": ", ".join(doc.scopes),
                    "Xử lý": "Đã đưa vào xử lý AI" if doc.processed else "Chờ xử lý AI",
                }
                for doc in documents
            ],
            column_config={
                "Tiêu đề": st.column_config.TextColumn("Tiêu đề", width="large"),
                "Link gốc": st.column_config.LinkColumn(
                    "Link gốc", display_text="Mở nguồn", width="small"
                ),
            },
            hide_index=True,
        )
    else:
        st.info("Chưa có bài thật được lưu. Bấm Chạy thu thập thật để lấy dữ liệu.")


def render_processing_stats(data: FlowData) -> None:
    processing = data.latest_processing()
    readiness = data.readiness()
    st.subheader("Kết quả xử lý AI")
    if processing is None:
        llm = next(item for item in readiness if item.id == "llm")
        st.warning(
            "Chưa có kỳ xử lý thật. Cần LLM đã duyệt (" + llm.detail + "), rồi chạy "
            "`make process`. Tin chỉ được publish khi LLM kiểm chứng lần 2 với bài gốc."
        )
    else:
        metrics: dict[str, Any] = processing.metrics
        st.caption(f"Kỳ gần nhất: {processing.started_at:%Y-%m-%d %H:%M} UTC · {processing.run_id}")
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


def render_publish_gate(data: FlowData) -> None:
    processing = data.latest_processing()
    readiness = data.readiness()
    st.subheader("Điều kiện xuất bản")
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


def render_publications(data: FlowData) -> None:
    publications = data.publications()
    st.subheader("Kỳ đang hiển thị")
    for item in publications:
        if item.published_run_id and item.published_at:
            st.success(
                f"{item.name}: đang hiện kỳ {item.published_at:%Y-%m-%d} ({item.published_run_id})"
            )
        else:
            st.info(f"{item.name}: chưa có kỳ thật nào được xuất bản.")
    st.caption("Các trang Tổng quan, Danh sách tin và Xu hướng chỉ hiện dữ liệu thật đã xuất bản.")


def render_flow(data: FlowData, overview: bool = True) -> None:
    """Compose the complete read-only flow for diagnostics and integration checks."""
    if overview:
        render_stage_overview(data)
    render_readiness(data)
    render_sources(data)
    render_collection_stats(data)
    render_inventory(data)
    render_processing_stats(data)
    render_publish_gate(data)
    render_publications(data)
