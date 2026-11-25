"""Hỏi đáp page: questions over published snapshots with citations, context and memory.

The open conversation is kept in the page session only (13/11/2026); it is gone after a
reload or "Cuộc trò chuyện mới". The database keeps answer logs and memory, not the text.
"""

import re
import time
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from dataclasses import replace
from datetime import date
from typing import Any
from urllib.parse import urlsplit

import streamlit as st
from sqlalchemy import Engine

from bc02.adapters.clients import EmbeddingClient, embedding_client
from bc02.assistant.watch import WATCHABLE, watch
from bc02.chat import store
from bc02.chat.assistant import ChatModel, Reply, ask, live_chat_model
from bc02.chat.context import ChatContext
from bc02.chat.conversation import TurnState, VisualSpec
from bc02.chat.guard import mask_pii
from bc02.chat.index import build_index, index_size
from bc02.config import ChatVisualSettings, Configuration
from bc02.dashboard.charts import bar_chart
from bc02.dashboard.chat_visuals import render_visual
from bc02.dashboard.collection import processing_blocker
from bc02.dashboard.profile import PROFILE_PAGE, current_user, name_field, profile_picker
from bc02.dashboard.theme import asset_data_url, empty_state
from bc02.dashboard.time_display import period_label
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
SOURCES_SHOWN = 3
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


def render_sources(sources: list[dict[str, Any]], versions: dict[tuple[str, ...], Row]) -> None:
    for source in sources:
        number = f"**[{source['n']}]**"
        if source["kind"] == "fact":
            visual_data = source.get("visual_data")
            description = source["title"] if visual_data else f"{source['title']}: {source['text']}"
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


def render_welcome(*, show_suggestions: bool = True) -> None:
    """Greeting shown before the first question, with one-click starter questions."""
    st.html(
        '<div class="chat-welcome">'
        f'<img src="{asset_data_url("assistant-mark.svg")}#chat-motion" alt="">'
        "<strong>Hỏi gì về thị trường tuần này?</strong>"
        "<p>Trợ lý tìm trong tin đã xuất bản và dẫn nguồn để bạn đối chiếu.</p></div>"
    )
    if not show_suggestions:
        return
    for row in range(0, len(SUGGESTIONS), 2):
        for column, text in zip(st.columns(2), SUGGESTIONS[row : row + 2], strict=False):
            column.button(
                text,
                key=f"chat_suggestion_{row}_{text[:8]}",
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
        # Audit 24/11/2026: offered for single-source stories, this question had no order to
        # show and the reply fell back to "[Chưa có thông tin]".
        if sum(1 for step in trail_of(first) if observed_day(step)) >= 2:
            questions.append(
                f"Nguồn nào đăng đầu tiên và tin lan qua những trang nào: {first['title']}"
            )
        facts = [fact for row in stories for fact in row.get("facts", [])]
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
) -> None:
    avatar = asset_data_url("assistant-mark.svg") if role == "assistant" else None
    with st.chat_message(role, avatar=avatar):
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
        if sources := payload.get("sources"):
            st.caption(f"Nguồn · {len(sources)}")
            shown, rest = sources[:SOURCES_SHOWN], sources[SOURCES_SHOWN:]
            with st.container(key=f"chat-sources-{index}"):
                for number, source in enumerate(shown):
                    with st.container(key=f"chat-source-{index}-{number}"):
                        render_sources([source], versions or {})
            if rest:
                with st.expander(f"Thêm {len(rest)} nguồn"):
                    render_sources(rest, versions or {})
        # A chart or in-answer table already shows the verified figures.
        if payload.get("facts") and not payload.get("visuals") and not visual:
            with st.expander(f"Số liệu khác trong nguồn đã trích · {len(payload['facts'])}"):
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


def context_periods(context: ChatContext, rows: list[Row], config: Configuration) -> str:
    names = {pack.domain_id: pack.name for pack in config.domains}
    snapshots = {(row["domain_id"], row["run_id"]): row for row in rows}
    if context.snapshots:
        return (
            " · ".join(
                f"{names.get(scope, scope)} · "
                + period_label(snapshots[scope, run]["period_at"], config.pipeline.timezone)
                for scope, run in context.snapshots
                if (scope, run) in snapshots
            )
            or "Kỳ đã chọn không còn khả dụng"
        )
    if context.weeks:
        return " · ".join(week_range(week) for week in context.weeks)
    return "Theo câu hỏi và kỳ đã xuất bản"


def render_context(context: ChatContext, rows: list[Row], config: Configuration) -> None:
    """Scope handed over from Chủ đề or Số liệu thị trường, or set in the options."""
    topics = catalogue(config)
    names = {pack.domain_id: pack.name for pack in config.domains}
    label = topics[context.topic_id].name if context.topic_id in topics else "Tất cả chủ đề"
    scope_label = ", ".join(names.get(key, key) for key in context.domains) or "Tất cả scope"
    country_label = ", ".join(context.countries) or "Tất cả quốc gia"
    with st.container(key="chat-context", border=True):
        st.text(f"Phạm vi hỏi đáp · {label} · {scope_label} · {country_label}")
        st.caption(f"Mốc dữ liệu · {context_periods(context, rows, config)}")
        if context.start and context.end:
            st.caption(f"Ngày bài đăng · {context.start:%d/%m/%Y} – {context.end:%d/%m/%Y}")
        if context.as_of:
            st.caption(f"Đã biết đến · {context.as_of:%d/%m/%Y}")
        suggestion = st.session_state.get("chat_handoff")
        with st.container(horizontal=True):
            if suggestion:
                st.button(
                    suggestion, key="chat_handoff_ask", on_click=ask_handoff, args=(suggestion,)
                )
            st.button("Bỏ phạm vi", key="chat_context_clear", on_click=clear_context)


def context_form(context: ChatContext, rows: list[Row], config: Configuration) -> ChatContext:
    """Options form that narrows answers to a scope, topic, country, dates or periods."""
    topics = catalogue(config)
    names = {pack.domain_id: pack.name for pack in config.domains}
    timezone = config.pipeline.timezone
    snapshots = {(row["domain_id"], row["run_id"]): row for row in rows}
    countries = sorted({row["country"] for row in rows} | set(context.countries))
    with st.expander("Phạm vi hỏi đáp"), st.form("chat-context-form"):
        domain = st.multiselect(
            "Scope", list(names), default=list(context.domains), format_func=names.__getitem__
        )
        options = ["", *topics]
        topic = st.selectbox(
            "Chủ đề",
            options,
            index=options.index(context.topic_id if context.topic_id in topics else ""),
            format_func=lambda key: (
                topics[key].name + " · " + topics[key].scope_name if key else "Tất cả"
            ),
        )
        chosen_countries = st.multiselect("Quốc gia", countries, default=list(context.countries))
        dates = st.date_input(
            "Khoảng ngày bài đăng",
            value=(context.start, context.end) if context.start and context.end else [],
        )
        picked = st.multiselect(
            "Kỳ đã xuất bản",
            list(snapshots),
            default=[key for key in context.snapshots if key in snapshots],
            format_func=lambda key: (
                f"{names[key[0]]} · {period_label(snapshots[key]['period_at'], timezone)}"
            ),
        )
        clear_time = (
            st.checkbox("Bỏ mốc thời gian từ câu hỏi trước")
            if context.weeks or context.as_of
            else False
        )
        keep_entity = (
            st.checkbox("Chỉ hỏi về mốc tin đã mở", value=True) if context.entity else False
        )
        if st.form_submit_button("Áp dụng phạm vi"):
            if topic:
                domain = [topics[topic].scope]
            chosen = tuple(key for key in picked if not domain or key[0] in domain)
            start, end = dates if isinstance(dates, tuple) and len(dates) == 2 else (None, None)
            return replace(
                context,
                topic_id=topic,
                domains=tuple(domain),
                countries=tuple(chosen_countries),
                start=start,
                end=end,
                snapshots=chosen,
                entity=context.entity if keep_entity and topic == context.topic_id else None,
                weeks=() if clear_time or chosen else context.weeks,
                as_of=None if clear_time or chosen else context.as_of,
            )
    return context


PENDING_NOTE = "chưa tìm kiếm được đầy đủ"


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
        details.append(f"Một phần dữ liệu mới {PENDING_NOTE}. Đang dùng tin đã có.")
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
            watch(engine, config, user, question, reply)
        except ValueError as error:
            st.warning(str(error))
        except LockBusy:
            st.warning("Đang lưu câu hỏi cho tên này. Hãy thử lại.")
        else:
            st.success("Đã lưu trong Câu hỏi của bạn.")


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
    mark = asset_data_url("assistant-mark.svg")
    with st.container(key="chat-panel", gap=None):
        header = st.container(
            key="chat-bar",
            horizontal=True,
            horizontal_alignment="distribute",
            vertical_alignment="center",
            gap="small",
        )
        header.html(
            '<div class="chat-assistant"><span class="chat-assistant-mark">'
            f'<img src="{mark}" alt=""></span>'
            "<div><strong>Trợ lý Market Trends</strong>"
            "<small>Chỉ đọc tin đã xuất bản</small></div></div>",
            width="content",
        )
        thread = st.container(key="chat-thread", height=460, border=False, autoscroll=bool(user))
        with st.container(key="chat-composer", gap="small"):
            submitted = st.chat_input(
                "Hỏi về tin đã xuất bản",
                key="chat_question",
                max_chars=config.pipeline.chatbot.max_question_chars,
            )
            with st.container(key="chat-notice"):
                st.caption(NOTICE)
    if not user:
        if submitted and submitted.strip():
            use_suggestion(submitted.strip())
        waiting = st.session_state.get("chat_suggestion")
        with thread:
            render_welcome(show_suggestions=not waiting)
            with st.container(key="chat-identity"):
                if waiting:
                    action = "chọn hồ sơ" if personal else "nhập tên"
                    st.caption(f"Câu hỏi sẽ gửi sau khi {action}: “{mask_pii(waiting)}”")
                if personal:
                    profile_picker(engine, "chat-profile-picker")
                    if navigate:
                        st.button("Tạo hoặc quản lý hồ sơ", on_click=navigate, args=(PROFILE_PAGE,))
                else:
                    name_field()
        return
    days = config.pipeline.chatbot.history_days
    current = conversation(user)
    context: ChatContext | None = st.session_state.get("chat_context") if workspace else None
    edited = context
    with header:
        with st.popover("Tùy chọn", help=f"Tùy chọn của {user}"):
            st.button(
                "Cuộc trò chuyện mới",
                key="chat_new",
                on_click=start_new_conversation,
                args=(user,),
                use_container_width=True,
            )
            if personal:
                profile_picker(engine, "chat-profile-picker")
                if navigate:
                    st.button("Quản lý hồ sơ", on_click=navigate, args=(PROFILE_PAGE,))
            else:
                name_field()
            st.caption(
                "Không lưu lịch sử hội thoại: cuộc trò chuyện mất khi tải lại trang. Chỉ các "
                "lượt gần nhất được gửi kèm làm context. Câu hỏi được che email và số điện thoại."
            )
            if workspace:
                edited = context_form(context or ChatContext(), rows, config)
            with st.expander("Chỉ mục tin đã xuất bản"):
                render_index(engine, config)
            render_memory(engine, user, days)
    if workspace and edited != (context or ChatContext()):
        st.session_state["chat_context"] = edited
        st.rerun()
    queued = st.session_state.pop("chat_suggestion", None)
    question = (submitted or "").strip() or queued
    messages = current["messages"]
    versions: dict[tuple[str, ...], Row] = {story_version(row): row for row in rows}
    answered = False
    with thread:
        if context is not None:
            render_context(context, rows, config)
        if not messages and not question:
            render_welcome()
            if workspace:
                starters = [
                    text for text in starter_questions(rows, config) if text not in SUGGESTIONS
                ]
                suggestion_buttons("Gợi ý từ dữ liệu đã xuất bản", starters, "chat-starter")
        for index, message in enumerate(messages):
            render_message(
                message["role"],
                message["content"],
                message["payload"],
                versions,
                index=index,
                visual_settings=config.pipeline.chatbot.visuals,
            )
            for detail in message["payload"].get("details", []):
                st.caption(detail)
            if workspace and config.pipeline.dashboard.personal_assistant:
                if saved := message["payload"].get("watch"):
                    watch_button(engine, config, user, saved[0], saved[1], index)
        last = messages[-1]["payload"] if messages else {}
        if not question:
            suggestion_buttons("Chọn kỳ hoặc phạm vi", last.get("choices", []), "chat-clarify")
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
                )
            if reply is not None:
                payload: dict[str, Any] = {
                    "sources": reply.sources,
                    "remembered": reply.remembered,
                    "visual": reply.visual,
                    "visuals": reply.visuals,
                    "choices": list(reply.choices),
                }
                if workspace:
                    stories = cited_rows(reply.sources, rows)
                    payload["details"] = reply_details(reply, config)
                    payload["facts"] = cited_facts(stories, reply.text)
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
