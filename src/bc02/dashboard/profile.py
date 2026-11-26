"""Shared identity, profile settings and interest defaults for the reader workspace."""

from collections.abc import Callable
from hashlib import sha256
from typing import Literal

import streamlit as st
from sqlalchemy import Engine

from bc02.assistant.profile import (
    EventKind,
    Profile,
    WatchedEntity,
    create,
    delete_all,
    load,
    log_event,
    profile_names,
    suggestions,
    update_fields,
)
from bc02.config import Configuration
from bc02.dashboard.follows import Follows
from bc02.delivery.mail import recipient_groups
from bc02.pipeline.entities import load_entities
from bc02.pipeline.insights import FACT_KINDS, plain
from bc02.pipeline.topic_profiles import Row, catalogue

PROFILE_PAGE = "Hồ sơ"
IDENTITY_NOTE = "Tên do bạn tự khai và hệ thống không xác thực danh tính."


def current_user() -> str:
    return str(st.session_state.get("chat_user") or "").strip()


def name_field() -> str:
    return st.text_input(
        "Người dùng", key="chat_user", help=IDENTITY_NOTE, on_change=reset_delete_confirmation
    ).strip()


def switch_profile(user: str) -> None:
    previous = current_user()
    if previous != user:
        drafts = st.session_state.setdefault("profile_drafts", {})
        drafts[previous] = {}
        for key in list(st.session_state):
            if str(key).startswith(("brief_", "brief-prepared-", "prep_")):
                drafts[previous][key] = st.session_state.pop(key)
            elif key in {
                "market_query",
                "market_entity",
                "topic_opened_change",
                "topic_profile",
                "update_mode",
                "update_topics",
                "update_date_picker",
                "update_dates",
                "update_detail",
            }:
                st.session_state.pop(key, None)
        st.session_state.update(drafts.pop(user, {}))
        if previous:
            for key in ("chat_context", "chat_handoff", "chat_suggestion"):
                st.session_state.pop(key, None)
        reset_delete_confirmation()
    st.session_state["chat_user"] = user


def profile_picker(engine: Engine, key: str) -> str:
    names = profile_names(engine)
    user = current_user()
    if user not in names:
        user = ""
    if st.session_state.get(key) != (user or None):
        st.session_state[key] = user or None

    def select_profile() -> None:
        switch_profile(st.session_state[key] or "")

    st.selectbox(
        "Hồ sơ đang dùng",
        names,
        index=None,
        key=key,
        placeholder="Chọn hồ sơ",
        help=IDENTITY_NOTE,
        on_change=select_profile,
    )
    return user


def workspace_follows(config: Configuration, database: str) -> Follows:
    return Follows(
        config.pipeline.dashboard.topic_workspace_db, sha256(database.encode()).hexdigest()
    )


def reset_delete_confirmation() -> None:
    st.session_state.pop("profile-delete-confirm", None)


def reader_profile(engine: Engine | None) -> Profile | None:
    if engine is None:
        return None
    user = current_user()
    return load(engine, user) if user else None


def record_event(engine: Engine | None, kind: EventKind, target: str, row: Row) -> None:
    if engine is not None and (user := current_user()):
        log_event(engine, user, kind, target, row)


def configure_filters(prefix: str, defaults: dict[str, list[str]]) -> bool:
    """Seed defaults on identity/profile changes and keep later manual choices in the session."""
    key = f"{prefix}_profile_defaults"
    profile_state = (current_user(), defaults)
    previous = st.session_state.get(key)
    if previous == profile_state:
        return False
    if previous is not None or any(defaults.values()):
        for field, values in defaults.items():
            st.session_state[f"{prefix}_{field}"] = values
        st.session_state.pop(f"{prefix}_filters_edited", None)
    st.session_state[key] = profile_state
    return True


def render_setup(navigate: Callable[[str], None]) -> None:
    user = current_user()
    if st.session_state.get("profile_setup_dismissed") == user:
        return
    with st.container(key="section-assistant-setup", border=True):
        st.text("Chọn thị trường và loại số liệu bạn muốn ưu tiên.")
        with st.container(horizontal=True):
            st.button("Thiết lập hồ sơ", on_click=navigate, args=(PROFILE_PAGE,))
            if st.button("Để sau"):
                st.session_state["profile_setup_dismissed"] = user
                st.rerun()


def render_personal_info(engine: Engine, config: Configuration) -> None:
    with st.form("account-information"):
        full_name = st.text_input(
            "Họ và tên", value=st.session_state.get("account_name", ""), max_chars=80
        )
        display = st.text_input(
            "Tên hiển thị", value=st.session_state.get("account_display", ""), max_chars=80
        )
        st.caption("Thông tin này dùng chung cho các hồ sơ trong phiên hiện tại.")
        if st.form_submit_button("Lưu thông tin"):
            st.session_state.update(account_name=full_name.strip(), account_display=display.strip())
            st.rerun()
    st.subheader("Quản lý hồ sơ")
    user = profile_picker(engine, "profile-picker")
    with st.expander("Tạo hồ sơ mới", expanded=not user):
        with st.form("create-profile", clear_on_submit=True, border=False):
            name = st.text_input("Tên hồ sơ", max_chars=80)
            if st.form_submit_button("Tạo hồ sơ", type="primary"):
                try:
                    created = create(engine, name)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    if created:
                        switch_profile(name.strip())
                        st.session_state["profile_notice"] = "Đã tạo hồ sơ."
                        st.rerun()
                    st.error("Tên hồ sơ đã tồn tại. Chọn hồ sơ đó trong danh sách.")
    if not user or load(engine, user) is None:
        return
    database = engine.url.render_as_string(hide_password=False)
    shared = workspace_follows(config, database)
    follows = shared.for_profile(user)
    with st.expander("Xóa hồ sơ"):
        st.caption("Xóa hồ sơ đang chọn, dữ liệu theo dõi và dữ liệu trợ lý gắn với hồ sơ.")
        confirmed = st.checkbox(
            "Tôi xác nhận xóa dữ liệu trợ lý cá nhân", key="profile-delete-confirm"
        )
        if st.button("Xóa dữ liệu", disabled=not confirmed, key="profile-delete"):
            follows.clear()
            delete_all(engine, user)
            for key in (
                f"visit-{user}",
                f"digest-all-{user}",
                f"digest-seen-{user}",
                f"chat-conversation-{user}",
            ):
                st.session_state.pop(key, None)
            switch_profile("")
            st.session_state["profile_drafts"].pop(user, None)
            st.session_state["profile_notice"] = "Đã xóa dữ liệu trợ lý cá nhân."
            st.rerun()


def render_user_profile(engine: Engine, config: Configuration, rows: list[Row]) -> None:
    user = current_user()
    profile = reader_profile(engine)
    if not profile:
        st.info("Chọn hoặc tạo hồ sơ trong Thông tin cá nhân.")
        return
    shared = workspace_follows(config, engine.url.render_as_string(hide_password=False))
    interests, topics, entities = st.tabs(
        ["Mối quan tâm", "Chủ đề", "Thực thể"], key="profile-tabs", on_change="rerun"
    )
    with interests:
        render_interests(engine, config, rows, user, profile)
    with topics:
        render_tracking(config, user, shared.for_profile(user), shared)
    with entities:
        render_entities(engine, config, user, profile)


def render_interests(
    engine: Engine, config: Configuration, rows: list[Row], user: str, profile: Profile
) -> None:
    settings = config.pipeline.assistant
    domains = {pack.domain_id: pack.name for pack in config.domains}
    kinds: dict[str, str] = {
        kind: FACT_KINDS[kind] for kind in config.pipeline.chatbot.fact_kind_terms
    }
    markets = sorted(
        {row["country"] for row in rows if row["country"]}
        | set(config.pipeline.country_aliases.values())
        | set(profile.countries)
    )
    detail_labels: dict[Literal["short", "full"] | None, str] = {
        None: "Không ưu tiên",
        "short": "Ngắn gọn",
        "full": "Đầy đủ",
    }
    edit_key = f"profile-edit-{user}"
    summary = [
        *profile.roles,
        *(domains.get(domain, domain) for domain in profile.domains),
        *profile.countries,
        *(kinds.get(kind, kind) for kind in profile.fact_kinds),
        *([detail_labels[profile.detail]] if profile.detail else []),
    ]
    st.write(" · ".join(summary) or "Hồ sơ chưa chọn mối quan tâm.")
    if not st.session_state.get(edit_key):
        st.button("Chỉnh sửa", on_click=st.session_state.update, args=({edit_key: True},))
    else:
        with st.form(f"personal-profile-{user}", border=True):
            roles = st.multiselect(
                "Vai trò",
                settings.roles,
                default=[role for role in profile.roles if role in settings.roles],
                placeholder="Chọn vai trò",
            )
            selected_domains = st.multiselect(
                "Scope",
                list(domains),
                default=[value for value in profile.domains if value in domains],
                format_func=domains.__getitem__,
                placeholder="Chọn scope",
            )
            countries = st.multiselect(
                "Quốc gia", markets, default=profile.countries, placeholder="Chọn quốc gia"
            )
            selected_kinds = st.multiselect(
                "Loại số liệu",
                list(kinds),
                default=[value for value in profile.fact_kinds if value in kinds],
                format_func=kinds.__getitem__,
                placeholder="Chọn loại số liệu",
            )
            detail = st.selectbox(
                "Mức chi tiết",
                list(detail_labels),
                index=list(detail_labels).index(profile.detail),
                format_func=lambda value: detail_labels[value],
            )
            if st.form_submit_button("Lưu thay đổi", type="primary"):
                update_fields(
                    engine,
                    user,
                    roles=roles,
                    domains=selected_domains,
                    countries=countries,
                    fact_kinds=selected_kinds,
                    detail=detail,
                )
                st.session_state.pop(edit_key, None)
                st.session_state["profile_notice"] = "Đã lưu mối quan tâm."
                st.rerun()
            if st.form_submit_button("Hủy"):
                st.session_state.pop(edit_key, None)
                st.rerun()
    labels = {
        "domains": domains,
        "countries": dict(zip(markets, markets, strict=True)),
        "fact_kinds": kinds,
    }
    pending = [
        item
        for item in suggestions(engine, user, profile, settings)
        if item.value in labels[item.field]
    ]
    if pending:
        st.subheader("Gợi ý cho hồ sơ")
    for item in pending:
        label = labels[item.field][item.value]
        if st.button(f"Thêm {label} vào hồ sơ?", key=f"profile-suggest-{item.field}-{item.value}"):
            update_fields(
                engine,
                user,
                **{item.field: [*getattr(profile, item.field), item.value]},
            )
            st.rerun()


def render_tracking(
    config: Configuration,
    user: str,
    follows: Follows,
    shared: Follows,
) -> None:
    topics = catalogue(config)
    followed = follows.followed_topics()
    with st.form(f"profile-topics-{user}", border=True):
        st.subheader("Chủ đề đang theo dõi")
        selected = st.multiselect(
            "Chủ đề",
            list(topics),
            default=sorted(followed & topics.keys()),
            format_func=lambda key: f"{topics[key].name} · {topics[key].scope_name}",
        )
        if st.form_submit_button("Lưu chủ đề"):
            follows.edit(set(selected) - followed, (followed & topics.keys()) - set(selected))
            st.session_state["profile_notice"] = "Đã lưu chủ đề theo dõi."
            st.rerun()
    if (new_topics := (shared.followed_topics() & topics.keys()) - followed) and st.button(
        "Sao chép chủ đề theo dõi chung", key=f"profile-copy-topics-{user}"
    ):
        follows.edit(new_topics, set())
        st.session_state["profile_notice"] = "Đã sao chép chủ đề vào hồ sơ."
        st.rerun()


def render_entities(engine: Engine, config: Configuration, user: str, profile: Profile) -> None:
    watched = profile.watched_entities
    st.subheader("Thêm thực thể")
    query = plain(
        st.text_input("Tìm theo tên, tên gọi khác hoặc quốc gia", key=f"entity-search-{user}")
    )
    choices = [
        item
        for item in load_entities(config).entities
        if (
            not query
            or any(query in plain(value) for value in (item.name, item.country, *item.aliases))
        )
        and not any(
            plain(row.name) in {plain(n) for n in (item.name, *item.aliases)}
            and (not row.country or plain(row.country) == plain(item.country))
            for row in watched
        )
    ]
    selected = st.selectbox(
        "Chọn thực thể",
        choices,
        index=None,
        format_func=lambda item: f"{item.name} · {item.country}",
        key=f"entity-add-{user}",
    )
    if st.button("Theo dõi thực thể", disabled=selected is None) and selected:
        added = WatchedEntity(name=selected.name, country=selected.country)
        update_fields(
            engine, user, watched_entities=[item.model_dump() for item in [*watched, added]]
        )
        st.rerun()
    st.subheader("Thực thể đang theo dõi")
    if not watched:
        st.caption("Hồ sơ chưa theo dõi thực thể nào.")
    for index, row in enumerate(watched):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.write(" · ".join(filter(None, [row.name, row.country])))
            if st.button("Bỏ theo dõi", key=f"entity-remove-{user}-{index}"):
                update_fields(
                    engine,
                    user,
                    watched_entities=[
                        item.model_dump() for i, item in enumerate(watched) if i != index
                    ],
                )
                st.rerun()


def render_report_settings(engine: Engine, user: str, profile: Profile) -> None:
    try:
        groups = sorted(recipient_groups())
    except ValueError as exc:
        st.error(str(exc))
        return
    if profile.report_group and profile.report_group not in groups:
        st.warning("Nhóm email đã chọn hiện không có trong cấu hình.")
    with st.form(f"profile-report-{user}", border=True):
        audience = st.text_input(
            "Người hoặc nhóm đọc báo cáo", value=profile.report_audience, max_chars=120
        )
        options = ["", *groups]
        if profile.report_group and profile.report_group not in groups:
            options.append(profile.report_group)
        group = st.selectbox(
            "Nhóm email nhận báo cáo định kỳ",
            options,
            index=options.index(profile.report_group),
            format_func=lambda key: key or "Chưa chọn",
        )
        st.caption("Quản trị viên cấu hình địa chỉ của từng nhóm qua REPORT_RECIPIENT_GROUPS.")
        if st.form_submit_button("Lưu người nhận"):
            if "@" in audience:
                st.error("Nhập tên hoặc vai trò của người đọc. Chọn nhóm email ở bên dưới.")
            else:
                update_fields(engine, user, report_audience=audience.strip(), report_group=group)
                st.session_state["report_notice"] = "Đã lưu người nhận báo cáo."
                st.rerun()
