"""Hỏi đáp page: questions over published snapshots with citations, history and memory."""

import time
from collections.abc import Iterator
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
from bc02.dashboard.theme import empty_state, loading_html
from bc02.delivery.excel import NOTICE

NEW = "__new__"
# Live status shown while the model works; keys are the model stage names.
STAGE_LABELS = {
    "start": "Đang đọc câu hỏi",
    "chat_route": "Đang xác định chủ đề và phạm vi",
    "chat_answer": "Đang tìm trong tin đã xuất bản và soạn câu trả lời",
    "chat_verification": "Đang đối chiếu câu trả lời với nguồn gốc",
}
TYPING_WORD_SECONDS = 0.02
TYPING_MAX_SECONDS = 2.0
SUGGESTIONS = (
    "Tóm tắt các tin nổi bật của kỳ mới nhất",
    "Chủ đề nào tăng mạnh so với kỳ trước?",
    "So sánh kỳ này với kỳ trước",
    "Những tin nào cần kiểm tra lại nguồn?",
)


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


def use_suggestion(text: str) -> None:
    st.session_state["chat_suggestion"] = text


def render_welcome() -> None:
    """Greeting shown before the first question, with one-click starter questions."""
    st.html(
        '<div class="chat-welcome"><strong>Bạn muốn hỏi gì về tin đã xuất bản?</strong>'
        "<p>Trả lời dựa trên các kỳ đã xuất bản, kèm trích dẫn nguồn.</p></div>"
    )
    for row in range(0, len(SUGGESTIONS), 2):
        for column, text in zip(st.columns(2), SUGGESTIONS[row : row + 2], strict=False):
            column.button(
                text,
                key=f"chat_suggestion_{row}_{text[:8]}",
                on_click=use_suggestion,
                args=(text,),
                use_container_width=True,
            )


def render_message(role: str, content: str, payload: dict[str, Any]) -> None:
    with st.chat_message(role):
        st.markdown(content)
        if payload.get("remembered"):
            st.caption("Đã ghi nhớ: " + "; ".join(payload["remembered"]))
        if payload.get("sources"):
            with st.expander(f"Nguồn · {len(payload['sources'])}"):
                render_sources(payload["sources"])


def stream_words(text: str) -> Iterator[str]:
    """Yield the answer word by word; the total typing time is capped so long answers stay quick."""
    words = text.split(" ")
    pause = min(TYPING_WORD_SECONDS, TYPING_MAX_SECONDS / max(len(words), 1))
    for word in words:
        yield word + " "
        time.sleep(pause)


def answer_live(
    engine: Engine, config: Configuration, user: str, session_id: str, question: str
) -> str:
    """Show each stage while the model works, then type the answer. Returns "" on failure.

    Streaming is applied to the verified answer. The answer is checked against its sources before
    it is shown, so unverified text never appears on screen.
    """
    pending = st.empty()
    pending.html(loading_html(STAGE_LABELS["start"]))

    def show_stage(stage: str) -> None:
        pending.html(loading_html(STAGE_LABELS.get(stage, STAGE_LABELS["start"])))

    try:
        reply = ask(
            engine,
            config,
            live_chat_model(config),
            embedding_client(),
            user,
            session_id,
            question,
            on_stage=show_stage,
        )
    except ValueError as exc:
        pending.empty()
        st.error(f"Không trả lời được: {exc}")
        return ""
    pending.empty()
    st.write_stream(stream_words(reply.text))
    return session_id


def name_field() -> str:
    return st.text_input(
        "Người dùng", key="chat_user", help="Lịch sử và memory gắn với tên này."
    ).strip()


def render_chat(engine: Engine, config: Configuration) -> None:
    blocker = processing_blocker(config)
    if blocker:
        st.info(NOTICE)
        empty_state("Chatbot đang bị khóa", blocker)
        return
    user = str(st.session_state.get("chat_user", "")).strip()
    if not user:
        with st.container(key="chat-thread"):
            empty_state("Nhập tên người dùng", "Lịch sử, context và memory được lưu theo tên này.")
            name_field()
        return
    days = config.pipeline.chatbot.history_days
    conversations = {item.id: item.title for item in store.sessions(engine, user)}
    # A session created by the last question is selected before the widget is built.
    pending = st.session_state.pop("chat_session_next", None)
    if pending in conversations:
        st.session_state["chat_session"] = pending
    # One icon button on the right; the conversation picker and options show only when opened.
    with st.container(key="chat-bar", horizontal=True, horizontal_alignment="right"):
        with st.popover("", icon=":material/tune:", help=f"Cuộc trò chuyện và tùy chọn của {user}"):
            chosen = st.selectbox(
                "Cuộc trò chuyện",
                [NEW, *conversations],
                format_func=lambda key: "Cuộc trò chuyện mới" if key == NEW else conversations[key],
                key="chat_session",
            )
            name_field()
            st.caption(f"Lịch sử tự xóa sau {days} ngày. Câu hỏi được che email và số điện thoại.")
            with st.expander("Chỉ mục tin đã xuất bản"):
                render_index(engine, config)
            render_memory(engine, user, days)
    # The composer is pinned to the bottom of the page whatever its position in the script.
    question = st.chat_input("Hỏi về tin đã xuất bản") or st.session_state.pop(
        "chat_suggestion", None
    )
    history = store.messages(engine, chosen) if chosen != NEW else []
    session_id = ""
    with st.container(key="chat-thread"):
        if not history and not question:
            render_welcome()
        for message in history:
            render_message(message.role, message.content, message.payload or {})
        if question:
            # Show the question and a pending answer at once instead of an empty page.
            render_message("user", mask_pii(question), {})
            session_id = (
                chosen if chosen != NEW else store.new_session(engine, user, mask_pii(question))
            )
            with st.chat_message("assistant"):
                session_id = answer_live(engine, config, user, session_id, question)
        with st.container(key="chat-notice"):
            st.caption(NOTICE)
    if session_id:
        st.session_state["chat_session_next"] = session_id
        st.rerun()
