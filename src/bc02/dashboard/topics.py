"""Reader workflow for following topics and opening evidence in published snapshots."""

from collections.abc import Callable
from datetime import UTC

import streamlit as st
from sqlalchemy import Engine

from bc02.assistant.profile import facets, matches, watched_names
from bc02.assistant.summaries import cited_topic_lines, mark_read, read_marker
from bc02.assistant.summaries import latest as latest_topic_summary
from bc02.chat.context import ChatContext
from bc02.config import Configuration
from bc02.dashboard.briefs import select_item
from bc02.dashboard.chat import hand_off
from bc02.dashboard.follows import Follows
from bc02.dashboard.information_flow import render_flow, render_story_facts, render_trail
from bc02.dashboard.market import render_digest, render_signals
from bc02.dashboard.profile import (
    configure_filters,
    current_user,
    reader_profile,
    record_event,
    render_setup,
)
from bc02.dashboard.stories import normalized
from bc02.dashboard.time_display import display_time, period_label
from bc02.dashboard.watch import render_watches
from bc02.delivery.excel import NOTICE
from bc02.pipeline.entities import load_entities
from bc02.pipeline.insights import FACT_KINDS, evidence_text, published_after
from bc02.pipeline.topic_profiles import (
    Change,
    Row,
    Topic,
    catalogue,
    changes,
    day,
    evidence_rows,
    matching,
    story_version,
    timeline,
    timeline_date,
)
from bc02.pipeline.trends import unique_rows, week_range

Navigate = Callable[[str], None]
FOLLOW_LABEL = "Theo dõi chung trên máy này"


def open_topic(
    topic: str, navigate: Navigate, change: Change | None = None, assistant: Engine | None = None
) -> None:
    if topic:
        row = change.row if change else {"domain_id": topic.split("/", 1)[0]}
        record_event(assistant, "open_topic", topic, row)
    st.session_state["topic_profile"] = topic
    st.session_state["topic_opened_change"] = change
    if change:
        st.session_state[f"topic-until-{topic}"] = change.row["week"]
        st.session_state[f"profile-tab-{topic}"] = "Diễn biến"
    navigate("Chủ đề")


def open_chat(topic: Topic, navigate: Navigate, rows: list[Row], row: Row | None = None) -> None:
    defaults = st.session_state.get("update_profile_defaults")
    prefer_profile = (
        defaults
        and any(defaults[1].values())
        and not st.session_state.get("update_filters_edited", False)
    )
    country = (
        tuple(st.session_state.get("update_country", ())) if row and not prefer_profile else ()
    )
    if row and not country:
        country = (row["country"],)
    start, end = st.session_state.get("update_dates", (None, None)) if row else (None, None)
    hand_off(
        ChatContext(
            topic_id=topic.id,
            domains=(topic.scope,),
            countries=country,
            start=start,
            end=end,
            snapshots=tuple(sorted({(item["domain_id"], item["run_id"]) for item in rows})),
            entity=story_version(row) if row else None,
        ),
        f"Nguồn nào hỗ trợ thông tin này? {row['title']}"
        if row
        else "Có những mốc nào trong chủ đề đang xem?",
    )
    navigate("Hỏi đáp")


def change_key(change: Change) -> tuple[str, str, str]:
    return change.topic.id, str(change.row["story_id"]), change.revision


def toggle_follow(follows: Follows, topic: Topic, active: bool, assistant: Engine | None) -> None:
    follows.toggle(topic.id, active)
    if active:
        record_event(assistant, "follow", topic.id, {"domain_id": topic.scope})


def follow_button(
    topic: Topic, follows: Follows, followed: set[str], assistant: Engine | None
) -> None:
    active = topic.id in followed
    st.button(
        "Bỏ theo dõi" if active else "Theo dõi chủ đề",
        key=f"follow-{topic.id}",
        on_click=toggle_follow,
        args=(follows, topic, not active, assistant),
    )


def sources(row: Row) -> None:
    with st.container(horizontal=True):
        for number, url in enumerate(row["links"], 1):
            st.link_button(f"Mở nguồn {number}", url)


def flags(row: Row) -> str:
    return "Tiêu điểm · " + " · ".join(row["flag_reasons"] or row["flags"]) if row["flags"] else ""


def paginate[T](rows: list[T], key: str, size: int) -> list[T]:
    pages = max(1, (len(rows) + size - 1) // size)
    page = st.selectbox("Trang", list(range(1, pages + 1)), key=key) if pages > 1 else 1
    return rows[(page - 1) * size : page * size]


def edit_update_filters() -> None:
    st.session_state["update_filters_edited"] = True
    st.session_state.pop("update_page", None)
    st.session_state.pop("update_matches_page", None)


def render_updates(
    rows: list[Row],
    periods: list[Row],
    config: Configuration,
    follows: Follows,
    navigate: Navigate,
    assistant: Engine | None = None,
) -> None:
    topics = catalogue(config)
    profile = reader_profile(assistant)
    names = {pack.domain_id: pack.name for pack in config.domains}
    kinds = {kind: FACT_KINDS[kind] for kind in config.pipeline.chatbot.fact_kind_terms}
    modes = ["Chủ đề đang theo dõi", "Xem tất cả cập nhật"]
    if assistant is not None:
        if profile is None:
            render_setup(navigate)
        defaults: dict[str, list[str]] = {
            "scope": [domain for domain in profile.domains if domain in names] if profile else [],
            "country": profile.countries if profile else [],
            "kind": [kind for kind in profile.fact_kinds if kind in kinds] if profile else [],
        }
        if configure_filters("update", defaults):
            st.session_state.pop("update_page", None)
            st.session_state.pop("update_matches_page", None)
            if any(defaults.values()):
                st.session_state["update_mode"] = modes[1]
    followed, seen = follows.read()
    timezone = config.pipeline.timezone
    current = [row for row in rows if row["current"]]
    status = {item["domain_id"]: item for item in periods}
    snapshots = {row["domain_id"]: row for row in current}
    st.subheader("Phạm vi dữ liệu")
    for pack in config.domains:
        item, snapshot = status.get(pack.domain_id), snapshots.get(pack.domain_id)
        state = "Chưa có kỳ xuất bản"
        if snapshot:
            state = period_label(snapshot["period_at"], timezone)
            published = snapshot.get("snapshot_published_at")
            state += (
                f" · Cập nhật {display_time(published, timezone)}"
                if published
                else " · Chưa ghi nhận giờ xuất bản thực tế"
            )
            if item and not item["published"]:
                state += " · Đang giữ kỳ cũ"
        st.text(f"{pack.name} · {state}")
    st.info(NOTICE)
    render_digest(rows, config, assistant, profile)
    if assistant is not None and current_user():
        render_watches(assistant, rows, navigate)
    render_signals(rows, config, assistant)
    st.caption(f"Theo dõi của hồ sơ · {current_user()}" if profile else FOLLOW_LABEL)
    if profile and profile.watched_entities:
        entities = load_entities(config)
        watched = [row for row in current if watched_names(row, profile, entities)]
        with st.container(key="section-watched-entities", border=True):
            st.subheader("Tin về thực thể đang theo dõi")
            if not watched:
                st.caption("Chưa có tin khớp thực thể trong kỳ đang hiển thị.")
            for row in paginate(
                watched, "watched_entity_page", config.pipeline.dashboard.stories_per_page
            ):
                st.text(row["title"])
                sources(row)
    if not followed:
        st.info("Chọn chủ đề để theo dõi")
        st.button("Mở danh mục chủ đề", on_click=open_topic, args=("", navigate))
    mode = st.radio(
        "Chế độ cập nhật",
        modes,
        horizontal=True,
        key="update_mode",
    )
    with st.expander("Bộ lọc cập nhật"):
        on_filter = edit_update_filters if assistant is not None else None
        scope = st.multiselect(
            "Scope",
            list(names),
            format_func=names.__getitem__,
            key="update_scope",
            on_change=on_filter,
        )
        selected = st.multiselect(
            "Chủ đề",
            list(topics),
            format_func=lambda key: topics[key].name,
            key="update_topics",
        )
        countries = st.multiselect(
            "Quốc gia",
            sorted({row["country"] for row in rows} | set(profile.countries if profile else [])),
            key="update_country",
            on_change=on_filter,
        )
        fact_kinds = (
            st.multiselect(
                "Loại số liệu",
                list(kinds),
                format_func=kinds.__getitem__,
                key="update_kind",
                on_change=on_filter,
            )
            if assistant is not None and current_user()
            else []
        )
        dates = st.date_input("Khoảng ngày bài đăng", value=[], key="update_date_picker")
        start, end = dates if isinstance(dates, tuple) and len(dates) == 2 else (None, None)
        st.session_state["update_dates"] = (start, end)
    # Saved defaults prioritize matches; an explicit filter edit narrows the whole list.
    filter_all = profile is None or st.session_state.get("update_filters_edited", False)
    active = [
        topic
        for topic in topics.values()
        if (mode == "Xem tất cả cập nhật" or topic.id in followed)
        and (not selected or topic.id in selected)
        and (not filter_all or not scope or topic.scope in scope)
    ]
    if start and end:
        # Compare the latest available snapshot in each scope at the end of the requested range.
        available = unique_rows([row for row in rows if row["week"] <= end.isoformat()])
        latest = {
            domain: max(row["week"] for row in available if row["domain_id"] == domain)
            for domain in {row["domain_id"] for row in available}
        }
        current = [row for row in available if row["week"] == latest[row["domain_id"]]]
    found = [
        change
        for change in changes(rows, active, current)
        if (not filter_all or not countries or change.row["country"] in countries)
        and (
            not filter_all
            or not fact_kinds
            or set(fact_kinds).intersection(facets(change.row)["fact_kinds"])
        )
        and (
            not (start and end)
            or ((published := day(change.row["published_date"])) and start <= published <= end)
        )
    ]
    st.subheader("Thay đổi theo chủ đề")
    if not found:
        st.info("Chưa có cập nhật phù hợp với phạm vi đang xem.")
    if not followed and mode != "Xem tất cả cập nhật":
        discoverable = [
            topic for topic in topics.values() if any(matching(topic, row) for row in current)
        ]
        if discoverable:
            st.caption("Chủ đề có tin trong kỳ đang hiển thị")
            with st.container(horizontal=True):
                for topic in discoverable[:4]:
                    st.button(
                        f"{topic.name} · {topic.scope_name}",
                        key=f"discover-{topic.id}",
                        on_click=open_topic,
                        args=(topic.id, navigate, None, assistant),
                    )
    summaries: dict[str, Row] = {}
    if assistant is not None and config.pipeline.assistant.summary.enabled:
        for topic in {change.topic for change in found}:
            summary = latest_topic_summary(
                assistant, topic.id, topic.scope, {row["run_id"] for row in current}
            )
            if summary and (lines := cited_topic_lines(summary, rows)):
                summaries[topic.id] = {"week": summary.week, **lines[0]}
    preferred = [change for change in found if profile and matches(change.row, profile)]
    size = config.pipeline.dashboard.stories_per_page
    if preferred:
        preferred.sort(key=lambda change: change.row.get("score", 0), reverse=True)
        preferred_keys = {(change.topic.id, story_version(change.row)) for change in preferred}
        remaining = [
            change
            for change in found
            if (change.topic.id, story_version(change.row)) not in preferred_keys
        ]
        with st.container(key="section-assistant-matches", border=True):
            st.subheader("Phù hợp với bạn")
            render_change_cards(
                paginate(preferred, "update_matches_page", size),
                seen,
                navigate,
                assistant,
                summaries,
            )
        if remaining:
            st.subheader("Cập nhật khác")
    else:
        remaining = found
    render_change_cards(
        paginate(remaining, "update_page", size), seen, navigate, assistant, summaries
    )
    missing = [
        topic.name
        for topic in active
        if topic.id in followed and not any(change.topic.id == topic.id for change in found)
    ]
    if missing:
        st.caption("Đang theo dõi, chưa có cập nhật phù hợp")
        st.text(" · ".join(missing))
    st.button("Mở danh sách tin", on_click=navigate, args=("Danh sách tin",))
    st.button("Mở bản tổng hợp", on_click=navigate, args=("Bản tổng hợp",))


def render_change_cards(
    items: list[Change],
    seen: set[tuple[str, str, str]],
    navigate: Navigate,
    assistant: Engine | None,
    summaries: dict[str, Row],
) -> None:
    for change in items:
        row, topic = change.row, change.topic
        key = f"{topic.id}-{story_version(row)}"
        with st.container(key=f"topic-change-{key}", border=True):
            st.subheader(topic.name)
            st.caption(f"{topic.scope_name} · {row['country']} · {change.kind}")
            st.text(row["title"])
            st.text(row["summary"])
            if summary := summaries.get(topic.id):
                st.caption(f"Tình hình chủ đề · tuần {week_range(summary['week'])}")
                st.text(summary["text"])
                summary_links(summary["links"])
            earlier = (
                f" · So với tuần {week_range(change.comparison_week)}"
                if change.comparison_week
                else " · Chưa có kỳ trước"
            )
            st.caption(f"Tuần {week_range(row['week'])}{earlier}")
            st.caption(f"Mức bằng chứng: {evidence_text(row)}")
            if flags(row):
                st.caption(flags(row))
            st.caption("Đã xem" if change_key(change) in seen else "Chưa đánh dấu đã xem")
            sources(row)
            with st.container(horizontal=True):
                st.button(
                    "Xem diễn biến",
                    key=f"open-{key}",
                    type="primary",
                    on_click=open_topic,
                    args=(topic.id, navigate, change, assistant),
                )
                st.button(
                    "Hỏi về nội dung này",
                    key=f"ask-{key}",
                    on_click=open_chat,
                    args=(topic, navigate, [row], row),
                )
                if st.button("Thêm vào bản tổng hợp", key=f"add-{key}"):
                    select_item(row, change.kind, assistant)
                    st.success("Đã thêm vào bản nháp.")


def render_topics(
    rows: list[Row],
    config: Configuration,
    follows: Follows,
    navigate: Navigate,
    assistant: Engine | None = None,
) -> None:
    topics = catalogue(config)
    followed, _ = follows.read()
    user = current_user() if assistant is not None else ""
    st.caption(f"Theo dõi của hồ sơ · {user}" if user else FOLLOW_LABEL)
    topic = topics.get(st.session_state.get("topic_profile", ""))
    if topic:
        if st.button("Quay lại danh mục chủ đề"):
            st.session_state.pop("topic_profile", None)
            st.rerun()
        render_profile(topic, rows, config, follows, followed, navigate, assistant)
        return
    query = st.text_input("Tìm chủ đề theo tên hoặc từ đồng nghĩa", key="topic_search")
    names = {pack.domain_id: pack.name for pack in config.domains}
    scope = st.multiselect("Scope", list(names), format_func=names.__getitem__, key="topic_scope")
    available = [
        topic
        for topic in topics.values()
        if (not scope or topic.scope in scope)
        and normalized(query) in normalized(" ".join((topic.name, *topic.aliases)))
    ]
    if not available:
        st.info("Chưa tìm thấy chủ đề phù hợp.")
    for topic in paginate(available, "catalogue_page", config.pipeline.dashboard.stories_per_page):
        with st.container(key=f"topic-catalogue-{topic.id}", border=True):
            st.subheader(topic.name)
            st.caption(topic.scope_name)
            st.text(topic.description)
            latest = max((row["week"] for row in rows if matching(topic, row)), default=None)
            st.caption(f"Tuần {week_range(latest)}" if latest else "Chưa có tin đã xuất bản")
            st.button(
                "Mở hồ sơ chủ đề",
                key=f"profile-{topic.id}",
                on_click=open_topic,
                args=(topic.id, navigate, None, assistant),
            )
            follow_button(topic, follows, followed, assistant)


def summary_links(links: list[str]) -> None:
    st.markdown(" · ".join(f"[Nguồn {index}](<{url}>)" for index, url in enumerate(links, 1)))


def render_topic_summary(
    engine: Engine,
    topic: Topic,
    rows: list[Row],
    cutoff: str,
    timezone: str,
) -> None:
    eligible = [row for row in rows if row["week"] <= cutoff]
    summary = latest_topic_summary(
        engine, topic.id, topic.scope, {row["run_id"] for row in eligible}
    )
    if summary is None or not (lines := cited_topic_lines(summary, eligible)):
        return
    user = current_user()
    new = set()
    if user and cutoff == max(row["week"] for row in rows):
        key = f"summary-novelty-{user}-{summary.id}"
        if key not in st.session_state:
            marker = read_marker(engine, user, topic.id)
            if marker is not None:
                seen_at = (
                    marker.read_at if marker.read_at.tzinfo else marker.read_at.replace(tzinfo=UTC)
                )
                new = {
                    index
                    for index, line in enumerate(lines)
                    if any(published_after(row, seen_at) for row in line["sources"])
                }
            else:
                new = set(range(len(lines)))
            mark_read(engine, user, summary)
            st.session_state[key] = new
        new = st.session_state[key]
    with st.container(key="section-topic-summary", border=True):
        st.subheader("Tình hình hiện tại")
        st.caption(
            f"Tuần {week_range(summary.week)} · {display_time(summary.created_at, timezone)}"
        )
        st.caption(NOTICE)
        for index, line in enumerate(lines):
            if index in new:
                st.caption("Mới")
            st.text(line["text"])
            if "conflict" in line.get("flags", []):
                st.caption("Tiêu điểm · Nguồn ghi các giá trị khác nhau")
            summary_links(line["links"])


def render_profile(
    topic: Topic,
    rows: list[Row],
    config: Configuration,
    follows: Follows,
    followed: set[str],
    navigate: Navigate,
    assistant: Engine | None = None,
) -> None:
    timezone = config.pipeline.timezone
    scope_rows = [row for row in rows if row["domain_id"] == topic.scope]
    weeks = sorted({row["week"] for row in scope_rows})
    opened = st.session_state.pop("topic_opened_change", None)
    st.subheader(topic.name)
    st.caption(topic.scope_name)
    st.text(topic.description)
    follow_button(topic, follows, followed, assistant)
    if not weeks:
        st.info("Chưa có kỳ đã xuất bản cho phạm vi này.")
        return
    cutoff = st.selectbox(
        "Xem đến kỳ", list(reversed(weeks)), format_func=week_range, key=f"topic-until-{topic.id}"
    )
    earlier = [week for week in weeks if week <= cutoff]
    first = st.selectbox(
        "Xem từ kỳ", earlier, format_func=week_range, key=f"topic-since-{topic.id}"
    )
    selected = unique_rows([row for row in scope_rows if first <= row["week"] <= cutoff])
    items = timeline(selected, topic)
    st.caption(f"Mốc dữ liệu · tuần {week_range(cutoff)}")
    if opened and any(story_version(row) == story_version(opened.row) for row in rows):
        target = next(row for row in rows if story_version(row) == story_version(opened.row))
        with st.container(key="topic-timeline-opened", border=True):
            st.caption("Mốc đã mở từ trang cập nhật")
            st.text(target["title"])
            st.text(target["summary"])
            sources(target)
        follows.mark(*change_key(opened))
    st.button(
        "Hỏi về chủ đề", on_click=open_chat, args=(topic, navigate, selected), disabled=not items
    )
    st.info(NOTICE)
    detail, flow, overview, evidence = st.tabs(
        ["Diễn biến", "Luồng thông tin", "Tổng quan", "Bằng chứng"],
        key=f"profile-tab-{topic.id}",
        on_change="rerun",
    )
    with flow:
        if flow.open:
            render_flow(items, config, topic.id)
    with detail:
        if detail.open:
            if assistant is not None and config.pipeline.assistant.summary.enabled:
                render_topic_summary(assistant, topic, scope_rows, cutoff, timezone)
            st.caption("Các mốc tin được sắp theo thời điểm có bằng chứng.")
            if not items:
                st.info("Chưa có mốc tin cho chủ đề trong khoảng đã chọn.")
            for row in paginate(
                items, f"timeline-{topic.id}", config.pipeline.dashboard.stories_per_page
            ):
                label, at = timeline_date(row)
                key = story_version(row)
                with st.container(key=f"topic-timeline-{key}", border=True):
                    when = f" · {display_time(at, timezone)}" if at else ""
                    st.caption(f"{label}{when} · {row['country']}")
                    st.text(row["title"])
                    st.text(row["summary"])
                    st.caption(
                        f"Tuần {week_range(row['week'])} · Mức bằng chứng: {evidence_text(row)}"
                    )
                    if flags(row):
                        st.caption(flags(row))
                    sources(row)
                    if row.get("trail") or row.get("facts"):
                        with st.expander("Nguồn theo thứ tự và số liệu"):
                            render_trail(row)
                            render_story_facts(row)
                    if st.button("Thêm vào bản tổng hợp", key=f"timeline-add-{key}"):
                        select_item(row, "Mốc tin", assistant)
                        st.success("Đã thêm vào bản nháp.")
    with overview:
        if overview.open:
            observed = len({row["week"] for row in selected})
            st.write(f"{len(items)} mốc tin riêng biệt trong {observed} kỳ xuất bản.")
            delta = changes(
                scope_rows,
                [topic],
                [row for row in selected if row["week"] == cutoff],
                compare_week=first if first < cutoff else None,
            )
            if not delta:
                st.info("Chưa ghi nhận thay đổi ở mốc so sánh này.")
            for change in paginate(
                delta, f"overview-{topic.id}", config.pipeline.dashboard.stories_per_page
            ):
                st.caption(change.kind)
                if change.comparison_week:
                    st.caption(f"So với tuần {week_range(change.comparison_week)}")
                st.text(change.row["summary"])
                sources(change.row)
                if change.previous:
                    with st.expander("Đối chiếu phiên bản trước"):
                        st.caption(f"Tuần {week_range(change.previous['week'])}")
                        st.text(change.previous["summary"])
                        sources(change.previous)
            st.caption(
                "Khoảng trống · Chưa có chứng cứ nhóm mốc thành sự kiện hoặc liên kết đính chính."
            )
    with evidence:
        if evidence.open:
            render_evidence(items, topic, config, assistant)


def open_evidence(assistant: Engine, key: str, row: Row) -> None:
    if st.session_state.get(key):
        record_event(assistant, "open_story", row["story_id"], row)


def render_evidence(
    items: list[Row], topic: Topic, config: Configuration, assistant: Engine | None = None
) -> None:
    if not items:
        st.info("Chưa có bằng chứng đã xuất bản trong phạm vi này.")
        return
    for row in paginate(items, f"evidence-{topic.id}", config.pipeline.dashboard.stories_per_page):
        key = f"evidence-open-{story_version(row)}"
        panel = (
            st.expander(row["title"], key=key, on_change=open_evidence, args=(assistant, key, row))
            if assistant is not None
            else st.expander(row["title"])
        )
        with panel:
            st.caption(f"Mức bằng chứng: {evidence_text(row)}")
            label, at = timeline_date(row)
            st.caption(
                f"{row['independent_sources']} nguồn độc lập theo kiểm chứng của mốc tin"
                if row["independent_sources"] > 1
                else "Chưa đủ chứng cứ xác nhận độc lập từ nhiều nguồn"
            )
            for claim in evidence_rows(row):
                st.text(claim["text"])
                for index, url in enumerate(claim["links"], 1):
                    st.link_button(f"Mở bằng chứng {index}", url)
            st.dataframe(
                [
                    {
                        "Nhận định": claim["text"],
                        "Nguồn": url,
                        "Thời điểm": f"{label} · {display_time(at, config.pipeline.timezone)}"
                        if at
                        else label,
                        "Điều kiện": claim["conditions"],
                        "Cờ": flags(row),
                    }
                    for claim in evidence_rows(row)
                    for url in claim["links"]
                ],
                hide_index=True,
                column_config={"Nguồn": st.column_config.LinkColumn("Nguồn")},
                key=f"topic-evidence-{story_version(row)}",
            )
