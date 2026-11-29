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
    delete_all,
    load,
    log_event,
    suggestions,
    update_fields,
)
from bc02.config import Configuration
from bc02.dashboard import auth
from bc02.dashboard.follows import Follows
from bc02.dashboard.theme import render_theme_picker
from bc02.delivery.mail import recipient_groups
from bc02.pipeline.entities import load_entities
from bc02.pipeline.insights import FACT_KINDS, plain
from bc02.pipeline.topic_profiles import Row, catalogue

PROFILE_PAGE = "Hồ sơ"
IDENTITY_NOTE = "Hồ sơ cá nhân được gắn với tài khoản đã đăng nhập."


def current_user() -> str:
    return auth.authenticated_user()


def workspace_follows(config: Configuration, database: str) -> Follows:
    return Follows(
        config.pipeline.dashboard.topic_workspace_db, sha256(database.encode()).hexdigest()
    )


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
    user = current_user()
    with st.container(key="account-layout"):
        information = st.container(key="section-account-information", border=True)
        sidebar = st.container(key="account-sidebar")
        with sidebar, st.container(key="section-account-session", border=True):
            st.subheader("Phiên đăng nhập")
            with st.container(
                horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"
            ):
                st.text(f"Đang đăng nhập · {user}")
                st.button("Đăng xuất", key="account-logout", on_click=auth.logout)
        with information:
            st.subheader("Tài khoản")
            profile = load(engine, user)
            if profile is None:
                st.error("Không thể mở hồ sơ của tài khoản đang đăng nhập.")
                return
            st.caption("Tên hiển thị xuất hiện ở tiêu đề trang và trong menu tài khoản.")
            with st.form("account-information", border=False):
                with st.container(key="account-fields"):
                    full_name = st.text_input("Họ và tên", value=profile.full_name, max_chars=80)
                    display = st.text_input(
                        "Tên hiển thị", value=profile.display_name, max_chars=80
                    )
                if user == "demo":
                    st.caption("Mọi người dùng tài khoản demo đều thấy thông tin hồ sơ này.")
                with st.container(
                    key="account-save", horizontal=True, horizontal_alignment="right"
                ):
                    saved = st.form_submit_button("Lưu thông tin", type="primary")
                if saved:
                    full_name = full_name.strip()
                    display = display.strip()
                    update_fields(engine, user, full_name=full_name, display_name=display)
                    st.session_state.update(account_name=full_name, account_display=display)
                    st.session_state["profile_notice"] = "Đã lưu thông tin cá nhân."
                    st.rerun()
        with sidebar, st.container(key="section-account-appearance", border=True):
            st.subheader("Giao diện")
            render_theme_picker()
        with sidebar, st.container(key="section-account-data", border=True):
            st.subheader("Dữ liệu hồ sơ")
            database = engine.url.render_as_string(hide_password=False)
            shared = workspace_follows(config, database)
            follows = shared.for_profile(user)
            with st.expander("Xóa dữ liệu hồ sơ"):
                st.caption(
                    "Xóa thông tin cá nhân, theo dõi và dữ liệu trợ lý của tài khoản này. "
                    "Tài khoản đăng nhập vẫn được giữ."
                )
                confirmed = st.checkbox(
                    "Tôi xác nhận xóa dữ liệu trợ lý cá nhân", key="profile-delete-confirm"
                )
                if st.button("Xóa dữ liệu", disabled=not confirmed, key="profile-delete"):
                    follows.clear()
                    delete_all(engine, user)
                    st.session_state.clear()
                    st.session_state.update(
                        authenticated_user=user,
                        active_page=PROFILE_PAGE,
                        profile_notice="Đã xóa dữ liệu hồ sơ.",
                    )
                    st.query_params["page"] = PROFILE_PAGE
                    st.rerun()


def render_user_profile(engine: Engine, config: Configuration, rows: list[Row]) -> None:
    user = current_user()
    profile = reader_profile(engine)
    if not profile:
        st.info("Hồ sơ của tài khoản đang được khởi tạo. Tải lại trang để tiếp tục.")
        return
    shared = workspace_follows(config, engine.url.render_as_string(hide_password=False))
    interests, topics, entities = st.tabs(
        ["Mối quan tâm", "Chủ đề", "Thực thể"], key="profile-tabs", on_change="rerun"
    )
    with interests:
        with st.container(key="section-profile-interests", border=True):
            render_interests(engine, config, rows, user, profile)
    with topics:
        render_tracking(config, user, shared.for_profile(user), shared)
    with entities:
        with st.container(key="section-profile-entities", border=True):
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
    editing = st.session_state.get(edit_key)
    with st.container(
        horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"
    ):
        st.write(" · ".join(summary) or "Hồ sơ chưa chọn mối quan tâm.")
        if not editing:
            st.button("Chỉnh sửa", on_click=st.session_state.update, args=({edit_key: True},))
    if editing:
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
            with st.container(horizontal=True, horizontal_alignment="right"):
                saved = st.form_submit_button("Lưu thay đổi", type="primary")
                cancelled = st.form_submit_button("Hủy")
            if saved:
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
            if cancelled:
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
        with st.container(horizontal=True, horizontal_alignment="right"):
            saved = st.form_submit_button("Lưu chủ đề", type="primary")
        if saved:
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
    with st.container(key="entity-picker"):
        selected = st.selectbox(
            "Chọn thực thể",
            choices,
            index=None,
            format_func=lambda item: f"{item.name} · {item.country}",
            key=f"entity-add-{user}",
        )
        start_following = st.button("Theo dõi thực thể", type="primary", disabled=selected is None)
    if start_following and selected:
        added = WatchedEntity(name=selected.name, country=selected.country)
        update_fields(
            engine, user, watched_entities=[item.model_dump() for item in [*watched, added]]
        )
        st.rerun()
    st.subheader("Thực thể đang theo dõi")
    if not watched:
        st.caption("Hồ sơ chưa theo dõi thực thể nào.")
    for index, row in enumerate(watched):
        with st.container(
            horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"
        ):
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
