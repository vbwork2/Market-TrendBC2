"""Reader workflow for following topics and opening evidence in published snapshots."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC
from html import escape
from typing import Literal

import streamlit as st
from sqlalchemy import Engine

from bc02.assistant.profile import Profile, facets, matches, watched_names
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
    PROFILE_PAGE,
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
from bc02.pipeline.insights import (
    FACT_KINDS,
    evidence_level,
    evidence_text,
    plain,
    published_after,
)
from bc02.pipeline.topic_profiles import (
    Change,
    Row,
    StoryVersion,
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
FEED_TOPICS = "Chủ đề theo dõi"
FEED_ENTITIES = "Thực thể theo dõi"
FEED_ALL = "Tất cả chủ đề"
FEED_SIGNALS = "Điều đáng chú ý"
MISSING_VALUE = "[Chưa có thông tin]"
PRIORITY_FACT_KINDS = frozenset({"price", "capacity", "funding", "demand"})


@dataclass(frozen=True)
class UpdateDetail:
    """In-page drill-down target opened from a topic change or entity story card."""

    kind: Literal["topic", "entity"]
    topic: str = ""
    names: tuple[str, ...] = ()
    change: Change | None = None
    row: Row | None = None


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


def open_detail(detail: UpdateDetail, follows: Follows | None, assistant: Engine | None) -> None:
    """Open the in-page chronology view and record reading/follow state."""
    st.session_state["update_detail"] = detail
    if detail.kind == "topic" and detail.change is not None:
        record_event(assistant, "open_topic", detail.topic, detail.change.row)
        if follows is not None:
            follows.mark(*change_key(detail.change))
    elif detail.kind == "entity" and detail.row is not None:
        record_event(assistant, "open_story", str(detail.row["story_id"]), detail.row)


def close_detail() -> None:
    st.session_state.pop("update_detail", None)


def ask_story(row: Row, navigate: Navigate) -> None:
    hand_off(
        ChatContext(
            domains=(row["domain_id"],),
            countries=(row["country"],),
            snapshots=((row["domain_id"], row["run_id"]),),
            entity=story_version(row),
        ),
        f"Nguồn nào hỗ trợ thông tin này? {row['title']}",
    )
    navigate("Hỏi đáp")


def ask_entity(names: tuple[str, ...], items: list[Row], navigate: Navigate) -> None:
    domains = tuple(sorted({item["domain_id"] for item in items}))
    countries = tuple(sorted({item["country"] for item in items if item.get("country")}))
    snapshots = tuple(sorted({(item["domain_id"], item["run_id"]) for item in items}))
    hand_off(
        ChatContext(domains=domains, countries=countries, snapshots=snapshots),
        f"Thông tin mới nhất về {names[0]}?",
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


def update_flow_html(step: int, followed_count: int, entity_count: int, unread: int) -> str:
    """Render the 3-step guide linking tracking setup, change reading and chronology."""
    steps = [
        ("Chọn điều cần theo dõi", f"{followed_count} chủ đề · {entity_count} thực thể"),
        ("Đọc thay đổi mới", f"{unread} mới chưa xem"),
        ("Xem diễn biến & nguồn", "Bấm Xem diễn biến trên một thẻ"),
    ]
    items_html: list[str] = []
    for index, (title, note) in enumerate(steps, 1):
        tone = " done" if index < step else " current" if index == step else ""
        items_html.append(
            f'<li class="upd-flow-step{tone}">'
            f'<span class="upd-flow-num">{index}</span>'
            f'<div><span class="upd-flow-title">{escape(title)}</span>'
            f'<span class="upd-flow-note">{escape(note)}</span></div>'
            "</li>"
        )
    return (
        '<ol class="upd-flow" aria-label="Luồng theo dõi cập nhật">' + "".join(items_html) + "</ol>"
    )


def updates_hero_html(
    *,
    profile: Profile | None,
    user_label: str,
    names: Mapping[str, str],
    kinds: Mapping[str, str],
    unread_followed: int,
    preferred_count: int,
    followed_count: int,
    entity_count: int,
    scope_cards: list[tuple[str, bool, str, int]],
) -> str:
    """Build the Bento Pulse hero markup for the updates tab."""
    fresh_scopes = sum(not held for _, held, _, _ in scope_cards)
    held_scopes = len(scope_cards) - fresh_scopes
    if profile is not None:
        eyebrow = f"Nhịp cập nhật cá nhân · Hồ sơ {current_user()}"
        if followed_count or entity_count:
            heading = (
                f"Xin chào, {user_label} — {unread_followed} thay đổi mới trong mục bạn theo dõi"
            )
        else:
            heading = f"Xin chào, {user_label} — hãy chọn chủ đề hoặc thực thể để theo dõi"
        subtitle = (
            "Đi theo 3 bước bên dưới: chọn điều cần theo dõi, đọc thay đổi mới, rồi mở diễn biến "
            "để đối chiếu nguồn."
        )
        chips = [
            *(f'<span class="upd-chip-tag teal">{escape(role)}</span>' for role in profile.roles),
            *(
                f'<span class="upd-chip-tag">{escape(names.get(d, d))}</span>'
                for d in profile.domains
            ),
            *(f'<span class="upd-chip-tag">{escape(c)}</span>' for c in profile.countries[:4]),
            *(
                [f'<span class="upd-chip-tag">+{len(profile.countries) - 4} thị trường</span>']
                if len(profile.countries) > 4
                else []
            ),
            *(
                f'<span class="upd-chip-tag">{escape(kinds.get(k, k))}</span>'
                for k in profile.fact_kinds[:3]
            ),
        ]
        fallback_chip = '<span class="upd-chip-tag">Chưa giới hạn scope / thị trường</span>'
        chips_html = (
            '<div class="upd-profile-chips">' + ("".join(chips) or fallback_chip) + "</div>"
        )
        preferred_note = "Thay đổi khớp mối quan tâm"
    else:
        eyebrow = "Nhịp cập nhật thị trường · Hồ sơ chưa sẵn sàng"
        heading = "Cá nhân hóa bảng tin theo thị trường & số liệu bạn theo dõi"
        subtitle = (
            "Cập nhật mối quan tâm để ưu tiên scope, quốc gia, chủ đề và làm nổi bật tin phù hợp."
        )
        chips_html = ""
        preferred_note = "Hồ sơ chưa sẵn sàng"
    scope_note = f"{held_scopes} scope giữ kỳ cũ" if held_scopes else "Cả 4 scope kỳ mới"
    strip_html = "".join(
        '<div class="upd-scope-pill">'
        '<div class="upd-scope-head">'
        f'<span class="upd-scope-name">{escape(scope_name)}</span>'
        f'<span class="upd-dot-status {"held" if held else "fresh"}">'
        f"{'Giữ kỳ cũ' if held else 'Mới'}</span>"
        "</div>"
        '<div class="upd-scope-meta">'
        f"<span>{escape(stamp)}</span><span>{count} tin</span>"
        "</div>"
        "</div>"
        for scope_name, held, stamp, count in scope_cards
    )
    return (
        '<div class="upd-hero">'
        '<div class="upd-hero-top">'
        '<div class="upd-hero-intro">'
        "<div>"
        f'<span class="upd-eyebrow">{escape(eyebrow)}</span>'
        f'<div class="upd-hero-title">{escape(heading)}</div>'
        f'<p class="upd-hero-sub">{escape(subtitle)}</p>'
        "</div>"
        f"{chips_html}"
        "</div>"
        '<div class="upd-hero-kpis">'
        '<div class="upd-kpi">'
        '<span class="upd-kpi-lbl">Mới chưa xem</span>'
        f'<span class="upd-kpi-val accent">{unread_followed}</span>'
        '<span class="upd-kpi-note">Trong chủ đề đang theo dõi</span>'
        "</div>"
        '<div class="upd-kpi">'
        '<span class="upd-kpi-lbl">Đang theo dõi</span>'
        f'<span class="upd-kpi-val">{followed_count}</span>'
        f'<span class="upd-kpi-note">Chủ đề · {entity_count} thực thể</span>'
        "</div>"
        '<div class="upd-kpi">'
        '<span class="upd-kpi-lbl">Khớp hồ sơ</span>'
        f'<span class="upd-kpi-val">{preferred_count}</span>'
        f'<span class="upd-kpi-note">{escape(preferred_note)}</span>'
        "</div>"
        '<div class="upd-kpi">'
        '<span class="upd-kpi-lbl">Phạm vi dữ liệu</span>'
        f'<span class="upd-kpi-val">{fresh_scopes}/{len(scope_cards)}</span>'
        f'<span class="upd-kpi-note">{escape(scope_note)}</span>'
        "</div>"
        "</div>"
        "</div>"
        f'<div class="upd-scope-strip">{strip_html}</div>'
        "</div>"
    )


def render_updates(
    rows: list[Row],
    periods: list[Row],
    config: Configuration,
    follows: Follows,
    navigate: Navigate,
    assistant: Engine | None = None,
    *,
    show_watches: bool = True,
    manage: Callable[[str], None] | None = None,
) -> None:
    topics = catalogue(config)
    profile = reader_profile(assistant)
    names = {pack.domain_id: pack.name for pack in config.domains}
    kinds: dict[str, str] = {
        str(kind): FACT_KINDS[kind] for kind in config.pipeline.chatbot.fact_kind_terms
    }
    if assistant is not None:
        defaults: dict[str, list[str]] = {
            "scope": [domain for domain in profile.domains if domain in names] if profile else [],
            "country": profile.countries if profile else [],
            "kind": [kind for kind in profile.fact_kinds if kind in kinds] if profile else [],
        }
        if configure_filters("update", defaults):
            st.session_state.pop("update_page", None)
            st.session_state.pop("update_matches_page", None)
            if any(defaults.values()):
                st.session_state["update_mode"] = FEED_ALL
    followed, seen = follows.read()
    timezone = config.pipeline.timezone
    current = [row for row in rows if row["current"]]
    status = {item["domain_id"]: item for item in periods}
    snapshots = {row["domain_id"]: row for row in current}
    scope_cards: list[tuple[str, bool, str, int]] = []
    for pack in config.domains:
        item, snapshot = status.get(pack.domain_id), snapshots.get(pack.domain_id)
        held = bool(item and not item["published"])
        stamp = "Chưa có kỳ xuất bản"
        if snapshot:
            published = snapshot.get("snapshot_published_at")
            stamp = (
                f"Cập nhật {display_time(published, timezone)}"
                if published
                else period_label(snapshot["period_at"], timezone)
            )
        story_count = sum(1 for row in current if row["domain_id"] == pack.domain_id)
        scope_cards.append((pack.name, held, stamp, story_count))

    all_current_changes = changes(rows, topics.values(), current)
    unread_followed = sum(
        change_key(ch) not in seen for ch in all_current_changes if ch.topic.id in followed
    )
    preferred_total = sum(bool(profile and matches(ch.row, profile)) for ch in all_current_changes)
    entities = load_entities(config)
    entity_hits: dict[StoryVersion, list[str]] = {
        story_version(row): matched
        for row in current
        if profile and (matched := watched_names(row, profile, entities))
    }
    entity_count = len(profile.watched_entities) if profile else 0
    detail = st.session_state.get("update_detail")
    step = 3 if isinstance(detail, UpdateDetail) else 2 if (followed or entity_count) else 1
    user_label = str(
        st.session_state.get("account_display")
        or st.session_state.get("account_name")
        or current_user()
        or "bạn"
    ).strip()
    with st.container(key="section-updates-hero"):
        profile_actions = (
            st.container(
                key="updates-profile-actions", horizontal=True, horizontal_alignment="right"
            )
            if manage is not None and profile is not None
            else None
        )
        st.html(
            updates_hero_html(
                profile=profile,
                user_label=user_label,
                names=names,
                kinds=kinds,
                unread_followed=unread_followed,
                preferred_count=preferred_total,
                followed_count=len(followed),
                entity_count=entity_count,
                scope_cards=scope_cards,
            )
        )
        st.html(update_flow_html(step, len(followed), entity_count, unread_followed))
        if assistant is not None and profile is None:
            render_setup(navigate)
        elif assistant is not None and profile is not None:
            (profile_actions or st).button(
                "Quản lý hồ sơ",
                key="updates-manage-profile",
                on_click=navigate,
                args=(PROFILE_PAGE,),
            )
    st.info(NOTICE)
    if isinstance(detail, UpdateDetail):
        if render_update_detail(
            detail, rows, config, follows, followed, navigate, assistant, profile, manage
        ):
            return
        st.session_state.pop("update_detail", None)
    render_digest(rows, config, assistant, profile)
    if show_watches and assistant is not None and current_user():
        render_watches(assistant, rows, navigate)

    with st.container(key="section-updates-following", border=True):
        st.subheader("Bạn đang theo dõi")
        if assistant is not None:
            topic_col, entity_col = st.columns(2)
        else:
            topic_col = st.container()
            entity_col = None
        with topic_col:
            st.caption("Chủ đề")
            topic_chips = []
            for topic_id in sorted(followed):
                if topic := topics.get(topic_id):
                    topic_unread = sum(
                        change_key(ch) not in seen
                        for ch in all_current_changes
                        if ch.topic.id == topic_id
                    )
                    topic_chips.append(
                        f'<span class="upd-chip-tag teal">{escape(topic.name)} · '
                        f"{topic_unread} mới</span>"
                    )
            if topic_chips:
                st.html('<div class="upd-profile-chips">' + "".join(topic_chips) + "</div>")
            else:
                st.caption("Chưa theo dõi chủ đề nào.")
            if manage is not None:
                st.button(
                    "Chọn chủ đề theo dõi",
                    key="updates-choose-topics",
                    on_click=manage,
                    args=("Chủ đề",),
                )
            else:
                st.button(
                    "Mở danh mục chủ đề",
                    key="updates-open-topics",
                    on_click=open_topic,
                    args=("", navigate),
                )
        if entity_col is not None:
            with entity_col:
                st.caption("Thực thể")
                if profile is not None:
                    if profile.watched_entities:
                        entity_chips = []
                        for watched in profile.watched_entities:
                            hit_count = sum(
                                1
                                for row in current
                                if watched.name in entity_hits.get(story_version(row), ())
                                and (
                                    not watched.country
                                    or plain(watched.country) == plain(row.get("country", ""))
                                )
                            )
                            label = (
                                f"{watched.name} · {watched.country} · {hit_count} tin"
                                if watched.country
                                else f"{watched.name} · {hit_count} tin"
                            )
                            entity_chips.append(
                                f'<span class="upd-chip-tag teal">{escape(label)}</span>'
                            )
                        st.html(
                            '<div class="upd-profile-chips">' + "".join(entity_chips) + "</div>"
                        )
                    else:
                        st.caption("Chưa theo dõi thực thể nào.")
                    if manage is not None:
                        st.button(
                            "Chọn thực thể theo dõi",
                            key="updates-choose-entities",
                            on_click=manage,
                            args=("Thực thể",),
                        )
                    else:
                        st.button(
                            "Chọn thực thể theo dõi",
                            key="updates-choose-entities",
                            on_click=navigate,
                            args=(PROFILE_PAGE,),
                        )
                else:
                    st.caption("Cập nhật hồ sơ để theo dõi thực thể.")

    options = [FEED_TOPICS, *([FEED_ENTITIES] if profile else []), FEED_ALL, FEED_SIGNALS]
    if st.session_state.get("update_mode") not in options:
        st.session_state["update_mode"] = FEED_TOPICS
    with st.container(key="section-updates-controls", border=True):
        mode_col, compact_col = st.columns([5, 1.4], vertical_alignment="bottom")
        with mode_col:
            mode = st.segmented_control(
                "Xem cập nhật theo",
                options,
                key="update_mode",
                required=True,
            )
        with compact_col:
            compact = st.toggle("Ẩn tóm tắt", key="update_compact")
        # Always render filter widgets so Streamlit preserves profile defaults across view switches.
        with st.expander("Lọc thay đổi theo chủ đề"):
            st.caption("Áp dụng cho Chủ đề theo dõi và Tất cả chủ đề.")
            on_change = edit_update_filters if assistant is not None else None
            scope = st.multiselect(
                "Scope",
                list(names),
                format_func=names.__getitem__,
                key="update_scope",
                on_change=on_change,
            )
            selected = st.multiselect(
                "Chủ đề",
                list(topics),
                format_func=lambda key: topics[key].name,
                key="update_topics",
            )
            countries = st.multiselect(
                "Quốc gia",
                sorted(
                    {row["country"] for row in rows} | set(profile.countries if profile else [])
                ),
                key="update_country",
                on_change=on_change,
            )
            fact_kinds = (
                st.multiselect(
                    "Loại số liệu",
                    list(kinds),
                    format_func=kinds.__getitem__,
                    key="update_kind",
                    on_change=on_change,
                )
                if assistant is not None and current_user()
                else []
            )
            dates = st.date_input("Khoảng ngày bài đăng", value=[], key="update_date_picker")
            start, end = dates if isinstance(dates, tuple) and len(dates) == 2 else (None, None)
            st.session_state["update_dates"] = (start, end)

    size = config.pipeline.dashboard.stories_per_page
    dimensions = config.pipeline.dimension_labels
    if mode == FEED_SIGNALS:
        render_signals(rows, config, assistant)
    elif mode == FEED_ENTITIES:
        st.subheader("Tin về thực thể đang theo dõi")
        watched_rows = [row for row in current if story_version(row) in entity_hits]
        if not watched_rows:
            st.info("Chưa có tin khớp thực thể trong kỳ đang hiển thị.")
            if manage is not None:
                st.button(
                    "Chọn thực thể theo dõi",
                    key="updates-empty-entities",
                    on_click=manage,
                    args=("Thực thể",),
                )
            else:
                st.button(
                    "Chọn thực thể theo dõi",
                    key="updates-empty-entities",
                    on_click=navigate,
                    args=(PROFILE_PAGE,),
                )
        else:
            st.caption(
                f"{len(watched_rows)} tin khớp thực thể · bấm Xem diễn biến để mở chi tiết "
                "số liệu và các mốc liên quan"
            )
            render_entity_cards(
                paginate(watched_rows, "watched_entity_page", size),
                entity_hits,
                names,
                dimensions,
                assistant,
                compact=compact,
            )
    else:
        # Saved defaults prioritize matches; an explicit filter edit narrows the whole list.
        filter_all = profile is None or st.session_state.get("update_filters_edited", False)
        active = [
            topic
            for topic in topics.values()
            if (mode == FEED_ALL or topic.id in followed)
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
        if found:
            st.caption(
                f"{len(found)} thay đổi · bấm Xem diễn biến để mở chi tiết số liệu và mốc tin"
            )
        if not followed and mode == FEED_TOPICS:
            discoverable = [
                topic for topic in topics.values() if any(matching(topic, row) for row in current)
            ]
            if discoverable:
                st.info(
                    "Bạn chưa theo dõi chủ đề nào. Bấm một chủ đề có tin trong kỳ để theo dõi ngay:"
                )
                with st.container(horizontal=True):
                    for topic in discoverable[:4]:
                        st.button(
                            f"Theo dõi {topic.name} · {topic.scope_name}",
                            key=f"discover-{topic.id}",
                            on_click=toggle_follow,
                            args=(follows, topic, True, assistant),
                        )
            else:
                st.info("Chưa có cập nhật phù hợp với phạm vi đang xem.")
        elif not found:
            st.info("Chưa có cập nhật phù hợp với phạm vi đang xem.")
        summaries: dict[str, Row] = {}
        if assistant is not None and config.pipeline.assistant.summary.enabled:
            for topic in {change.topic for change in found}:
                summary = latest_topic_summary(
                    assistant, topic.id, topic.scope, {row["run_id"] for row in current}
                )
                if summary and (lines := cited_topic_lines(summary, rows)):
                    summaries[topic.id] = {"week": summary.week, **lines[0]}
        preferred = [change for change in found if profile and matches(change.row, profile)]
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
                    follows,
                    assistant,
                    summaries,
                    dimensions,
                    compact=compact,
                )
            if remaining:
                st.subheader("Cập nhật khác")
        else:
            remaining = found
        render_change_cards(
            paginate(remaining, "update_page", size),
            seen,
            follows,
            assistant,
            summaries,
            dimensions,
            compact=compact,
        )
        missing = [
            topic.name
            for topic in active
            if topic.id in followed and not any(change.topic.id == topic.id for change in found)
        ]
        if missing:
            st.caption("Đang theo dõi, chưa có cập nhật phù hợp")
            st.text(" · ".join(missing))
    with st.container(horizontal=True):
        st.button("Mở danh sách tin", on_click=navigate, args=("Danh sách tin",))
        st.button("Mở bản tổng hợp", on_click=navigate, args=("Bản tổng hợp",))


def key_figure(row: Row) -> tuple[str, str] | None:
    """Pick one short highlight figure for the left column, matching Overview itemHtml."""
    facts = [
        fact
        for fact in row.get("facts", [])
        if (value := str(fact.get("value") or "").strip())
        and value != MISSING_VALUE
        and len(value) <= 28
    ]
    if not facts:
        return None
    pick = next(
        (fact for fact in facts if fact.get("kind") in PRIORITY_FACT_KINDS),
        facts[0],
    )
    value = str(pick["value"]).strip()
    unit = str(pick.get("unit") or "").strip()
    if unit and unit != MISSING_VALUE and len(f"{value} {unit}") <= 28:
        value = f"{value} {unit}"
    label = str(pick.get("entity") or FACT_KINDS.get(str(pick.get("kind", "")), "")).strip()
    return value, label


def story_row_html(
    *,
    row: Row,
    scope_name: str,
    badges: Sequence[str] = (),
    dimensions: Mapping[str, str] | None = None,
    meta_prefix: str = "",
    seen: bool | None = None,
    compact: bool = False,
    score_note: str = "",
    topic_summary: Row | None = None,
    highlight: bool = False,
) -> str:
    """Render one scannable horizontal story row matching Overview and Tin & nguồn."""
    level = evidence_level(row)
    dim_map = dimensions or {}
    n_sources = int(row.get("independent_sources") or len(row.get("links") or []) or 1)
    week_text = week_range(row["week"])
    figure = key_figure(row)
    if figure:
        fig_html = (
            f'<span class="upd-fig-val">{escape(figure[0])}</span>'
            f'<span class="upd-fig-lbl">{escape(figure[1])}</span>'
        )
    else:
        fig_html = (
            f'<span class="upd-pill plain">{n_sources} nguồn</span>'
            f'<span class="upd-fig-sub">Tuần {escape(week_text)}</span>'
        )
    badge_html = "".join(f'<span class="upd-pill teal">{escape(b)}</span>' for b in badges)
    highlight_html = '<span class="upd-pill teal">Tin bạn vừa mở</span>' if highlight else ""
    meta_parts: list[str] = []
    if meta_prefix:
        meta_parts.append(meta_prefix)
    if dim_label := dim_map.get(str(row.get("dimension") or ""), ""):
        meta_parts.append(dim_label)
    if country := str(row.get("country") or "").strip():
        meta_parts.append(country)
    meta_parts.append(f"Tuần {week_text}")
    meta_parts.append(level.code)
    meta_parts.append(f"{n_sources} nguồn độc lập")
    if pub := day(row.get("published_date")):
        meta_parts.append(f"Đăng {pub.isoformat()}")
    seen_html = (
        f'<span class="upd-seen-pill {"seen" if seen else ""}">{"Đã xem" if seen else "Mới"}</span>'
        if seen is not None
        else ""
    )
    flag_html = '<span class="upd-pill warn">Tiêu điểm</span>' if flags(row) else ""
    links = [
        str(url) for url in row.get("links", []) if str(url).startswith(("http://", "https://"))
    ]
    source_html = (
        f'<a class="upd-src-link" href="{escape(links[0])}" target="_blank" '
        'rel="noopener noreferrer">Nguồn 1</a>'
        if links
        else ""
    )
    summary_html = "" if compact else f'<p class="upd-story-sum">{escape(str(row["summary"]))}</p>'
    note_html = (
        f'<div class="upd-story-note"><b>Tình hình chủ đề · tuần '
        f"{escape(week_range(topic_summary['week']))}:</b> "
        f"{escape(str(topic_summary['text']))}</div>"
        if topic_summary and not compact
        else ""
    )
    raw_score = row.get("score")
    if isinstance(raw_score, (int, float)) and raw_score > 0:
        score_val = float(raw_score)
        pct = max(0.0, min(100.0, score_val * 100.0))
        score_html = (
            f"<b>{score_val:.2f}</b>"
            f'<span class="upd-sbar"><i style="width:{pct:.1f}%"></i></span>'
            f"<span>{escape(score_note or level.code)}</span>"
        )
    else:
        score_html = f'<span class="upd-score-meta">{escape(score_note or level.code)}</span>'
    return (
        '<div class="upd-story-row">'
        f'<div class="upd-story-fig">{fig_html}</div>'
        '<div class="upd-story-body">'
        '<div class="upd-story-meta">'
        f'<span class="upd-pill info">{escape(scope_name)}</span>'
        f"{badge_html}{highlight_html}"
        f"<span>{escape(' · '.join(meta_parts))}</span>"
        f"{seen_html}{flag_html}{source_html}"
        "</div>"
        f'<h3 class="upd-story-title">{escape(str(row["title"]))}</h3>'
        f"{summary_html}{note_html}"
        "</div>"
        f'<div class="upd-story-score">{score_html}</div>'
        "</div>"
    )


def render_change_cards(
    items: list[Change],
    seen: set[tuple[str, str, str]],
    follows: Follows,
    assistant: Engine | None,
    summaries: dict[str, Row],
    dimensions: Mapping[str, str],
    *,
    compact: bool = False,
) -> None:
    for change in items:
        row, topic = change.row, change.topic
        key = f"{topic.id}-{story_version(row)}"
        is_seen = change_key(change) in seen
        with st.container(key=f"topic-change-{key}", border=True):
            body_col, action_col = st.columns([6.4, 1.35], vertical_alignment="center")
            with body_col:
                st.html(
                    story_row_html(
                        row=row,
                        scope_name=topic.scope_name,
                        badges=(topic.name,),
                        dimensions=dimensions,
                        seen=is_seen,
                        compact=compact,
                        score_note=change.kind,
                        topic_summary=summaries.get(topic.id),
                    )
                )
            with action_col:
                st.button(
                    "Xem diễn biến",
                    key=f"open-{key}",
                    use_container_width=True,
                    on_click=open_detail,
                    args=(
                        UpdateDetail("topic", topic=topic.id, change=change),
                        follows,
                        assistant,
                    ),
                )


def render_entity_cards(
    items: list[Row],
    hits: Mapping[StoryVersion, list[str]],
    names: Mapping[str, str],
    dimensions: Mapping[str, str],
    assistant: Engine | None,
    *,
    compact: bool = False,
) -> None:
    for row in items:
        version = story_version(row)
        key = "-".join(version)
        matched_names = hits.get(version, [])
        scope_name = names.get(row["domain_id"], row["domain_id"])
        with st.container(key=f"entity-story-{key}", border=True):
            body_col, action_col = st.columns([6.4, 1.35], vertical_alignment="center")
            with body_col:
                st.html(
                    story_row_html(
                        row=row,
                        scope_name=str(scope_name),
                        badges=tuple(matched_names),
                        dimensions=dimensions,
                        compact=compact,
                        score_note="Khớp thực thể",
                    )
                )
            with action_col:
                st.button(
                    "Xem diễn biến",
                    key=f"ent-open-{key}",
                    use_container_width=True,
                    on_click=open_detail,
                    args=(
                        UpdateDetail("entity", names=tuple(matched_names), row=row),
                        None,
                        assistant,
                    ),
                )


def render_opened_story(
    row: Row,
    config: Configuration,
    navigate: Navigate,
    assistant: Engine | None,
    *,
    topic: Topic | None = None,
    kind_label: str = "Tin nổi bật",
) -> None:
    """Render the expanded story detail card with facts table, topics, sources and actions."""
    names = {pack.domain_id: pack.name for pack in config.domains}
    scope_name = str(names.get(row["domain_id"]) or row["domain_id"])
    level = evidence_level(row)
    n_sources = int(row.get("independent_sources") or len(row.get("links") or []) or 1)
    ev_tone = "ok" if n_sources >= 2 else "plain"
    flag_html = '<span class="upd-pill warn">Tiêu điểm</span>' if flags(row) else ""
    pub = day(row.get("published_date"))
    pub_part = f" · Đăng {pub.isoformat()}" if pub else ""
    raw_score = row.get("score")
    score_part = (
        f" · Điểm {float(raw_score):.2f}"
        if isinstance(raw_score, (int, float)) and raw_score > 0
        else ""
    )
    facts_rows = ""
    if facts := row.get("facts"):
        rows_html: list[str] = []
        for f in facts:
            kind_lbl = FACT_KINDS.get(str(f.get("kind", "")), str(f.get("kind", "")))
            entity_lbl = str(f.get("entity") or "–")
            val_lbl = str(f.get("value") or MISSING_VALUE)
            unit = str(f.get("unit") or "").strip()
            if unit and unit != MISSING_VALUE:
                val_lbl = f"{val_lbl} · {unit}"
            as_of = str(f.get("as_of") or "").strip()
            as_of_lbl = "–" if not as_of or as_of == MISSING_VALUE else as_of
            rows_html.append(
                f"<tr><td>{escape(kind_lbl)}</td><td>{escape(entity_lbl)}</td>"
                f"<td>{escape(val_lbl)}</td><td>{escape(as_of_lbl)}</td></tr>"
            )
        body_rows = "".join(rows_html)
        facts_rows = (
            '<div><div class="upd-detail-sub">Số liệu trích từ tin</div>'
            '<table class="upd-fact-table"><thead><tr>'
            "<th>Loại</th><th>Thực thể</th><th>Giá trị</th><th>Thời điểm</th>"
            f"</tr></thead><tbody>{body_rows}</tbody></table></div>"
        )
    all_topics = catalogue(config)
    topic_chips = "".join(
        f'<span class="upd-chip-tag">{escape(all_topics[tid].name)}</span>'
        for code in row.get("topics", [])
        if (tid := f"{row['domain_id']}/{code}") in all_topics
    )
    topics_html = (
        '<div><div class="upd-detail-sub">Chủ đề của tin</div>'
        f'<div class="upd-profile-chips">{topic_chips}</div></div>'
        if topic_chips
        else ""
    )
    with st.container(key="update-detail-opened", border=True):
        st.html(
            '<div class="upd-detail-card">'
            '<div class="upd-story-meta">'
            '<span class="upd-pill teal">Tin bạn vừa mở</span>'
            f'<span class="upd-pill info">{escape(scope_name)}</span>'
            f"<span>{escape(str(row['country']))} · Tuần {escape(week_range(row['week']))}"
            f"{escape(pub_part)}</span>"
            "</div>"
            f'<h3 class="upd-detail-title">{escape(str(row["title"]))}</h3>'
            '<div class="upd-story-meta">'
            f'<span class="upd-pill {ev_tone}">{escape(level.code)} · '
            f"{escape(evidence_text(row))}</span>"
            f"{flag_html}"
            f"<span>{n_sources} nguồn độc lập{escape(score_part)}</span>"
            "</div>"
            f'<p class="upd-detail-sum">{escape(str(row["summary"]))}</p>'
            f"{facts_rows}{topics_html}"
            "</div>"
        )
        sources(row)
        with st.container(horizontal=True):
            if topic is not None:
                st.button(
                    "Hỏi về nội dung này",
                    key="update-detail-opened-ask",
                    on_click=open_chat,
                    args=(topic, navigate, [row], row),
                )
            else:
                st.button(
                    "Hỏi về nội dung này",
                    key="update-detail-opened-ask",
                    on_click=ask_story,
                    args=(row, navigate),
                )
            if st.button("Thêm vào bản tổng hợp", key="update-detail-opened-add"):
                select_item(row, kind_label, assistant)
                st.success("Đã thêm vào bản nháp.")


def render_timeline_cards(
    items: list[Row],
    key: str,
    config: Configuration,
    assistant: Engine | None,
    *,
    highlight: StoryVersion | None = None,
) -> None:
    if not items:
        st.info("Chưa có mốc tin trong các kỳ đã xuất bản.")
        return
    timezone = config.pipeline.timezone
    names = {pack.domain_id: pack.name for pack in config.domains}
    dimensions = config.pipeline.dimension_labels
    for row in paginate(items, f"{key}-page", config.pipeline.dashboard.stories_per_page):
        version = story_version(row)
        card_key = "-".join(version)
        label, at = timeline_date(row)
        when = f" · {display_time(at, timezone)}" if at else ""
        scope_name = str(names.get(row["domain_id"]) or row["domain_id"])
        with st.container(key=f"{key}-{card_key}", border=True):
            body_col, action_col = st.columns([6.4, 1.35], vertical_alignment="center")
            with body_col:
                st.html(
                    story_row_html(
                        row=row,
                        scope_name=scope_name,
                        dimensions=dimensions,
                        meta_prefix=f"{label}{when}",
                        highlight=highlight == version,
                    )
                )
            with action_col:
                if st.button(
                    "Thêm vào bản tổng hợp",
                    key=f"update-add-{card_key}",
                    use_container_width=True,
                ):
                    select_item(row, "Mốc tin", assistant)
                    st.success("Đã thêm vào bản nháp.")
            if row.get("trail") or row.get("facts"):
                with st.expander("Nguồn theo thứ tự và số liệu"):
                    render_trail(row)
                    render_story_facts(row)


def render_update_detail(
    detail: UpdateDetail,
    rows: list[Row],
    config: Configuration,
    follows: Follows,
    followed: set[str],
    navigate: Navigate,
    assistant: Engine | None,
    profile: Profile | None,
    manage: Callable[[str], None] | None = None,
) -> bool:
    """Render an inline topic or entity chronology view inside Tôi -> Cập nhật."""
    timezone = config.pipeline.timezone
    with st.container(key="section-update-detail", border=True):
        st.button("Quay lại danh sách cập nhật", key="update-detail-back", on_click=close_detail)
        if detail.kind == "topic":
            topic = catalogue(config).get(detail.topic)
            if topic is None:
                return False
            st.caption(f"Cập nhật › {topic.name} › Diễn biến")
            st.subheader(f"Diễn biến · {topic.name}")
            st.caption(topic.scope_name)
            st.text(topic.description)
            scope_rows = [row for row in rows if row["domain_id"] == topic.scope]
            items = timeline(unique_rows(scope_rows), topic)
            with st.container(horizontal=True):
                follow_button(topic, follows, followed, assistant)
                st.button(
                    "Hỏi về chủ đề",
                    key="update-detail-ask",
                    on_click=open_chat,
                    args=(topic, navigate, items),
                    disabled=not items,
                )
                st.button(
                    "Mở hồ sơ chủ đề đầy đủ",
                    key="update-detail-full",
                    on_click=open_topic,
                    args=(topic.id, navigate, detail.change, assistant),
                )
            st.caption(
                "Hồ sơ chủ đề đầy đủ có thêm Luồng thông tin, so sánh hai kỳ và bảng Bằng chứng."
            )
            if detail.change is not None:
                render_opened_story(
                    detail.change.row,
                    config,
                    navigate,
                    assistant,
                    topic=topic,
                    kind_label=detail.change.kind,
                )
            if assistant is not None and config.pipeline.assistant.summary.enabled and scope_rows:
                render_topic_summary(
                    assistant, topic, scope_rows, max(row["week"] for row in scope_rows), timezone
                )
            st.caption("Các mốc tin liên quan (mới nhất trước)")
            render_timeline_cards(
                items,
                "update-timeline",
                config,
                assistant,
                highlight=story_version(detail.change.row) if detail.change else None,
            )
            return True

        if profile is None:
            return False
        entities = load_entities(config)
        target_names = set(detail.names)
        matched = [row for row in rows if target_names & set(watched_names(row, profile, entities))]
        items = timeline(matched)
        label_names = ", ".join(detail.names)
        st.caption(f"Cập nhật › {label_names} › Diễn biến")
        st.subheader(f"Diễn biến · {label_names}")
        st.caption("Các tin đã xuất bản có số liệu nêu thực thể này, mới nhất trước.")
        with st.container(horizontal=True):
            st.button(
                "Hỏi về thực thể",
                key="update-detail-ask-entity",
                on_click=ask_entity,
                args=(detail.names, items, navigate),
                disabled=not items,
            )
            if manage is not None:
                st.button(
                    "Quản lý thực thể",
                    key="update-detail-manage-entity",
                    on_click=manage,
                    args=("Thực thể",),
                )
        if detail.row is not None:
            render_opened_story(
                detail.row,
                config,
                navigate,
                assistant,
                kind_label="Thực thể",
            )
        st.caption("Các mốc tin liên quan (mới nhất trước)")
        render_timeline_cards(
            items,
            "update-timeline",
            config,
            assistant,
            highlight=story_version(detail.row) if detail.row else None,
        )
        return True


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
