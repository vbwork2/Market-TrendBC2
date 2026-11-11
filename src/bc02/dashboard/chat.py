"""Hỏi đáp page: questions over published snapshots with citations, history and memory."""

from typing import Any

import streamlit as st
from sqlalchemy import Engine

from bc02.adapters.clients import embedding_client
from bc02.chat import store
from bc02.chat.assistant import ask, live_chat_model
from bc02.chat.guard import mask_pii
from bc02.chat.index import build_index, index_size
from bc02.config import Configuration
from bc02.dashboard.collection import processing_blocker
from bc02.dashboard.theme import empty_state
from bc02.delivery.excel import NOTICE

NEW = "__new__"


def link_text(value: str) -> str:
    return value.replace("[", "(").replace("]", ")")


def render_sources(sources: list[dict[str, Any]]) -> None:
    for source in sources:
        number = f"**[{source['n']}]**"
        if source["kind"] == "fact":
            st.markdown(f"{number} {source['title']}: {source['text']}")
            continue
        title = link_text(str(source["title"]))
        st.markdown(
            f"{number} [{title}]({source['url']})" if source["url"] else f"{number} {title}"
        )
        details = [
            f"Kỳ tuần {source['week']}" if source.get("week") else "",
            f"Ngày đăng {source['published_date']}" if source.get("published_date") else "",
            "Cần kiểm tra: " + "; ".join(source["flags"]) if source.get("flags") else "",
        ]
        if any(details):
            st.caption(" · ".join(item for item in details if item))
        if source.get("excerpt"):
            st.markdown("> " + source["excerpt"].replace("\n", " "))


def render_memory(engine: Engine, user: str, days: int) -> None:
    items = store.memories(engine, user)
    with st.expander(f"Memory của {user} · {len(items)} mục"):
        st.caption(
            f"Sở thích công việc chatbot ghi nhớ từ câu hỏi. Tự xóa sau {days} ngày không "
            "dùng; không lưu thông tin sức khỏe hay liên hệ."
        )
        for item in items:
            text, action = st.columns([5, 1], vertical_alignment="center")
            text.markdown(item.text)
            if action.button("Xóa", key=f"forget-{item.id}"):
                store.forget(engine, user, item.id)
                st.rerun()


def render_index(engine: Engine, config: Configuration) -> None:
    size = index_size(engine, config.pipeline.chatbot.chunker_version)
    note, action = st.columns([3, 1], vertical_alignment="center")
    note.caption(
        f"Chỉ mục gồm {size['story_docs']} tin và {size['chunks']} đoạn bài gốc của các kỳ đã "
        "qua publish gate. Cập nhật sau mỗi kỳ xuất bản mới."
    )
    if action.button("Cập nhật chỉ mục", key="chat_index", use_container_width=True):
        with st.spinner("Đang tạo embedding cho tin đã xuất bản"):
            summary = build_index(engine, config, embedding_client())
        st.success(f"Đã thêm {summary['story_docs']} tin và {summary['chunks']} đoạn.")


def render_chat(engine: Engine, config: Configuration) -> None:
    st.info(NOTICE)
    blocker = processing_blocker(config)
    if blocker:
        empty_state("Chatbot đang bị khóa", blocker)
        return
    user = st.text_input("Người dùng", key="chat_user", help="Lịch sử và memory gắn với tên này.")
    if not user.strip():
        empty_state("Nhập tên người dùng", "Lịch sử, context và memory được lưu theo tên này.")
        return
    user = user.strip()
    days = config.pipeline.chatbot.history_days
    with st.container(key="section-chat-index", border=True):
        render_index(engine, config)
    conversations = {item.id: item.title for item in store.sessions(engine, user)}
    # A session created by the last question is selected before the widget is built.
    pending = st.session_state.pop("chat_session_next", None)
    if pending in conversations:
        st.session_state["chat_session"] = pending
    chosen = st.selectbox(
        "Cuộc trò chuyện",
        [NEW, *conversations],
        format_func=lambda key: "Cuộc trò chuyện mới" if key == NEW else conversations[key],
        key="chat_session",
    )
    st.caption(f"Lịch sử tự xóa sau {days} ngày. Câu hỏi được che email và số điện thoại.")
    with st.container(key="section-chat-messages", border=True):
        if chosen == NEW:
            st.caption("Hỏi về tin, xu hướng chủ đề, so sánh kỳ hoặc tổng hợp báo cáo đã xuất bản.")
        for message in store.messages(engine, chosen) if chosen != NEW else []:
            with st.chat_message(message.role):
                st.markdown(message.content)
                payload = message.payload or {}
                if payload.get("remembered"):
                    st.caption("Đã ghi nhớ: " + "; ".join(payload["remembered"]))
                if payload.get("sources"):
                    with st.expander(f"Nguồn · {len(payload['sources'])}"):
                        render_sources(payload["sources"])
    render_memory(engine, user, days)
    question = st.chat_input("Hỏi về tin, xu hướng, so sánh kỳ hoặc báo cáo đã xuất bản")
    if not question:
        return
    session_id = chosen if chosen != NEW else store.new_session(engine, user, mask_pii(question))
    with st.spinner("Đang tìm trong tin đã xuất bản"):
        try:
            ask(
                engine,
                config,
                live_chat_model(config),
                embedding_client(),
                user,
                session_id,
                question,
            )
        except ValueError as exc:
            st.error(f"Không trả lời được: {exc}")
            return
    st.session_state["chat_session_next"] = session_id
    st.rerun()
