"""Pipeline pages: each stage with real metrics, empty states and missing inputs."""

from typing import Any

import streamlit as st

from bc02.dashboard.charts import bar_chart
from bc02.dashboard.data import CollectionView, FlowData, ProcessingView, RawInventory
from bc02.dashboard.theme import step_cards
from bc02.dashboard.time_display import display_time, local_time
from bc02.pipeline.filtering import FILTER_LABELS

DONE, PARTIAL, MISSING = "Đạt", "Một phần", "Chưa đạt"
HELD_LABELS = {
    "claim_rejected": "Verifier bác một claim",
    "verification_rejected": "Verifier bác toàn bộ bản tóm tắt",
    "invalid_verification_evidence": "Verifier trích dẫn sai nguồn",
    "invalid_claim_indices": "Verifier bỏ sót hoặc lặp claim",
    "invalid_evidence_id_or_source": "Trích dẫn sai đoạn nguồn",
    "missing_claims": "Tóm tắt không có claim",
    "claim_text_mismatch": "Claim không chép đúng chữ của trường",
    "summary_not_covered": "Có câu tóm tắt không có claim",
    "single_source_contradiction": "Mâu thuẫn chỉ trong một tài liệu",
    "not_vietnamese": "Tiêu đề hoặc tóm tắt không phải tiếng Việt",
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


def render_scope_status(data: FlowData, timezone: str, detailed: bool = False) -> None:
    """One card per scope: gate verdict, shown period and, when detailed, every check."""
    processing = data.latest_processing()
    if processing:
        st.caption(
            f"Lượt xử lý gần nhất {display_time(processing.started_at, timezone)} (giờ Hà Nội)"
        )
    elif detailed:
        streams = next(item for item in data.readiness() if item.id == "streams")
        st.info(
            "Chưa có kết quả publish gate cho dữ liệu thật. Với cấu hình hiện tại, luồng nguồn "
            f"đang là {streams.detail}" + ("." if streams.ready else ", nên scope sẽ bị giữ lại.")
        )
    publications = data.publications()
    for column, item in zip(st.columns(len(publications) or 1), publications, strict=False):
        checks = processing.gate.get(item.domain_id, ()) if processing else ()
        passed = bool(processing and processing.publication.get(item.domain_id))
        with column, st.container(key=f"section-scope-{item.domain_id}", border=True):
            verdict = (" · xuất bản" if passed else " · giữ kỳ cũ") if checks else ""
            st.markdown(f"**{item.name}**{verdict}")
            failed = [check for check in checks if not check.passed]
            st.caption(
                "Chưa có kết quả publish gate ở lượt gần nhất"
                if not checks
                else "Bị giữ · " + " · ".join(f"{c.label} ({c.value})" for c in failed)
                if failed
                else "Qua publish gate ở lượt gần nhất"
                if passed
                else "Chưa có kỳ xuất bản từ lượt gần nhất"
            )
            if item.published_at:
                st.write(
                    f"Đang hiển thị kỳ {local_time(item.published_at, timezone):%d/%m/%Y}"
                    f" ({item.published_run_id}) trên dashboard và Excel."
                )
            else:
                st.write("Chưa có kỳ thật để hiển thị hoặc đưa vào Excel.")
            if detailed and checks:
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
                    use_container_width=True,
                )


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
        bar_chart(
            {
                "Tìm thấy": collection.total("discovered"),
                "Quá cũ": collection.total("too_old"),
                "Lạc đề": collection.total("off_topic"),
                "Đã tải": collection.total("fetched"),
                "Đã lưu": collection.total("saved"),
            },
            "Số bài",
            ordered=True,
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
    left, middle, right = st.columns(3)
    left.metric("Bài thô", inventory.total)
    middle.metric("Chưa xử lý", inventory.unprocessed)
    right.metric(
        "Chờ LLM",
        inventory.eligible,
        help="Ứng viên qua bộ lọc scope và thị trường. Xử lý AI sẽ kiểm tra lại nội dung.",
    )
    if inventory.by_filter.get("unassessed"):
        st.info("Có bài chưa lọc hoặc kết quả lọc đã cũ. Bấm Lọc lại dữ liệu đã cào để cập nhật.")
    names = {item.domain_id: item.name for item in data.publications()}
    chart_left, chart_right = st.columns(2)
    with chart_left:
        st.markdown("**Kết quả lọc**")
        bar_chart(
            {label: inventory.by_filter.get(key, 0) for key, label in FILTER_LABELS.items()},
            "Số bài",
            ordered=True,
        )
    with chart_right:
        st.markdown("**Scope ứng viên, trước khi AI kiểm chứng**")
        bar_chart(
            {names.get(scope, scope): count for scope, count in inventory.by_scope.items()},
            "Số bài",
        )
    st.caption("Xem và lọc từng bài ở trang Kho bài đã cào. Đây là dữ liệu đầu vào, chưa xuất bản.")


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
        for column, (label, key) in zip(
            st.columns(4),
            [
                ("Bài mới", "articles"),
                ("Lần gọi LLM", "llm_attempts"),
                ("Lỗi LLM", "llm_errors"),
                ("Chi phí (USD)", "llm_cost"),
            ],
            strict=True,
        ):
            column.metric(label, metrics.get(key, 0))
        st.caption(
            " · ".join(
                f"{label}: {metrics.get(key, 0)}"
                for label, key in [
                    ("Quá cũ", "too_old"),
                    ("Chưa kiểm chứng", "unverified"),
                    ("Hoãn do hạn mức", "deferred"),
                    ("Chờ xử lý lúc chạy", "pending"),
                ]
            )
        )
        st.caption(
            f"Phân loại ngắn loại {metrics.get('triage_rejected', 0)} tin không liên quan"
            f" · {metrics.get('repaired', 0)} tin qua kiểm chứng sau một lần sửa."
            " Gate vẫn tính mọi tin bị giữ là lỗi LLM."
        )
        held = {
            HELD_LABELS.get(reason, reason): count
            for reason, count in sorted(
                (metrics.get("held_by_reason") or {}).items(), key=lambda item: -item[1]
            )
        }
        if held:
            st.markdown("**Lý do bị giữ**")
            bar_chart(held, "Số tin")
            with st.expander("Bảng số liệu"):
                st.dataframe(
                    [{"Lý do bị giữ": label, "Số tin": count} for label, count in held.items()],
                    hide_index=True,
                    use_container_width=True,
                )
