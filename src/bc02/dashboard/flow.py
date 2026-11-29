"""Pipeline pages: each stage with real metrics, empty states and missing inputs."""

from typing import Any

import streamlit as st

from bc02.dashboard.charts import bar_chart
from bc02.dashboard.data import CollectionView, FlowData, ProcessingView, RawInventory
from bc02.dashboard.theme import badge_html, empty_state, metric_cards, step_cards
from bc02.dashboard.time_display import display_time, period_label, period_labels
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
    labels: dict[str, str] = {}
    is_latest = True
    if detailed:
        history = data.processing_history()
        if history:
            labels = period_labels(
                {run.run_id: run.started_at for run in reversed(history)}, timezone
            )
            selected = st.selectbox(
                "Kỳ xử lý",
                list(reversed(labels)),
                format_func=labels.__getitem__,
                key="publication_period",
            )
            selected_index = next(
                index for index, run in enumerate(history) if run.run_id == selected
            )
            is_latest = selected_index == 0
            history = history[selected_index:]
        else:
            streams = next(item for item in data.readiness() if item.id == "streams")
            st.info(
                f"Chưa có kết quả publish gate cho dữ liệu thật. {streams.detail}."
                + ("" if streams.ready else " Cấu hình nguồn hiện tại chưa đạt ngưỡng.")
            )
        processing = history[0] if history else None
        publications = data.publications(history)
    else:
        processing = data.latest_processing()
        if processing:
            st.caption(
                f"Lượt xử lý gần nhất {display_time(processing.started_at, timezone)} (giờ Hà Nội)"
            )
        publications = data.publications()

    run_label = "lượt gần nhất" if is_latest else "lượt này"
    for index, item in enumerate(publications):
        if index % 2 == 0:
            columns = st.columns(2)
        checks = processing.gate.get(item.domain_id, ()) if processing else ()
        passed = bool(processing and processing.publication.get(item.domain_id))
        with columns[index % 2], st.container(key=f"section-scope-{item.domain_id}", border=True):
            verdict = (" · xuất bản" if passed else " · giữ kỳ cũ") if checks else ""
            st.markdown(f"**{item.name}**{verdict}")
            label, tone = (
                ("Chưa có kết quả", "neutral")
                if not checks
                else ("Đạt", "success")
                if passed
                else ("Bị giữ", "warning")
            )
            st.html(badge_html(label, tone))
            failed = [check for check in checks if not check.passed]
            st.caption(
                f"Chưa có kết quả publish gate ở {run_label}"
                if not checks
                else "Bị giữ · " + " · ".join(f"{c.label} ({c.value})" for c in failed)
                if failed
                else f"Qua publish gate ở {run_label}"
                if passed
                else f"Chưa có kỳ xuất bản từ {run_label}"
            )
            if item.published_at:
                label = labels.get(item.published_run_id or "") or period_label(
                    item.published_at, timezone
                )
                if is_latest:
                    st.write(f"Đang hiển thị {label} trên dashboard và Excel.")
                else:
                    st.write(f"Dashboard và Excel dùng {label} sau lượt này.")
            elif not is_latest:
                st.write("Chưa có kỳ xuất bản tính đến lượt này.")
            else:
                st.write("Chưa có kỳ thật để hiển thị hoặc đưa vào Excel.")
            if detailed and checks:
                st.dataframe(
                    [
                        {
                            "Kết quả": DONE if check.passed else MISSING,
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
    stream, availability = st.columns(2)
    selected_streams = stream.multiselect("Luồng thu thập", sorted({s.stream for s in sources}))
    status = availability.selectbox("Trạng thái nguồn", ["Tất cả", "Đang bật", "Đã tắt"])
    shown = [
        source
        for source in sources
        if (not selected_streams or source.stream in selected_streams)
        and (status == "Tất cả" or source.enabled == (status == "Đang bật"))
    ]
    if not shown:
        empty_state("Không có nguồn khớp", "Thử mở rộng bộ lọc nguồn.")
        return
    st.caption(f"{len(shown):,} nguồn phù hợp / {len(sources):,} nguồn cấu hình")
    st.dataframe(
        [
            {
                "Nguồn": source.name,
                "Nhóm": source.group,
                "Luồng": source.stream,
                "Khu vực": source.region,
                "Ngôn ngữ": ", ".join(source.languages),
                "Tier": source.tier,
                "Trạng thái": "Đang bật" if source.enabled else "Đã tắt",
                "Feed từ khóa": source.query_feeds,
            }
            for source in shown
        ],
        hide_index=True,
        width="stretch",
    )


def render_collection_stats(data: FlowData, timezone: str) -> None:
    collection = data.latest_collection()
    if collection is None:
        st.info("Chưa có lần thu thập thật. Dùng nút Chạy thu thập thật ở phía trên để bắt đầu.")
    else:
        st.caption(f"Lần gần nhất · {display_time(collection.started_at, timezone)} (giờ Hà Nội)")
        metric_cards(
            [
                ("Link đã phát hiện", collection.total("discovered")),
                ("Bài đã tải", collection.total("fetched")),
                ("Bài đã lưu", collection.total("saved")),
            ]
        )
        st.caption(
            "Số liệu thu thập và sàng lọc đầu vào. Kết quả xuất bản nằm ở Kiểm tra xuất bản."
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
    with st.container(horizontal=True, gap="small"):
        for item in readiness:
            if item.id in {"llm", "embedding"}:
                st.html(
                    badge_html(
                        f"{item.label} · {'Cấu hình đạt' if item.ready else 'Cần cấu hình'}",
                        "success" if item.ready else "warning",
                    )
                )
    if processing is None:
        llm = next(item for item in readiness if item.id == "llm")
        st.warning(
            "Chưa có kỳ xử lý thật. Cần LLM đã duyệt (" + llm.detail + "), rồi chạy "
            "`make process`. Tin chỉ được publish khi LLM kiểm chứng lần 2 với bài gốc."
        )
    else:
        metrics: dict[str, Any] = processing.metrics
        st.caption(f"Gần nhất · {period_label(processing.started_at, timezone)} (giờ Hà Nội)")
        status = {
            "processing": ("Đang xử lý AI", "info"),
            "processing_failed": ("Xử lý AI thất bại", "error"),
            "published": ("Đã xuất bản", "success"),
            "held": ("Giữ kỳ cũ", "warning"),
        }
        st.html(badge_html(*status.get(processing.status, (processing.status, "neutral"))))
        metric_cards(
            [
                ("Bài mới", metrics.get("articles", 0)),
                ("Lần gọi LLM", metrics.get("llm_attempts", 0)),
                ("Lỗi LLM", metrics.get("llm_errors", 0)),
                ("Chi phí (USD)", metrics.get("llm_cost", 0)),
            ]
        )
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
