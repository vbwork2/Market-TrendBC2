"""Read-only workspace for inspecting collected metadata before publication."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from html import escape
from math import ceil
from urllib.parse import urlsplit

import streamlit as st

from bc02.config import Configuration
from bc02.dashboard.data import CollectedDocument, FlowData
from bc02.dashboard.theme import empty_state
from bc02.dashboard.time_display import (
    DATETIME_COLUMN_FORMAT,
    display_time,
    local_time,
    publication_sort_key,
    publication_table,
)
from bc02.pipeline.filtering import FILTER_LABELS, REASON_LABELS

STREAM_LABELS = {
    "newsletter_website": "RSS / Website",
    "web_crawl": "Web crawl",
    "search_engine": "Tìm kiếm",
    "social_community": "Mạng xã hội / Cộng đồng",
}


@dataclass(frozen=True)
class HubFilters:
    query: str = ""
    sources: tuple[str, ...] = ()
    languages: tuple[str, ...] = ()
    streams: tuple[str, ...] = ()
    regions: tuple[str, ...] = ()
    scopes: tuple[str, ...] = ()
    statuses: tuple[str, ...] = ()
    processing: str = "all"
    dates: tuple[date, ...] = ()


def filter_documents(
    documents: Sequence[CollectedDocument], filters: HubFilters, timezone: str
) -> list[CollectedDocument]:
    """Apply every filter to the full inventory before sorting and pagination."""
    result = []
    words = filters.query.casefold().split()
    for doc in documents:
        searchable = f"{doc.title} {doc.url} {doc.source}".casefold()
        if not all(word in searchable for word in words):
            continue
        if any(
            selected and value not in selected
            for selected, value in (
                (filters.sources, doc.source_id),
                (filters.languages, doc.language),
                (filters.streams, doc.stream),
                (filters.regions, doc.region),
                (filters.statuses, doc.filter_status),
            )
        ):
            continue
        scopes = doc.scopes if doc.filter_status == "unassessed" else doc.relevant_scopes
        if filters.scopes and not set(filters.scopes).intersection(scopes):
            continue
        if filters.processing != "all" and doc.processed != (filters.processing == "processed"):
            continue
        collected = local_time(doc.collected_at, timezone).date()
        if filters.dates and collected < filters.dates[0]:
            continue
        if len(filters.dates) > 1 and collected > filters.dates[1]:
            continue
        result.append(doc)
    return result


def processing_label(doc: CollectedDocument) -> str:
    if doc.processed:
        return "Đã đưa vào xử lý AI"
    return {
        "candidate": "Chờ xử lý AI",
        "review": "Chờ rà soát",
        "unassessed": "Chưa lọc",
    }.get(doc.filter_status, "Không đưa vào xử lý AI")


def reset_filters() -> None:
    for key in list(st.session_state):
        if isinstance(key, str) and key.startswith("hub_"):
            del st.session_state[key]


def render_document(doc: CollectedDocument, names: dict[str, str], timezone: str) -> None:
    with st.container(border=True):
        st.caption(f"{doc.source} · {doc.language} · {STREAM_LABELS.get(doc.stream, doc.stream)}")
        # Titles and filter reasons come from untrusted sources; render them as escaped text.
        st.html(f'<div class="story-title">{escape(doc.title)}</div>')
        left, right = st.columns([3, 1])
        with left:
            scopes = doc.scopes if doc.filter_status == "unassessed" else doc.relevant_scopes
            st.write(FILTER_LABELS.get(doc.filter_status, doc.filter_status))
            st.caption(
                "Scope sơ bộ: " + (", ".join(names.get(s, s) for s in scopes) or "Chưa xác định")
            )
            st.caption(
                f"Ngày đăng: {display_time(doc.published, timezone)} · "
                f"Thu thập: {display_time(doc.collected_at, timezone)}"
            )
        with right:
            st.caption(processing_label(doc))
            if urlsplit(doc.url).scheme in {"http", "https"}:
                st.link_button("Mở bài gốc", doc.url, use_container_width=True)
        with st.expander("Chi tiết thu thập", expanded=False):
            st.text(doc.url)
            st.caption(f"Khu vực nguồn: {doc.region} · Mã nguồn: {doc.source_id}")
            st.caption("Gặp gần nhất: " + display_time(doc.last_seen_at, timezone))
            st.text(
                "; ".join(REASON_LABELS.get(r, r) for r in doc.filter_reasons)
                or "Chưa có lý do lọc"
            )


def render_hub(data: FlowData, config: Configuration) -> None:
    documents = data.collected_documents(preview=False)
    timezone = config.pipeline.timezone
    names = {pack.domain_id: pack.name for pack in config.domains}
    source_counts = Counter(doc.source_id for doc in documents)
    source_names = {
        **{source.id: source.name for source in data.sources() if source.enabled},
        **{doc.source_id: doc.source for doc in documents},
    }
    columns = st.columns(4)
    for column, label, value in zip(
        columns,
        ["Bài đã cào", "Nguồn có bài", "Ứng viên thị trường", "Chưa xử lý AI"],
        [
            len(documents),
            len(source_counts),
            sum(doc.filter_status == "candidate" for doc in documents),
            sum(not doc.processed for doc in documents),
        ],
        strict=True,
    ):
        column.metric(label, value)
    st.caption(
        "Kho đầu vào thật · Chỉ hiển thị tiêu đề, link và metadata, chưa phải báo cáo xuất bản. "
        "Scope và tín hiệu thị trường là kết quả lọc sơ bộ. "
        "Khu vực nguồn không phải thị trường bài viết."
    )
    if not documents:
        empty_state(
            "Kho bài đang trống", "Mở Thu thập dữ liệu để chạy thu thập thật từ nguồn đã duyệt."
        )
        return
    st.subheader("Bộ lọc bài đã cào")
    with st.container(key="section-hub-filters", border=True):
        search, refresh, reset = st.columns([4, 1, 1], vertical_alignment="bottom")
        query = search.text_input("Tìm tiêu đề, nguồn hoặc URL", key="hub_query")
        refresh.button("Làm mới", key="hub_refresh", use_container_width=True)
        reset.button(
            "Xóa bộ lọc", on_click=reset_filters, key="reset_hub_filters", use_container_width=True
        )
        first, second, third, fourth = st.columns(4)
        sources = first.multiselect(
            "Nguồn",
            sorted(source_names),
            format_func=lambda s: f"{source_names[s]} ({source_counts[s]} bài)",
            key="hub_sources",
        )
        languages = second.multiselect(
            "Ngôn ngữ", sorted({doc.language for doc in documents}), key="hub_languages"
        )
        streams = third.multiselect(
            "Luồng thu thập",
            sorted({doc.stream for doc in documents}),
            format_func=lambda s: STREAM_LABELS.get(s, s),
            key="hub_streams",
        )
        regions = fourth.multiselect(
            "Khu vực nguồn", sorted({doc.region for doc in documents}), key="hub_regions"
        )
        first, second, third, fourth = st.columns(4)
        scopes = first.multiselect(
            "Scope sơ bộ", list(names), format_func=lambda s: names[s], key="hub_scopes"
        )
        statuses = second.multiselect(
            "Kết quả lọc",
            list(FILTER_LABELS),
            format_func=lambda s: FILTER_LABELS[s],
            key="hub_statuses",
        )
        processing = third.selectbox(
            "Xử lý AI",
            ["all", "pending", "processed"],
            format_func=lambda s: {
                "all": "Tất cả",
                "pending": "Chưa xử lý",
                "processed": "Đã xử lý",
            }[s],
            key="hub_processing",
        )
        dates = fourth.date_input("Khoảng ngày thu thập", value=[], key="hub_dates")
    filters = HubFilters(
        query,
        tuple(sources),
        tuple(languages),
        tuple(streams),
        tuple(regions),
        tuple(scopes),
        tuple(statuses),
        processing,
        tuple(dates) if isinstance(dates, tuple) else (),
    )
    matched = filter_documents(documents, filters, timezone)
    with st.container(key="section-hub-display", border=True):
        first, second, third = st.columns([2, 2, 1])
        sort = first.selectbox(
            "Sắp xếp",
            ["newest", "published", "oldest", "title", "source"],
            format_func=lambda s: {
                "newest": "Thu thập mới nhất",
                "published": "Đăng mới nhất",
                "oldest": "Thu thập cũ nhất",
                "title": "Tiêu đề A–Z",
                "source": "Nguồn A–Z",
            }[s],
            key="hub_sort",
        )
        view = second.radio(
            "Cách xem", ["Thẻ bài", "Bảng dữ liệu"], horizontal=True, key="hub_view"
        )
        size = third.selectbox(
            "Bài mỗi trang",
            sorted(
                {
                    config.pipeline.dashboard.stories_per_page,
                    config.pipeline.dashboard.collected_preview_rows,
                }
            ),
            key="hub_size",
        )
    if sort == "published":
        matched.sort(key=lambda doc: publication_sort_key(doc.published, timezone), reverse=True)
    else:
        matched.sort(
            key=lambda doc: (
                doc.title.casefold()
                if sort == "title"
                else doc.source.casefold()
                if sort == "source"
                else local_time(doc.collected_at, timezone)
            ),
            reverse=sort == "newest",
        )
    st.subheader(f"{len(matched):,} bài khớp / {len(documents):,} bài trong kho")
    with st.container(key="section-hub-results", border=True):
        if not matched:
            empty_state(
                "Không có bài khớp", "Thử bớt điều kiện hoặc bấm Xóa bộ lọc để xem toàn bộ kho."
            )
            return
        pages = ceil(len(matched) / size)
        # A changed filter must never strand the reader on an invalid or unrelated page.
        signature = (filters, sort, size)
        if st.session_state.get("hub_signature") != signature:
            st.session_state["hub_page"] = 1
            st.session_state["hub_signature"] = signature
        page = st.selectbox("Trang", range(1, pages + 1), key="hub_page")
        start = (page - 1) * size
        shown = matched[start : start + size]
        st.caption(f"Đang xem {start + 1}–{start + len(shown)} · Trang {page}/{pages} · Giờ Hà Nội")
    if view == "Thẻ bài":
        for doc in shown:
            render_document(doc, names, timezone)
    else:
        rows = [
            {
                "Tiêu đề": doc.title,
                "Link gốc": doc.url,
                "Nguồn": doc.source,
                "Ngôn ngữ": doc.language,
                "Luồng": STREAM_LABELS.get(doc.stream, doc.stream),
                "Khu vực nguồn": doc.region,
                "Ngày đăng": doc.published,
                "Thu thập": local_time(doc.collected_at, timezone),
                "Gặp gần nhất": local_time(doc.last_seen_at, timezone),
                "Scope sơ bộ": ", ".join(
                    names.get(scope, scope)
                    for scope in (
                        doc.scopes if doc.filter_status == "unassessed" else doc.relevant_scopes
                    )
                ),
                "Kết quả lọc": FILTER_LABELS.get(doc.filter_status, doc.filter_status),
                "Lý do lọc": "; ".join(REASON_LABELS.get(r, r) for r in doc.filter_reasons),
                "Xử lý": processing_label(doc),
            }
            for doc in shown
        ]
        st.dataframe(
            publication_table(rows, timezone),
            column_config={
                "Link gốc": st.column_config.LinkColumn(display_text="Mở bài gốc"),
                "Tiêu đề": st.column_config.TextColumn("Tiêu đề", width="large"),
                "Thu thập": st.column_config.DatetimeColumn(format=DATETIME_COLUMN_FORMAT),
                "Gặp gần nhất": st.column_config.DatetimeColumn(format=DATETIME_COLUMN_FORMAT),
            },
            hide_index=True,
            use_container_width=True,
        )
