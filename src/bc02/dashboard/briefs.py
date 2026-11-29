"""Compose an editable session draft from references to published story versions."""

from datetime import date

import streamlit as st
from sqlalchemy import Engine

from bc02.assistant.prep import Filters, Section, parse_goal, prep_sections, verified_summaries
from bc02.assistant.watch import pending
from bc02.chat.guard import REFUSALS, mask_pii
from bc02.config import Configuration
from bc02.dashboard.profile import configure_filters, current_user, reader_profile, record_event
from bc02.dashboard.time_display import display_time
from bc02.delivery.excel import NOTICE
from bc02.pipeline.entities import EntityCatalog, load_entities
from bc02.pipeline.insights import FACT_KINDS, MISSING
from bc02.pipeline.topic_profiles import (
    Row,
    StoryVersion,
    catalogue,
    evidence_rows,
    story_version,
    timeline_date,
)
from bc02.pipeline.trends import week_range


def select_item(row: Row, kind: str, assistant: Engine | None = None) -> None:
    items = st.session_state.setdefault("brief_items", {})
    version = story_version(row)
    if version not in items:
        record_event(assistant, "add_brief", row["story_id"], row)
        items[version] = kind


def markdown_brief(
    title: str,
    items: list[tuple[Row, str]],
    config: Configuration,
    note: str = "",
    *,
    prepared: list[Section] | None = None,
) -> str:
    timezone = config.pipeline.timezone
    names = {pack.domain_id: pack.name for pack in config.domains}
    periods: dict[str, None] = {}
    points, chronology, gaps = [], [], []
    sources: dict[str, int] = {}
    for row, kind in items:
        name = names[row["domain_id"]]
        published = row.get("snapshot_published_at") or "Chưa ghi nhận giờ xuất bản thực tế"
        periods[
            f"- {name} · tuần {week_range(row['week'])} · {display_time(published, timezone)}"
        ] = None
        label, date = timeline_date(row)
        chronology.append(
            f"- {label}{' ' + display_time(date, timezone) if date else ''} · {row['title']}"
        )
        if row.get("fixture"):
            periods["- Dữ liệu fixture · Demo cục bộ"] = None
        for claim in evidence_rows(row):
            links = []
            for url in claim["links"]:
                number = sources.setdefault(url, len(sources) + 1)
                links.append(f"[Nguồn {number}](<{url}>)")
            points.append(f"- **{kind}** · {claim['text']} · {' · '.join(links)}")
        if row["flags"] or not date:
            flags = row["flag_reasons"] or row["flags"] or ["Chưa xác định thời điểm"]
            gaps.append(f"- {row['title']} · " + " · ".join(flags))
        if row["independent_sources"] < 2:
            gaps.append(f"- {row['title']} · Chưa đủ chứng cứ xác nhận độc lập từ nhiều nguồn.")
    sections = [
        f"# {title.strip() or 'Bản tổng hợp BC02'}",
        "## Phạm vi và mốc chốt\n" + "\n".join(periods),
        "## Điểm mới và bằng chứng đã chọn\n" + "\n".join(points),
        "## Diễn biến\n" + "\n".join(chronology),
        "## Điều chưa rõ\n" + "\n".join(gaps or ["- Chưa ghi nhận cờ trong các mục đã chọn."]),
        "## Nguồn\n" + "\n".join(f"- [{number}](<{url}>)" for url, number in sources.items()),
    ]
    if prepared:
        if not items:
            sections = sections[:1]
        else:
            sections.append("## Chuẩn bị nhanh")
        heading = "###" if items else "##"
        sections += [
            f"{heading} {section.title}\n" + "\n".join(section.lines) for section in prepared
        ]
    if note.strip():
        sections.append("## Ghi chú của người soạn\n" + note.strip())
    return "\n\n".join([*sections, NOTICE]) + "\n"


def edit_item(key: StoryVersion, shift: int) -> None:
    items: dict[StoryVersion, str] = st.session_state["brief_items"]
    if shift == 0:
        items.pop(key, None)
        return
    order = list(items)
    index = order.index(key)
    other = index + shift
    if 0 <= other < len(order):
        order[index], order[other] = order[other], order[index]
        st.session_state["brief_items"] = {version: items[version] for version in order}


def apply_goal(config: Configuration, entities: EntityCatalog, countries: tuple[str, ...]) -> None:
    inferred = parse_goal(st.session_state["prep_goal"], config, entities, countries)
    for key, values in (
        ("scope", inferred.domains),
        ("country", inferred.countries),
        ("kind", inferred.kinds),
        ("topic", inferred.topics),
        ("entity", inferred.entity_ids),
    ):
        if values or key in {"topic", "entity"}:
            st.session_state[f"prep_{key}"] = list(values)


def render_prep(rows: list[Row], config: Configuration, engine: Engine) -> None:
    profile = reader_profile(engine)
    user = current_user()
    if st.session_state.get("prep_owner", user) != user:
        st.session_state.pop("brief_prepared", None)
    st.session_state["prep_owner"] = user
    entities = load_entities(config)
    entity_names = {entity.id: entity.name for entity in entities.entities}
    names = {pack.domain_id: pack.name for pack in config.domains}
    topics = {key: topic.name for key, topic in catalogue(config).items()}
    markets = tuple(
        sorted(
            (
                {row["country"] for row in rows}
                | set(config.pipeline.country_aliases.values())
                | {entity.country for entity in entities.entities}
                | set(profile.countries if profile else ())
            )
            - {MISSING, ""}
        )
    )
    configure_filters(
        "prep",
        {
            "scope": [domain for domain in profile.domains if domain in names] if profile else [],
            "country": profile.countries if profile else [],
            "kind": [kind for kind in profile.fact_kinds if kind in FACT_KINDS] if profile else [],
            "topic": [],
            "entity": [],
        },
    )
    with st.container(key="section-quick-prep", border=True):
        st.subheader("Chuẩn bị nhanh")
        goal = st.text_input(
            "Mục tiêu",
            max_chars=300,
            key="prep_goal",
            on_change=apply_goal,
            args=(config, entities, markets),
        )
        with st.container(horizontal=True):
            scopes = st.multiselect(
                "Scope",
                list(names),
                format_func=names.__getitem__,
                key="prep_scope",
                placeholder="Tất cả",
            )
            countries = st.multiselect(
                "Quốc gia", markets, key="prep_country", placeholder="Tất cả"
            )
            kinds = st.multiselect(
                "Loại số liệu",
                list(FACT_KINDS),
                format_func=FACT_KINDS.__getitem__,
                key="prep_kind",
                placeholder="Tất cả",
            )
        with st.container(horizontal=True):
            chosen_topics = st.multiselect(
                "Chủ đề",
                list(topics),
                format_func=topics.__getitem__,
                key="prep_topic",
                placeholder="Tất cả",
            )
            chosen_entities = (
                st.multiselect(
                    "Thực thể",
                    list(entity_names),
                    format_func=entity_names.__getitem__,
                    key="prep_entity",
                    placeholder="Tất cả",
                )
                if entity_names
                else []
            )
        dates = st.date_input("Khoảng ngày đăng", value=[], format="DD/MM/YYYY", key="prep_dates")
        selected_dates = (dates,) if isinstance(dates, date) else (dates or ())
        if not st.button(
            "Tạo bản nháp", key="prep-create", type="primary", disabled=not goal.strip()
        ):
            return
        parsed = parse_goal(goal, config, entities, markets)
        if parsed.refusal:
            st.warning(REFUSALS[parsed.refusal])
            return
        if len(selected_dates) == 1:
            st.warning("Chọn cả ngày bắt đầu và ngày kết thúc của khoảng.")
            return
        start, end = selected_dates if len(selected_dates) == 2 else (None, None)
        filters = Filters(
            tuple(scopes),
            tuple(countries),
            tuple(kinds),
            tuple(chosen_topics),
            tuple(chosen_entities),
            start,
            end,
        )
        st.session_state["brief_title"] = mask_pii(goal.strip())
        st.session_state["brief_prepared"] = prep_sections(
            rows,
            filters,
            config,
            entities=entities,
            watches=pending(engine, user),
            summaries=(
                verified_summaries(engine) if config.pipeline.assistant.summary.enabled else []
            ),
        )
        for index in range(len(st.session_state["brief_prepared"])):
            st.session_state.pop(f"brief-prepared-{index}", None)


def render_draft(rows: list[Row], config: Configuration, assistant: Engine | None = None) -> None:
    st.caption("Bản nháp ở trong phiên này. Hãy tải bản Markdown trước khi tải lại trang.")
    if assistant is not None:
        render_prep(rows, config, assistant)
    prepared: list[Section] = st.session_state.get("brief_prepared", [])
    selected = st.session_state.get("brief_items", {})
    versions = {story_version(row): row for row in rows}
    items = [(versions[key], kind) for key, kind in selected.items() if key in versions]
    if len(items) < len(selected):
        st.warning("Một số mục không còn trong dữ liệu đã xuất bản và được bỏ khỏi bản tải.")
    if not items and not prepared:
        st.info("Chọn “Thêm vào bản tổng hợp” ở Cập nhật của tôi hoặc hồ sơ Chủ đề.")
        return
    st.session_state.setdefault("brief_title", "Bản tổng hợp BC02")
    title = st.text_input("Tiêu đề bản tổng hợp", key="brief_title")
    with st.container(key="brief-editor", border=True):
        for index, (row, kind) in enumerate(items):
            key = story_version(row)
            with st.expander(f"{index + 1}. {row['title']}"):
                st.caption(kind)
                st.text(row["summary"])
                for n, url in enumerate(row["links"], 1):
                    st.link_button(f"Mở nguồn {n}", url)
                for label, shift in (("Chuyển lên", -1), ("Chuyển xuống", 1), ("Bỏ mục", 0)):
                    st.button(
                        label,
                        key=f"brief-{key}-{shift}",
                        on_click=edit_item,
                        args=(key, shift),
                        disabled=(shift == -1 and index == 0)
                        or (shift == 1 and index == len(items) - 1),
                    )
    note = st.text_area("Ghi chú của người soạn", key="brief_note")
    if prepared:
        with st.expander("Chỉnh các phần Chuẩn bị nhanh"):
            prepared = [
                Section(
                    section.title,
                    tuple(
                        st.text_area(
                            section.title,
                            "\n".join(section.lines),
                            key=f"brief-prepared-{index}",
                        ).splitlines()
                    ),
                )
                for index, section in enumerate(prepared)
            ]
        st.session_state["brief_prepared"] = prepared
    draft = markdown_brief(title, items, config, note, prepared=prepared)
    with st.expander("Xem trước bản tổng hợp"):
        st.markdown(draft)
    st.download_button(
        "Tải bản Markdown",
        draft.encode("utf-8"),
        "FIXTURE_BC02-ban-tong-hop.md"
        if any(row.get("fixture") for row, _ in items)
        or (prepared and any(row.get("fixture") for row in rows))
        else "BC02-ban-tong-hop.md",
        mime="text/markdown",
        on_click="ignore",
        type="primary",
    )
