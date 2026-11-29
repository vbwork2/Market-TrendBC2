"""Market facts board: verified numbers from published stories, compared by kind and country."""

import re
from collections.abc import Callable
from html import escape
from typing import Any

import streamlit as st
from sqlalchemy import Engine

from bc02.assistant.digest import Digest, absence_digest, aware, record_visit
from bc02.assistant.profile import Profile
from bc02.assistant.watch import pending
from bc02.chat.context import ChatContext
from bc02.config import Configuration
from bc02.dashboard.briefs import select_item
from bc02.dashboard.chat import hand_off
from bc02.dashboard.profile import configure_filters, current_user, reader_profile
from bc02.dashboard.stories import normalized
from bc02.dashboard.time_display import display_time
from bc02.db.models import utcnow
from bc02.delivery.excel import NOTICE
from bc02.pipeline.entities import load_entities
from bc02.pipeline.insights import (
    FACT_KINDS,
    SIGNAL_NOTE,
    coverage,
    evidence_text,
    fact_changes,
    fact_rows,
    report_signals,
)
from bc02.pipeline.topic_profiles import Row, story_version
from bc02.pipeline.trends import week_range

Navigate = Callable[[str], None]
StoryActions = Callable[[Row, str], None]
SOURCE_NOTE = (
    "Số liệu do AI trích từ bài gốc, đã qua bước kiểm chứng của từng tin. Hệ thống không quy "
    "đổi tiền tệ và không gộp các đơn vị hoặc thời điểm khác nhau."
)


def ask_fact(fact: Row, row: Row, navigate: Navigate) -> None:
    hand_off(
        ChatContext(
            domains=(row["domain_id"],),
            countries=(row["country"],),
            snapshots=((row["domain_id"], row["run_id"]),),
            entity=story_version(row),
        ),
        f"Số liệu {fact['entity']}: {fact['value']} {fact['unit']} áp dụng khi nào, điều kiện "
        "gì, và nguồn nào nêu?",
    )
    navigate("Hỏi đáp")


def table_rows(facts: list[Row], *, show_entities: bool = True) -> list[dict[str, Any]]:
    return [
        {
            "Loại": fact["kind_label"],
            "Thực thể": fact["entity"],
            **({"Thực thể chuẩn": fact.get("entity_name", "")} if show_entities else {}),
            "Giá trị": fact["value"],
            "Đơn vị": fact["unit"],
            "Thời điểm áp dụng": fact["as_of"],
            "Quốc gia": fact["country"],
            "Scope": fact["scope"],
            "Tin": fact["title"],
            "Kỳ": week_range(fact["week"]),
            "Nguồn": fact["url"],
            "Tiêu điểm": "Có" if fact["flagged"] or fact["incomplete"] else "",
            "Mức bằng chứng": fact["evidence"],
        }
        for fact in facts
    ]


def change_rows(changes: list[Row]) -> list[dict[str, Any]]:
    return [
        {
            "Loại": change["kind_label"],
            "Thực thể": change["entity"],
            "Quốc gia": change["country"],
            "Scope": change["scope"],
            "Kỳ trước": week_range(change["before_week"]),
            "Giá trị trước": change["before"],
            "Áp dụng trước": change["before_as_of"],
            "Kỳ mới": week_range(change["after_week"]),
            "Giá trị mới": change["after"],
            "Áp dụng mới": change["after_as_of"],
            "Đơn vị": change["unit"],
            "Chiều": change["direction"] or "Không so sánh số",
            "Nguồn mới": change["row"]["links"][0] if change["row"]["links"] else "",
            "Mức bằng chứng": evidence_text(change["row"]),
            "Tiêu điểm": "Có" if change["row"]["flags"] else "",
        }
        for change in changes
    ]


COMPARE_WEEK_PATTERN = re.compile(r",\s*so với tuần\s+([^,]+)$", re.IGNORECASE)
EVIDENCE_CODE_PATTERN = re.compile(r"E([0-3])")


def split_signal_headline(headline: str, fallback_kind: str) -> tuple[str, str, str, str]:
    """Split a rule-based signal headline into entity, before, after, and comparison week."""
    body = headline.strip()
    compare_week = ""
    if match := COMPARE_WEEK_PATTERN.search(body):
        compare_week = match.group(1).strip()
        body = body[: match.start()].strip()
    entity = fallback_kind
    colon = body.find(":")
    if 0 < colon < 110:
        entity = body[:colon].split(" · ", 1)[0].strip() or fallback_kind
        body = body[colon + 1 :].strip()
    arrow = body.find("→")
    if arrow > 0:
        return entity, body[:arrow].strip(), body[arrow + 1 :].strip(), compare_week
    return entity, "", body, compare_week


def evidence_meter_level(evidence: str) -> int:
    match = EVIDENCE_CODE_PATTERN.search(evidence)
    return int(match.group(1)) if match else 1


def signal_card(
    item: Row,
    key: str,
    names: dict[str, str],
    row: Row,
    assistant: Engine | None,
    actions: StoryActions | None,
    *,
    lead: bool = False,
) -> None:
    """One notable item rendered as a scannable Bento signal card with before/after diff."""
    certainty = "Tiêu điểm" if item["certainty"] == "Cần kiểm tra" else item["certainty"]
    scope_name = str(names.get(item["domain_id"], item["domain_id"]) or item["domain_id"])
    week_text = week_range(item["week"])
    entity, before, after, compare_week = split_signal_headline(str(item["headline"]), item["kind"])
    level = evidence_meter_level(str(item["evidence"]))
    ev_short = str(item["evidence"]).split("(", 1)[0].strip() or "E1"
    is_long = len(before) > 160 or len(after) > 160
    certainty_tone = "warn" if certainty == "Tiêu điểm" else "ok"
    diff_class = "upd-diff-box" if lead else "upd-diff-box stacked"
    arrow_text = "→" if lead else "↓"
    if before:
        before_label = f"Trước · {compare_week}" if compare_week else "Trước"
        body_html = (
            f'<div class="{diff_class}">'
            '<div class="upd-diff-col before">'
            f'<span class="upd-diff-lbl">{escape(before_label)}</span>'
            f'<div class="upd-diff-text clamped">{escape(before)}</div>'
            "</div>"
            f'<span class="upd-diff-arrow" aria-hidden="true">{arrow_text}</span>'
            '<div class="upd-diff-col after">'
            f'<span class="upd-diff-lbl">Kỳ mới · {escape(week_text)}</span>'
            f'<div class="upd-diff-text clamped">{escape(after)}</div>'
            "</div>"
            "</div>"
        )
    else:
        body_html = f'<div class="upd-diff-text clamped">{escape(after)}</div>'
    roles_html = (
        f"<span>Nhóm nguồn: {escape(', '.join(item['roles']))}</span>" if item["roles"] else ""
    )
    gap_html = (
        f'<span class="upd-pill warn">Thiếu: {escape(str(item["gap"]))}</span>'
        if item["gap"]
        else ""
    )
    with st.container(key=key, border=True):
        st.html(
            '<div class="upd-sig-inner">'
            '<div class="upd-sig-top">'
            '<div class="upd-sig-badges">'
            f'<span class="upd-pill teal">{escape(str(item["kind"]))}</span>'
            f'<span class="upd-pill info">{escape(scope_name)}</span>'
            f"<span>{escape(str(item['country']))} · Tuần {escape(week_text)}</span>"
            "</div>"
            f'<span class="upd-pill {certainty_tone}">{escape(str(certainty))}</span>'
            "</div>"
            f'<div class="upd-sig-title">{escape(entity)}</div>'
            f"{body_html}"
            '<div class="upd-sig-trust">'
            f'<span class="upd-meter" data-lvl="{level}"><i></i><i></i><i></i>'
            f"<b>{escape(ev_short)}</b></span>"
            f"{roles_html}{gap_html}"
            "</div>"
            "</div>"
        )
        if is_long:
            with st.expander("Xem đầy đủ so sánh"):
                if before:
                    st.caption(f"Trước ({compare_week})" if compare_week else "Trước")
                    st.text(before)
                    st.caption(f"Kỳ mới ({week_text})")
                st.text(after)
        with st.container(horizontal=True):
            for number, url in enumerate(item["links"][:3], 1):
                st.link_button(f"Mở nguồn {number}", url)
            if actions is not None:
                actions(row, key)
            if st.button("Thêm vào bản tổng hợp", key=f"{key}-add"):
                select_item(row, item["kind"], assistant)
                st.success("Đã thêm vào bản nháp.")


def render_signals(
    rows: list[Row],
    config: Configuration,
    assistant: Engine | None = None,
    *,
    actions: StoryActions | None = None,
) -> None:
    """Rule-based notable items of the latest week; the same list goes to Excel and email."""
    signals = report_signals(rows, config, entities=load_entities(config))
    names = {pack.domain_id: pack.name for pack in config.domains}
    versions = {story_version(row): row for row in rows}
    st.subheader("Điều đáng chú ý")
    st.caption(SIGNAL_NOTE)
    if not signals:
        st.info("Kỳ mới nhất của các scope chưa có mục nào đạt các quy tắc trên.")
        return
    start = 0
    if len(signals) % 2 == 1:
        first = signals[0]
        signal_card(
            first,
            "signal-0",
            names,
            versions[first["version"]],
            assistant,
            actions,
            lead=True,
        )
        start = 1
    for offset in range(start, len(signals), 2):
        columns = st.columns(2)
        for slot, index in enumerate(range(offset, min(offset + 2, len(signals)))):
            item = signals[index]
            with columns[slot]:
                signal_card(
                    item,
                    f"signal-{index}",
                    names,
                    versions[item["version"]],
                    assistant,
                    actions,
                )


def mark_digest_seen(user: str) -> None:
    st.session_state[f"digest-seen-{user}"] = True


def absence_text(digest: Digest, timezone: str, answered: int) -> str:
    hours = int(digest.absence.total_seconds() // 3600)
    away = f"{hours // 24} ngày" if hours >= 24 else f"{hours} giờ"
    return (
        f"Bạn vắng {away}. Từ {display_time(digest.since.isoformat(), timezone)}: "
        f"{digest.stories} tin mới, {digest.changes} số liệu thay đổi, "
        f"{answered} câu hỏi đã có câu trả lời."
    )


def render_digest(
    rows: list[Row],
    config: Configuration,
    assistant: Engine | None,
    profile: Profile | None,
    *,
    title: str = "Có gì mới cho bạn",
    actions: StoryActions | None = None,
) -> None:
    """A2 "Có gì mới cho bạn": shown once per absence, above the notable items."""
    user = current_user()
    if assistant is None or not user or st.session_state.get(f"digest-seen-{user}"):
        return
    visit = f"visit-{user}"
    if visit not in st.session_state:
        # A rerun in the same session must not move the stored visit again.
        at = utcnow()
        st.session_state[visit] = (record_visit(assistant, user, at), at)
    all_key = f"digest-all-{user}"
    show_all = st.session_state.get(all_key, False)
    since, at = st.session_state[visit]
    digest = absence_digest(rows, config, None if show_all else profile, since, at)
    if digest is None:
        return
    names = {pack.domain_id: pack.name for pack in config.domains}
    versions = {story_version(row): row for row in rows}
    count = sum(
        (answered := aware(item.answered_at)) is not None and digest.since < answered <= at
        for item in pending(assistant, user)
    )
    with st.container(key="section-digest", border=True):
        st.subheader(title)
        st.text(absence_text(digest, config.pipeline.timezone, count))
        if digest.by_week:
            st.caption(
                "Theo tuần kỳ: một số kỳ chưa ghi giờ xuất bản thực tế nên được so theo tuần."
            )
        if digest.filtered_out:
            st.info("Không có thay đổi trong phần bạn quan tâm.")
            st.button(
                "Xem tất cả cập nhật",
                key="digest-show-all",
                on_click=st.session_state.__setitem__,
                args=(all_key, True),
            )
        elif not digest.items:
            st.caption("Các kỳ mới chưa có mục nào đạt quy tắc của Điều đáng chú ý.")
        for index, item in enumerate(digest.items):
            signal_card(
                item, f"digest-{index}", names, versions[item["version"]], assistant, actions
            )
        st.button("Đã xem", key="digest-seen", on_click=mark_digest_seen, args=(user,))


def render_market(
    rows: list[Row], config: Configuration, navigate: Navigate, assistant: Engine | None = None
) -> None:
    names = {pack.domain_id: pack.name for pack in config.domains}
    st.info(NOTICE)
    st.caption(SOURCE_NOTE)
    profile = reader_profile(assistant)
    if assistant is not None:
        configure_filters(
            "market",
            {
                "scope": [domain for domain in profile.domains if domain in names]
                if profile
                else [],
                "country": profile.countries if profile else [],
                "kind": [FACT_KINDS[kind] for kind in profile.fact_kinds if kind in FACT_KINDS]
                if profile
                else [],
            },
        )
    current_only = st.toggle("Chỉ kỳ đang hiển thị của mỗi scope", key="market_current")
    scoped = [row for row in rows if row["current"]] if current_only else rows
    entities = load_entities(config)
    facts = fact_rows(scoped, names, entities)
    with st.container(horizontal=True):
        scope = st.multiselect(
            "Scope", list(names), format_func=names.__getitem__, key="market_scope"
        )
        kinds = st.multiselect("Loại số liệu", list(FACT_KINDS.values()), key="market_kind")
        countries = st.multiselect(
            "Quốc gia",
            sorted({fact["country"] for fact in facts} | set(profile.countries if profile else [])),
            key="market_country",
        )
        entity_names = {entity.id: entity.name for entity in entities.entities}
        chosen_entities = (
            st.multiselect(
                "Thực thể",
                list(entity_names),
                format_func=entity_names.__getitem__,
                key="market_entity",
                placeholder="Tất cả",
            )
            if entity_names
            else []
        )
    query = st.text_input("Tìm theo thực thể, giá trị hoặc tiêu đề tin", key="market_query")
    if not facts:
        st.info(
            "Chưa có số liệu đã kiểm chứng trong các kỳ đã xuất bản. Số liệu xuất hiện khi tin "
            "nêu giá, quy mô, nhu cầu, vốn, chính sách, dịch vụ hoặc công nghệ kèm bằng chứng."
        )
        return
    terms = normalized(query).split()
    shown = [
        fact
        for fact in facts
        if (not scope or fact["domain_id"] in scope)
        and (not kinds or fact["kind_label"] in kinds)
        and (not countries or fact["country"] in countries)
        and (not chosen_entities or fact.get("entity_id") in chosen_entities)
        and all(
            term
            in normalized(
                f"{fact['entity']} {fact.get('entity_name', '')} {fact['value']} {fact['title']}"
            )
            for term in terms
        )
    ]
    with st.container(horizontal=True):
        st.metric("Số liệu", len(shown), border=True)
        st.metric("Tin nguồn", len({fact["version"] for fact in shown}), border=True)
        st.metric("Quốc gia", len({fact["country"] for fact in shown}), border=True)
        st.metric(
            "Thiếu đơn vị hoặc thời điểm", sum(fact["incomplete"] for fact in shown), border=True
        )
    if not shown:
        st.info("Không có số liệu phù hợp với bộ lọc.")
        return
    st.subheader("Độ phủ bằng chứng theo quốc gia")
    st.caption(
        "Số trong ô là số liệu đã kiểm chứng. Ô 0 nghĩa là kho chưa có số liệu loại đó cho quốc "
        "gia, không có nghĩa thị trường không có."
    )
    _, matrix = coverage(shown)
    st.dataframe(matrix, hide_index=True, key="market-coverage")
    changed = [
        change
        for change in fact_changes(rows, names, entities=entities)
        if (not scope or change["domain_id"] in scope)
        and (not kinds or change["kind_label"] in kinds)
        and (not countries or change["country"] in countries)
        and (not chosen_entities or change.get("entity_id") in chosen_entities)
    ]
    st.subheader("Số liệu thay đổi giữa các kỳ")
    st.caption(
        "Cùng scope, quốc gia, loại, thực thể và đơn vị nhưng giá trị khác kỳ trước. Chỉ ghi "
        "tăng hoặc giảm khi cả hai là số nguyên cùng đơn vị; kiểm tra thời điểm áp dụng."
    )
    if changed:
        st.dataframe(
            change_rows(changed),
            hide_index=True,
            column_config={
                "Nguồn mới": st.column_config.LinkColumn("Nguồn mới", display_text="Mở nguồn")
            },
            key="market-changes",
        )
    else:
        st.caption("Chưa ghi nhận số liệu thay đổi trong phạm vi đang xem.")
    st.subheader("Bảng số liệu")
    st.caption("Chọn một dòng để thêm tin vào bản tổng hợp hoặc hỏi tiếp.")
    event = st.dataframe(
        table_rows(shown, show_entities=bool(entities.entities)),
        hide_index=True,
        column_config={"Nguồn": st.column_config.LinkColumn("Nguồn", display_text="Mở nguồn")},
        on_select="rerun",
        selection_mode="single-row",
        key="market-facts",
    )
    selected = list(getattr(getattr(event, "selection", None), "rows", None) or [])
    if not selected or selected[0] >= len(shown):
        return
    fact = shown[selected[0]]
    row = next(item for item in rows if story_version(item) == fact["version"])
    with st.container(key="market-selected", border=True):
        st.caption(f"{fact['kind_label']} · {fact['country']} · {fact['scope']}")
        st.text(f"{fact['entity']}: {fact['value']} {fact['unit']} · Áp dụng {fact['as_of']}")
        st.text(row["title"])
        with st.container(horizontal=True):
            if st.button("Thêm tin vào bản tổng hợp", key="market-add"):
                select_item(row, "Số liệu", assistant)
                st.success("Đã thêm vào bản nháp.")
            st.button(
                "Hỏi về số liệu này",
                key="market-ask",
                on_click=ask_fact,
                args=(fact, row, navigate),
            )
