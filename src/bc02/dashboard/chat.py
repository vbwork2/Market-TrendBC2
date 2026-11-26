"""Hỏi đáp page: questions over published snapshots with citations, context and memory.

The open conversation is kept in the page session only (13/11/2026); it is gone after a
reload or "Cuộc trò chuyện mới". The database keeps answer logs and memory, not the text.
"""

import re
import time
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from datetime import date
from html import escape
from typing import Any
from urllib.parse import urlsplit

import streamlit as st
from sqlalchemy import Engine

from bc02.adapters.clients import EmbeddingClient, embedding_client
from bc02.assistant.watch import WATCHABLE, pending, watch, watch_scope
from bc02.chat import store
from bc02.chat.assistant import ChatModel, Reply, ask, live_chat_model
from bc02.chat.commands import STATUS as COMMAND_STATUS
from bc02.chat.commands import Action, apply
from bc02.chat.context import ChatContext
from bc02.chat.conversation import TurnState, VisualSpec
from bc02.chat.guard import mask_pii
from bc02.chat.index import build_index, index_size
from bc02.chat.render import readable_record
from bc02.config import ChatVisualSettings, Configuration
from bc02.dashboard.charts import bar_chart
from bc02.dashboard.chat_visuals import render_visual
from bc02.dashboard.collection import processing_blocker
from bc02.dashboard.profile import PROFILE_PAGE, current_user, name_field, profile_picker
from bc02.dashboard.theme import asset_data_url, empty_state
from bc02.db.locks import LockBusy
from bc02.delivery.excel import NOTICE
from bc02.pipeline.insights import (
    FACT_KINDS,
    MISSING,
    evidence_level,
    numeric,
    observed_day,
    trail_of,
)
from bc02.pipeline.topic_profiles import Row, catalogue, story_version
from bc02.pipeline.trends import week_range

CHAT_STEPS = ("Tìm trong tin đã xuất bản", "Soạn câu trả lời", "Đối chiếu nguồn")
ANSWER_STEPS = {"chat_answer": 1, "chat_verification": 2}
TYPING_WORD_SECONDS = 0.02
TYPING_MAX_SECONDS = 2.0
# Citations listed under an answer before the rest fold into an expander.
# Cases a04, a12, a14, and a05 cited relevant published sources in the 12 November evaluation.
SUGGESTIONS = (
    "Trung tâm ở cữ công lập ở Taebaek cho người dân địa phương thuê với giá ra sao?",
    "Ở Nhật có dịch vụ chăm sóc mẹ sau sinh tại nhà vào ban đêm mới ra mắt không?",
    "Bệnh viện Phụ sản Trung ương mở cơ sở mới ở đâu?",
    "Đài Loan thay đổi trợ cấp IVF như thế nào?",
)


def link_text(value: str) -> str:
    return value.replace("[", "(").replace("]", ")")


def evidence_label(row: Row) -> str:
    """Short evidence badge; the long reason stays on the story card."""
    level = evidence_level(row)
    return f"Bằng chứng {level.code} {level.label}"


def day_text(value: str) -> str:
    try:
        return f"{date.fromisoformat(value):%d/%m/%Y}"
    except ValueError:
        return value


ACTION_LABELS = {
    ("follow", "topic"): "Theo dõi chủ đề",
    ("follow", "entity"): "Theo dõi thực thể",
    ("unfollow", "topic"): "Bỏ theo dõi chủ đề",
    ("unfollow", "entity"): "Bỏ theo dõi thực thể",
    ("watch_question", "question"): "Lưu câu hỏi chờ",
}
OUTSIDE_ARTICLE = "Ngoài bài đang đọc"


def render_sources(
    sources: list[dict[str, Any]],
    versions: dict[tuple[str, ...], Row],
    names: dict[str, str] | None = None,
) -> None:
    for source in sources:
        number = f"**[{source['n']}]**"
        if source["kind"] == "fact":
            visual_data = source.get("visual_data")
            description = (
                source["title"]
                if visual_data
                # Stored tool records are JSON; the reader sees labelled Vietnamese fields.
                else f"{source['title']}: {readable_record(source['text'], names)}"
            )
            st.markdown(f"{number} {description}")
            displayed = set()
            for version in source.get("related_stories", []):
                if (row := versions.get(tuple(version))) and row["links"]:
                    first = row["links"][0]
                    if first not in displayed:
                        st.markdown(f"[{link_text(row['title'])}]({first})")
                        displayed.add(first)
                    st.caption(evidence_label(row))
                    for link in row["links"][1:]:
                        if link in source.get("links", ()) and link not in displayed:
                            st.markdown(f"[{link_text(urlsplit(link).netloc)}]({link})")
                            displayed.add(link)
            if visual_data:
                for link in source.get("links", []):
                    parsed = urlsplit(link)
                    if (
                        link not in displayed
                        and parsed.scheme in {"https", "http"}
                        and parsed.hostname
                    ):
                        st.link_button(parsed.hostname, link)
            continue
        title = link_text(str(source["title"]))
        st.markdown(
            f"{number} [{title}]({source['url']})" if source["url"] else f"{number} {title}"
        )
        row = versions.get(tuple(source.get("story") or ()))
        # Audit 24/11/2026: the snapshot week next to the posting date read as a contradiction,
        # so a citation shows only when the source was posted, its evidence and its flags.
        posted = source.get("published_date")
        details = [
            OUTSIDE_ARTICLE if source.get("outside_article") else "",
            f"Đăng {day_text(posted)}" if posted and posted != MISSING else "",
            evidence_label(row) if row is not None else "",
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
    st.caption(
        f"Chỉ mục gồm {size['story_docs']} tin và {size['chunks']} đoạn bài gốc của các kỳ đã "
        "qua publish gate. Cập nhật sau mỗi kỳ xuất bản mới."
    )
    if st.button("Cập nhật chỉ mục", key="chat_index", use_container_width=True):
        with st.spinner("Đang tạo embedding cho tin đã xuất bản"):
            summary = build_index(engine, config, embedding_client())
        st.success(f"Đã thêm {summary['story_docs']} tin và {summary['chunks']} đoạn.")


def use_suggestion(text: str) -> None:
    st.session_state["chat_suggestion"] = text


def render_welcome(story_docs: int = 0) -> None:
    """Greeting shown before the first question, with index readiness indicator."""
    pill = (
        f'<span class="cw-index-pill"><i></i>Chỉ mục sẵn sàng · '
        f"{story_docs:,} tin đã xuất bản</span>".replace(",", ".")
        if story_docs
        else ""
    )
    st.html(
        '<div class="chat-welcome">'
        f'<img src="{asset_data_url("assistant-mark.svg")}#chat-motion" alt="">'
        "<strong>Hỏi gì về thị trường tuần này?</strong>"
        "<p>Trợ lý tìm trong tin đã xuất bản và dẫn nguồn để bạn đối chiếu.</p>"
        f"{pill}</div>"
    )


def render_chat_topbar_status(
    user: str, context: ChatContext | None, config: Configuration
) -> None:
    """Show active profile and retrieval scope badges at the top of the assistant panel."""
    display = str(
        st.session_state.get("account_display")
        or st.session_state.get("account_name")
        or user
        or "Chưa chọn hồ sơ"
    ).strip()
    initial = (display[0] if display else "?").upper()
    names = {pack.domain_id: pack.name for pack in config.domains}
    topics = catalogue(config)
    chips: list[str] = []
    if context:
        if context.domains:
            scope_text = ", ".join(names.get(d, d) for d in context.domains)
            chips.append(f'<span class="cw-scope-chip">Scope: {escape(scope_text)}</span>')
        if context.topic_id and context.topic_id in topics:
            topic_label = escape(topics[context.topic_id].name)
            chips.append(f'<span class="cw-scope-chip">Chủ đề: {topic_label}</span>')
        if context.countries:
            country_label = escape(", ".join(context.countries))
            chips.append(f'<span class="cw-scope-chip">Quốc gia: {country_label}</span>')
    if not chips:
        chips.append('<span class="cw-scope-chip neutral">Phạm vi: Toàn bộ tin đã xuất bản</span>')
    st.html(
        '<div class="cw-topbar-badges">'
        '<span class="cw-profile-pill">'
        f'<span class="cw-profile-dot" aria-hidden="true">{escape(initial)}</span>'
        f"<strong>{escape(display)}</strong>"
        "</span>"
        f"{''.join(chips)}"
        "</div>"
    )


def render_starter_grid(questions: Sequence[str], key: str) -> None:
    """Display up to 4 opening questions as a tidy 2x2 grid."""
    items = list(questions)[:4]
    if not items:
        return
    with st.container(key=key):
        for offset in range(0, len(items), 2):
            columns = st.columns(2)
            for slot, index in enumerate(range(offset, min(offset + 2, len(items)))):
                text = items[index]
                with columns[slot]:
                    st.button(
                        text,
                        key=f"{key}-{index}",
                        on_click=use_suggestion,
                        args=(text,),
                        use_container_width=True,
                    )


def cited_rows(sources: list[dict[str, Any]], rows: list[Row]) -> list[Row]:
    """Published story versions behind the cited sources, in citation order."""
    versions = {story_version(row): row for row in rows}
    found: dict[tuple[str, str, str], Row] = {}
    for source in sources:
        for story in [source.get("story") or (), *source.get("related_stories", [])]:
            key = tuple(story)
            if len(key) == 3 and key in versions:
                found.setdefault(key, versions[key])
    return list(found.values())


CITATION = re.compile(r"\[\d+\]")
DIGITS = re.compile(r"\d{1,3}(?:[.,\u00a0 ]\d{3})+(?!\d)|\d+")
CONTEXT_COLUMNS = ("Thực thể", "Quốc gia", "Tin")


def figure_numbers(text: str) -> set[str]:
    return {re.sub(r"\D", "", number) for number in DIGITS.findall(text)}


def cited_facts(stories: list[Row], answer: str = "") -> list[dict[str, Any]]:
    """Verified figures of cited stories that the answer did not already state.

    Built by code so numbers never come from the model. Audit 24/11/2026: the full fact list
    repeated the answer and listed text descriptions with a missing unit, so the table keeps
    only figures (a digit and a unit) whose numbers are absent from the answer, and drops
    context columns that hold one value for every row.
    """
    said = figure_numbers(CITATION.sub(" ", answer))
    table = [
        {
            "Loại": FACT_KINDS.get(fact["kind"], fact["kind"]),
            "Thực thể": fact["entity"],
            "Giá trị": fact["value"],
            "Đơn vị": fact["unit"],
            "Thời điểm áp dụng": fact["as_of"],
            "Quốc gia": row["country"],
            "Tin": row["title"],
        }
        for row in stories
        for fact in row.get("facts", [])
        if (numbers := figure_numbers(str(fact["value"])))
        and fact["unit"] not in {"", MISSING}
        and not numbers <= said
    ]
    if len(table) > 1:
        constant = [key for key in CONTEXT_COLUMNS if len({item[key] for item in table}) == 1]
        table = [
            {key: value for key, value in item.items() if key not in constant} for item in table
        ]
    return table


def follow_ups(stories: list[Row], context: ChatContext, config: Configuration) -> list[str]:
    """Up to three next questions grounded in what the answer cited; never sent automatically."""
    topics = catalogue(config)
    questions = []
    if stories:
        first = stories[0]
        shared_entities = set.intersection(
            *({fact["entity"] for fact in row.get("facts", [])} for row in stories)
        )
        facts = [fact for row in stories for fact in row.get("facts", [])]
        services = {fact["entity"] for fact in facts if fact["kind"] == "service"}
        priced = {fact["entity"] for fact in facts if fact["kind"] == "price"}
        named = (shared_entities & services & priced) - {"", MISSING}
        if len(named) == 1 and len({row["country"] for row in stories}) == 1:
            entity = next(iter(named))
            questions.append(
                f"{entity} gồm những gì, giá từ bao nhiêu và khoản phí nào tính riêng?"
            )
        # Audit 24/11/2026: offered for single-source stories, this question had no order to
        # show and the reply fell back to "[Chưa có thông tin]".
        if sum(1 for step in trail_of(first) if observed_day(step)) >= 2:
            questions.append(
                f"Nguồn nào đăng đầu tiên và tin lan qua những trang nào: {first['title']}"
            )
        if facts:
            kind = FACT_KINDS.get(facts[0]["kind"], facts[0]["kind"]).lower()
            questions.append(f"Các quốc gia khác có số liệu {kind} nào trong dữ liệu đã xuất bản?")
        if not context.countries and first["country"] != MISSING:
            questions.append(f"Riêng {first['country']} có gì mới so với kỳ trước?")
    if context.topic_id in topics:
        questions.append(f"Diễn biến của chủ đề {topics[context.topic_id].name} qua các kỳ?")
    questions.append("So sánh kỳ này với kỳ trước")
    return list(dict.fromkeys(questions))[:3]


def starter_questions(rows: list[Row], config: Configuration) -> list[str]:
    """Opening questions taken from the published data the reader can ask about now."""
    topics = catalogue(config)
    current = [row for row in rows if row["current"]]
    counts = Counter(
        f"{row['domain_id']}/{code}"
        for row in current
        for code in row["topics"]
        if f"{row['domain_id']}/{code}" in topics
    )
    questions = [
        f"Có gì mới về {topics[key].name.lower()} ({topics[key].scope_name}) "
        "trong kỳ đang hiển thị?"
        for key, _ in counts.most_common(2)
    ]
    priced = Counter(
        row["country"]
        for row in current
        for fact in row.get("facts", [])
        if fact["kind"] == "price" and row["country"] != MISSING
    )
    if priced:
        country = priced.most_common(1)[0][0]
        questions.append(f"Các nguồn nêu giá dịch vụ ở {country} như thế nào?")
    return [*questions, *SUGGESTIONS][:4]


def render_message(
    role: str,
    content: str,
    payload: dict[str, Any],
    versions: dict[tuple[str, ...], Row] | None = None,
    *,
    index: int = 0,
    visual_settings: ChatVisualSettings | None = None,
    names: dict[str, str] | None = None,
) -> None:
    avatar = asset_data_url("assistant-mark.svg") if role == "assistant" else None
    with st.chat_message(role, avatar=avatar):
        sources = payload.get("sources", [])
        numbers = {str(source["n"]) for source in sources}
        if role == "assistant" and numbers:
            content = re.sub(
                r"(?<!!)\[(\d+)\](?!\()",
                lambda match: (
                    f"[\\[{match[1]}\\]](#chat-reference-{index}-{match[1]})"
                    if match[1] in numbers
                    else match[0]
                ),
                content,
            )
        st.markdown(content)
        for number, spec in enumerate(payload.get("visuals", ())):
            render_visual(
                spec,
                payload.get("sources", []),
                f"chat-visual-{index}-{number}",
                visual_settings or ChatVisualSettings(),
            )
        visual: VisualSpec | None = payload.get("visual")
        if visual and visual.kind == "value_bar":
            st.caption(f"Số liệu đã kiểm chứng · {visual.unit}")
            bar_chart(
                {
                    (
                        f"{row.entity} · {row.country} · {week_range(row.week)} "
                        f"· {row.as_of} [{row.source_number}]"
                    ): value
                    for row in visual.rows
                    if (value := numeric(row.value)) is not None
                },
                visual.unit,
            )
        if payload.get("remembered"):
            st.caption("Đã ghi nhớ: " + "; ".join(payload["remembered"]))
        if sources:
            with st.expander(f"Nguồn đối chiếu · {len(sources)}"):
                for source in sources:
                    number = int(source["n"])
                    with st.container(key=f"chat-source-{index}-{number}"):
                        st.html(f'<span id="chat-reference-{index}-{number}" tabindex="-1"></span>')
                        render_sources([source], versions or {}, names)
        # A chart or in-answer table already shows the verified figures.
        if payload.get("facts") and not payload.get("visuals") and not visual:
            with st.expander(f"Số liệu đối chiếu · {len(payload['facts'])}"):
                st.caption("Bảng do hệ thống dựng từ số liệu đã kiểm chứng, không do AI viết.")
                st.dataframe(payload["facts"], hide_index=True)


def stream_words(text: str) -> Iterator[str]:
    """Yield the answer word by word; the total typing time is capped so long answers stay quick."""
    words = text.split(" ")
    pause = min(TYPING_WORD_SECONDS, TYPING_MAX_SECONDS / max(len(words), 1))
    for word in words:
        yield word + " "
        time.sleep(pause)


def conversation(user: str) -> dict[str, Any]:
    """The open conversation of this user in the page session: log ID and shown messages."""
    key = f"chat-conversation-{user}"
    if key not in st.session_state:
        st.session_state[key] = {"session_id": "", "messages": []}
    current: dict[str, Any] = st.session_state[key]
    return current


def start_new_conversation(user: str) -> None:
    st.session_state.pop(f"chat-conversation-{user}", None)
    clear_context()


def clear_context() -> None:
    st.session_state.pop("chat_context", None)
    st.session_state.pop("chat_handoff", None)


def set_chat_context(context: ChatContext) -> None:
    """Start a conversation scoped to the evidence opened on another page."""
    start_new_conversation(current_user())
    st.session_state["chat_context"] = context


def hand_off(context: ChatContext, question: str) -> None:
    """Open Hỏi đáp with a suggested question the reader can choose to send."""
    set_chat_context(context)
    st.session_state["chat_handoff"] = question


def ask_handoff(text: str) -> None:
    st.session_state.pop("chat_handoff", None)
    use_suggestion(text)


def answer_live(
    engine: Engine,
    config: Configuration,
    user: str,
    session_id: str,
    question: str,
    turns: list[tuple[str, str]],
    *,
    context: ChatContext | None = None,
    demo: bool = False,
    clients: tuple[ChatModel, EmbeddingClient] | None = None,
    previous_turn: TurnState | None = None,
    focus: Sequence[tuple[str, str, str]] = (),
    reader_rows: list[Row] | None = None,
) -> Reply | None:
    """Show each stage while the model works, then type the answer. Returns None on failure.

    Streaming is applied to the verified answer. The answer is checked against its sources before
    it is shown, so unverified text never appears on screen.
    """
    pending = st.empty()

    def show_stage(stage: str) -> None:
        active = ANSWER_STEPS.get(stage, 0)
        steps = "".join(
            f'<li aria-current="step">{label}</li>' if position == active else f"<li>{label}</li>"
            for position, label in enumerate(CHAT_STEPS)
        )
        pending.html(
            '<ol class="chat-progress" aria-label="Tiến trình trả lời" aria-live="polite">'
            f"{steps}</ol>"
        )

    show_stage("start")
    try:
        model, embedding = clients or (live_chat_model(config), embedding_client())
        reply = ask(
            engine,
            config,
            model,
            embedding,
            user,
            session_id,
            question,
            on_stage=show_stage,
            turns=turns,
            context=context,
            demo=demo,
            previous_turn=previous_turn,
            focus=focus,
            reader_rows=reader_rows,
        )
    except ValueError:
        pending.empty()
        return Reply(
            "Chưa thể tạo câu trả lời lúc này. Hãy thử lại.",
            "error",
            status="provider_error",
            context=context or ChatContext(),
        )
    pending.empty()
    st.write_stream(stream_words(reply.text), cursor="▍")
    return reply


# Shared by the answer text and the detail line, so the notice is shown once.
PENDING_NOTE = "đang được lập chỉ mục"


def period_span(weeks: Sequence[str]) -> str:
    """One week as its range; several weeks as their count and overall span."""
    ordered = sorted(weeks)
    if len(ordered) == 1:
        return week_range(ordered[0])
    first, last = week_range(ordered[0]), week_range(ordered[-1])
    return f"{len(ordered)} kỳ, {first.split(' – ')[0]} – {last.split(' – ')[1]}"


def reply_details(reply: Reply, config: Configuration) -> list[str]:
    """One short line naming the scopes and periods the answer searched.

    Audit 24/11/2026: listing every week and per-run index counts made a short answer look
    long. Index coverage is operations metadata and stays on the operations page.
    """
    names = {pack.domain_id: pack.name for pack in config.domains}
    searched = "; ".join(
        f"{names.get(scope, scope)} · {period_span(weeks)}"
        for scope, weeks in sorted(reply.periods.items())
        if weeks
    )
    details = [f"Đã tìm trong {searched}"] if searched else []
    if reply.status == "index_pending" and PENDING_NOTE not in reply.text:
        details.append(f"Một số tin mới {PENDING_NOTE}; câu trả lời dùng các tin đã sẵn sàng.")
    return details


def suggestion_buttons(caption: str, texts: list[str], key: str) -> None:
    if not texts:
        return
    st.caption(caption)
    with st.container(horizontal=True, key=key):
        for number, text in enumerate(texts):
            st.button(text, key=f"{key}-{number}", on_click=use_suggestion, args=(text,))


def watch_button(
    engine: Engine,
    config: Configuration,
    user: str,
    question: str,
    reply: Reply,
    index: int,
) -> None:
    label = "Theo dõi câu hỏi này" if reply.status == "ok" else "Báo tôi khi có thông tin"
    if st.button(label, key=f"watch-question-{index}"):
        try:
            before = {item.id for item in pending(engine, user)}
            saved = watch(engine, config, user, question, reply)
        except ValueError as error:
            st.warning(str(error))
        except LockBusy:
            st.warning("Đang lưu câu hỏi cho tên này. Hãy thử lại.")
        else:
            if saved in before:
                st.info("Câu hỏi này đã được theo dõi, không tạo thêm.")
            else:
                st.success("Đã lưu trong Câu hỏi của bạn. " + watch_scope(reply.context, config))


def confirm_action(
    engine: Engine,
    config: Configuration,
    user: str,
    payload: dict[str, Any],
    number: int,
) -> None:
    action: Action = payload["actions"][number]
    payload.setdefault("action_results", {})[number] = apply(engine, config, user, action)


def action_buttons(
    engine: Engine,
    config: Configuration,
    user: str,
    payload: dict[str, Any],
    index: int,
) -> None:
    """Proposed changes with a confirm button each; the result replaces the button."""
    results = payload.get("action_results", {})
    for number, action in enumerate(payload.get("actions", ())):
        saved, message = results.get(number, (False, ""))
        if saved:
            st.success(message)
            continue
        if message:
            st.warning(message)
        label = ACTION_LABELS[action.operation, action.kind]
        st.button(
            f"{label}: {action.label}" + (f" · {action.country}" if action.country else ""),
            key=f"chat-action-{index}-{number}",
            on_click=confirm_action,
            args=(engine, config, user, payload, number),
        )


def render_chat(
    engine: Engine,
    config: Configuration,
    *,
    rows: list[Row] | None = None,
    demo: bool = False,
    fixture_clients: tuple[ChatModel, EmbeddingClient] | None = None,
    navigate: Callable[[str], None] | None = None,
) -> None:
    """Chat page as of 13/11/2026; the topic workspace adds scope, facts and follow-ups in it."""
    workspace = config.pipeline.dashboard.topic_workspace
    personal = workspace and config.pipeline.dashboard.personal_assistant
    rows = rows or []
    blocker = (
        "Chế độ fixture cần client giả trong phiên kiểm thử."
        if demo and fixture_clients is None
        else None
        if fixture_clients
        else processing_blocker(config)
    )
    if blocker:
        st.info(NOTICE)
        empty_state("Chatbot đang bị khóa", blocker)
        return
    user = current_user()
    if not personal and user:
        st.session_state["chat_user"] = user
    mark = asset_data_url("assistant-mark.svg")
    stats = index_size(engine, config.pipeline.chatbot.chunker_version)
    existing_context: ChatContext | None = (
        st.session_state.get("chat_context") if workspace else None
    )
    active_messages = conversation(user)["messages"] if user else []
    with st.container(key="chat-panel", gap=None):
        with st.container(key="chat-bar", horizontal=True, vertical_alignment="center"):
            render_chat_topbar_status(user, existing_context, config)
            with st.container(
                key="chat-bar-actions",
                horizontal=True,
                horizontal_alignment="right",
                vertical_alignment="center",
            ):
                if user and active_messages:
                    st.button(
                        "Cuộc trò chuyện mới",
                        key="chat_new_top",
                        on_click=start_new_conversation,
                        args=(user,),
                    )
                show_options = st.toggle("Phạm vi & Tùy chọn", key="chat-options-open")
        if show_options:
            chat_column, right_column = st.columns([3, 1])
            options = right_column.container(key="chat-options")
        else:
            chat_column = st.container()
        with chat_column:
            thread = st.container(
                key="chat-thread", height=460, border=False, autoscroll=bool(user)
            )
            with st.container(key="chat-composer", gap="small"):
                submitted = st.chat_input(
                    "Hỏi về tin đã xuất bản",
                    key="chat_question",
                    max_chars=config.pipeline.chatbot.max_question_chars,
                )
                with st.container(key="chat-notice"):
                    st.caption(NOTICE)
    if not user:
        if show_options:
            with options:
                st.caption("Chọn hồ sơ để mở phạm vi tra cứu và câu hỏi đang theo dõi.")
                if personal and navigate:
                    st.button("Quản lý hồ sơ", on_click=navigate, args=(PROFILE_PAGE,))
                render_index(engine, config)
        if submitted and submitted.strip():
            use_suggestion(submitted.strip())
        waiting = st.session_state.get("chat_suggestion")
        with thread:
            render_welcome(stats["story_docs"])
            with st.container(key="chat-identity", border=True):
                if waiting:
                    action = "chọn hồ sơ" if personal else "nhập tên"
                    st.caption(f"Câu hỏi sẽ gửi sau khi {action}: “{mask_pii(waiting)}”")
                if personal:
                    if not navigate:
                        profile_picker(engine, "chat-profile-picker")
                    elif st.button("Tạo hoặc quản lý hồ sơ", type="primary"):
                        if waiting:
                            st.session_state["return_to_pending_chat"] = True
                        navigate(PROFILE_PAGE)
                        st.rerun()
                else:
                    name_field()
            if not waiting:
                starters = list(SUGGESTIONS)
                if workspace:
                    starters = [
                        *starter_questions(rows, config),
                        *[text for text in starters if text not in starter_questions(rows, config)],
                    ]
                render_starter_grid(starters[:4], "chat-starters")
        return
    days = config.pipeline.chatbot.history_days
    current = conversation(user)
    # 26/11/2026: the reader asked that questions search every published story by default, so
    # the options panel no longer offers scope filters. A handoff from another page still sets
    # a scope, shown in the top bar and cleared by "Cuộc trò chuyện mới".
    context: ChatContext | None = st.session_state.get("chat_context") if workspace else None
    if show_options:
        with options:
            st.markdown("##### Hồ sơ & Ghi nhớ")
            st.caption(f"Hồ sơ đang dùng · {user}")
            st.button(
                "Cuộc trò chuyện mới",
                key="chat_new",
                on_click=start_new_conversation,
                args=(user,),
                use_container_width=True,
            )
            if personal:
                if navigate:
                    st.button(
                        "Quản lý hồ sơ",
                        on_click=navigate,
                        args=(PROFILE_PAGE,),
                        use_container_width=True,
                    )
            else:
                name_field()
            render_memory(engine, user, days)
            st.markdown("##### Chỉ mục & Quy tắc phiên")
            with st.expander("Chỉ mục tin đã xuất bản"):
                render_index(engine, config)
            st.caption(
                "Không lưu lịch sử hội thoại: cuộc trò chuyện mất khi tải lại trang. Chỉ các "
                "lượt gần nhất được gửi kèm làm context. Câu hỏi được che email và số điện thoại."
            )
    queued = st.session_state.pop("chat_suggestion", None)
    question = (submitted or "").strip() or queued
    messages = current["messages"]
    versions: dict[tuple[str, ...], Row] = {story_version(row): row for row in rows}
    answered = False
    with thread:
        if context is not None and (suggestion := st.session_state.get("chat_handoff")):
            st.button(suggestion, key="chat_handoff_ask", on_click=ask_handoff, args=(suggestion,))
        if not messages and not question:
            render_welcome(stats["story_docs"])
            starters = list(SUGGESTIONS)
            if workspace:
                starters = [
                    *starter_questions(rows, config),
                    *[text for text in starters if text not in starter_questions(rows, config)],
                ]
            render_starter_grid(starters[:4], "chat-starters")
        for index, message in enumerate(messages):
            render_message(
                message["role"],
                message["content"],
                message["payload"],
                versions,
                index=index,
                visual_settings=config.pipeline.chatbot.visuals,
                names={pack.domain_id: pack.name for pack in config.domains},
            )
            action_buttons(engine, config, user, message["payload"], index)
            for detail in message["payload"].get("details", []):
                st.caption(detail)
            if personal and (saved := message["payload"].get("watch")):
                watch_button(engine, config, user, saved[0], saved[1], index)
        last = messages[-1]["payload"] if messages else {}
        if not question:
            suggestion_buttons(
                last.get("choice_label", "Chọn kỳ hoặc phạm vi"),
                last.get("choices", []),
                "chat-clarify",
            )
            suggestion_buttons("Hỏi tiếp", last.get("follow_ups", []), "chat-follow")
            if current.get("retry") and st.button("Thử lại câu hỏi", key="chat_retry"):
                question = current["retry"]
        if question:
            # Show the question and a pending answer at once instead of an empty page.
            masked = mask_pii(question)
            render_message("user", masked, {})
            current["session_id"] = current["session_id"] or store.new_session(engine, user)
            turns = [(message["role"], message["content"]) for message in messages]
            with st.chat_message("assistant", avatar=mark + "#chat-motion"):
                reply = answer_live(
                    engine,
                    config,
                    user,
                    current["session_id"],
                    question,
                    turns,
                    context=context,
                    demo=demo,
                    clients=fixture_clients,
                    previous_turn=current.get("previous_turn"),
                    focus=current.get("focus", ()),
                    # The workspace rows are the published rows with evidence and trails.
                    reader_rows=rows if workspace and rows else None,
                )
            if reply is not None:
                payload: dict[str, Any] = {
                    "sources": reply.sources,
                    "remembered": reply.remembered,
                    "visual": reply.visual,
                    "visuals": reply.visuals,
                    "choices": list(reply.choices),
                    "actions": reply.actions,
                }
                if reply.status == COMMAND_STATUS:
                    payload["choice_label"] = "Chọn mục"
                elif cited := [tuple(s["story"]) for s in reply.sources if s.get("story")]:
                    current["focus"] = cited
                if workspace:
                    stories = cited_rows(reply.sources, rows)
                    payload["details"] = reply_details(reply, config)
                    payload["facts"] = (
                        [] if reply.status == COMMAND_STATUS else cited_facts(stories, reply.text)
                    )
                    payload["follow_ups"] = (
                        follow_ups(stories, reply.context, config)
                        if reply.status in {"ok", "index_pending"}
                        else []
                    )
                    if config.pipeline.dashboard.personal_assistant and reply.status in WATCHABLE:
                        payload["watch"] = (masked, reply)
                current["retry"] = question if reply.status == "provider_error" else ""
                if reply.turn:
                    current["previous_turn"] = reply.turn
                    payload["turn"] = reply.turn
                elif not config.pipeline.chatbot.plan.enabled:
                    current.pop("previous_turn", None)
                messages.append({"role": "user", "content": masked, "payload": {}})
                messages.append({"role": "assistant", "content": reply.text, "payload": payload})
                if context is not None:
                    st.session_state["chat_context"] = reply.context
                answered = True
    if answered:
        st.rerun()
