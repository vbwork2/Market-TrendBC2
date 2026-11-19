"""Shared identity, profile settings and interest defaults for the reader workspace."""

from collections.abc import Callable
from typing import Literal

import streamlit as st
from sqlalchemy import Engine

from bc02.assistant.profile import (
    EventKind,
    Profile,
    delete_all,
    load,
    log_event,
    save,
    suggestions,
)
from bc02.config import Configuration
from bc02.pipeline.insights import FACT_KINDS
from bc02.pipeline.topic_profiles import Row

PROFILE_PAGE = "Hồ sơ của tôi"
IDENTITY_NOTE = "Tên do bạn tự khai và hệ thống không xác thực danh tính."


def current_user() -> str:
    return str(st.session_state.get("chat_user") or "").strip()


def name_field() -> str:
    return st.text_input(
        "Người dùng", key="chat_user", help=IDENTITY_NOTE, on_change=reset_delete_confirmation
    ).strip()


def reset_delete_confirmation() -> None:
    st.session_state.pop("profile-delete-confirm", None)


def reader_profile(engine: Engine | None) -> Profile | None:
    if engine is None:
        return None
    user = current_user() or name_field()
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
    if not user or st.session_state.get("profile_setup_dismissed") == user:
        return
    with st.container(key="section-assistant-setup", border=True):
        st.text("Chọn thị trường và loại số liệu bạn muốn ưu tiên.")
        with st.container(horizontal=True):
            st.button("Thiết lập hồ sơ", on_click=navigate, args=(PROFILE_PAGE,))
            if st.button("Để sau"):
                st.session_state["profile_setup_dismissed"] = user
                st.rerun()


def render_user_profile(engine: Engine, config: Configuration, rows: list[Row]) -> None:
    st.subheader(PROFILE_PAGE)
    name_field()
    user = current_user()
    if not user:
        return
    settings = config.pipeline.assistant
    profile = load(engine, user) or Profile()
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
    with st.container(key="assistant-profile-form"), st.form("personal-profile", border=True):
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
        if st.form_submit_button("Lưu hồ sơ", type="primary"):
            profile = Profile(
                roles=roles,
                domains=selected_domains,
                countries=countries,
                fact_kinds=selected_kinds,
                detail=detail,
            )
            save(engine, user, profile)
            st.success("Đã lưu hồ sơ.")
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
            save(
                engine,
                user,
                profile.model_copy(
                    update={item.field: [*getattr(profile, item.field), item.value]}
                ),
            )
            st.rerun()
    with st.expander("Xóa dữ liệu cá nhân"):
        st.caption("Xóa hồ sơ và các dữ liệu trợ lý cá nhân gắn với tên đang dùng.")
        confirmed = st.checkbox(
            "Tôi xác nhận xóa dữ liệu trợ lý cá nhân", key="profile-delete-confirm"
        )
        if st.button("Xóa dữ liệu", disabled=not confirmed, key="profile-delete"):
            delete_all(engine, user)
            st.session_state.pop(f"visit-{user}", None)
            st.session_state.pop(f"digest-all-{user}", None)
            st.session_state[f"digest-seen-{user}"] = True
            reset_delete_confirmation()
            st.session_state["profile_setup_dismissed"] = user
            st.session_state["profile_deleted"] = user
            st.rerun()
    if st.session_state.pop("profile_deleted", None) == user:
        st.success("Đã xóa dữ liệu trợ lý cá nhân.")
