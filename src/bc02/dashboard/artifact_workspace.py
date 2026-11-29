"""Serve the approved workspace layout with published data and native Streamlit actions."""

import json
import pickle
from collections import Counter, defaultdict
from collections.abc import Callable
from datetime import UTC, datetime
from functools import lru_cache
from hashlib import blake2b, sha256
from secrets import token_hex
from urllib.parse import urlsplit

import streamlit as st
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session
from streamlit.components.v2.types import ComponentRenderer
from streamlit.delta_generator import DeltaGenerator

from bc02.assistant.market_summary import clean, market_for_rows, open_questions
from bc02.assistant.profile import Profile, load, watched_names
from bc02.chat.context import ChatContext
from bc02.config import Configuration
from bc02.dashboard.auth import logout
from bc02.dashboard.chat import set_chat_context, use_suggestion
from bc02.dashboard.data import DatabaseFlowData
from bc02.dashboard.follows import Follows
from bc02.dashboard.icons import icon_url
from bc02.dashboard.overview import QUICK_PAGE
from bc02.dashboard.profile import PROFILE_PAGE, current_user, workspace_follows
from bc02.dashboard.reports import report_week_options
from bc02.dashboard.theme import brand_mark, design_assets, workspace_theme
from bc02.dashboard.time_display import period_label
from bc02.dashboard.topics import open_topic
from bc02.dashboard.workspace import DISCOURSE_PAGE, TREND_PAGE
from bc02.db.models import MarketSummary
from bc02.pipeline.discourse import load_codebook
from bc02.pipeline.entities import EntityCatalog, load_entities
from bc02.pipeline.insights import FACT_KINDS, evidence_level, fact_changes, trail_of
from bc02.pipeline.topic_profiles import Row, catalogue, story_version
from bc02.pipeline.trends import FALLING, RISING, topic_signals, unique_rows

NAV_MARKS = {
    "tong-quan": "Tổng quan kỳ",
    "cua-toi": "Của tôi",
    "xu-huong": "Chủ đề",
    "thi-truong": "Số liệu thị trường",
    "tin-nguon": "Danh sách tin",
    "hoi-dap": "Hỏi đáp",
    "bao-cao": "Báo cáo",
    "luong-loc": "Thu thập dữ liệu",
    "quan-tri": "Vận hành",
    "toggle": "Kho bài đã cào",
}
# Sections of the single "Vận hành hệ thống" page: title, short description, anchor.
ADMIN_VIEWS = (
    ("Vận hành", "Chạy pipeline, tiến độ, nhật ký, giao báo cáo", "van-hanh"),
    ("Thu thập dữ liệu", "Chạy thu thập, phễu kết quả, nguồn đã duyệt", "thu-thap"),
    ("Kho bài đã cào", "Metadata bài đã lưu, trước khi xuất bản", "kho-bai"),
    ("Xử lý AI", "Gộp tin, tóm tắt, kiểm chứng, chi phí", "xu-ly-ai"),
    ("Kiểm tra xuất bản", "Điều kiện đạt hoặc bị giữ của từng scope", "xuat-ban"),
    ("Giới thiệu", "Phạm vi, cấu hình, tài liệu", "gioi-thieu"),
)
DISCOURSE_VIEW = (DISCOURSE_PAGE, "Rà soát nhãn diễn ngôn", "dien-ngon")
# Every older admin page name opens the same single operations page.
ADMIN_PAGES = frozenset({title for title, _, _ in ADMIN_VIEWS} | {DISCOURSE_PAGE})
ADMIN_TITLE = "Vận hành hệ thống"
ADMIN_DESCRIPTION = (
    "Chạy pipeline, thu thập, xử lý AI, kiểm tra xuất bản và cấu hình trong cùng một trang."
)
# Native Streamlit pages drawn under the workspace header: sidebar route, title, description.
NATIVE_PAGES = {
    "Hỏi đáp": (
        "hoi-dap",
        "Trợ lý",
        "Tra cứu tin và số liệu đã xuất bản, kèm nguồn đối chiếu.",
    ),
    "Báo cáo": ("bao-cao", "Báo cáo", ""),
    "Bản tổng hợp": (
        "bao-cao",
        "Bản tổng hợp",
        "Soạn bản nháp từ bằng chứng đã chọn và tải Markdown.",
    ),
    "Cập nhật của tôi": (
        "cua-toi",
        "Tôi",
        "Theo dõi thay đổi có nguồn trong các chủ đề quan tâm.",
    ),
    PROFILE_PAGE: (
        "cua-toi",
        "Tôi",
        "Thông tin cá nhân, hồ sơ và nội dung theo dõi.",
    ),
    "Chủ đề": (
        "xu-huong",
        "Chủ đề",
        "Tìm chủ đề, xem diễn biến, luồng thông tin và bằng chứng qua các kỳ.",
    ),
}
# The report page keeps the workspace reading above its download and email section.
NATIVE_BELOW = {"Báo cáo"}
# Sidebar routes whose content needs Streamlit, and the page each one opens.
NATIVE_ROUTES = {"hoi-dap": "Hỏi đáp", "bao-cao": "Báo cáo", "quan-tri": "Vận hành"}
# Older reading pages the workspace draws itself.
COMPONENT_ROUTES = {
    QUICK_PAGE: "tong-quan",
    "Tổng quan kỳ": "tong-quan",
    "Danh sách tin": "tin-nguon",
    "Số liệu thị trường": "thi-truong",
    TREND_PAGE: "xu-huong",
}
ROUTES = {"tong-quan", "cua-toi", "xu-huong", "thi-truong", "tin-nguon", "luong-loc"}
CONFIDENCE = {"Thấp": 1, "Vừa": 2, "Cao": 3}
WORKSPACE_KEY = "artifact-workspace"


def mark_navigation() -> None:
    """Ask the workspace to follow the next server-side page change exactly once."""
    st.session_state["aw_token"] = token_hex(6)
    st.session_state.pop("aw_route", None)


def render_workspace_status() -> DeltaGenerator:
    """Mark the approved layout and give data loads an accessible status."""
    status = st.empty()
    status.html(
        '<div class="aw-mode"><span class="aw-load-status" role="status">'
        "Đang tải dữ liệu…</span></div>"
    )
    return status


def native_header(page: str, admin: list[tuple[str, str, str]], user_label: str = "") -> Row | None:
    """Header data for a native page drawn under the workspace, or None for reading pages."""
    if page in ADMIN_PAGES:
        section = next((slug for title, _, slug in admin if title == page), "")
        return {
            "page": page,
            "route": "quan-tri",
            "title": ADMIN_TITLE,
            "sub": ADMIN_DESCRIPTION,
            "below": False,
            "section": section if page != "Vận hành" else "",
        }
    if page not in NATIVE_PAGES:
        return None
    route, title, description = NATIVE_PAGES[page]
    if route == "cua-toi" and user_label:
        title = user_label
    return {
        "page": page,
        "route": route,
        "title": title,
        "sub": description,
        "below": page in NATIVE_BELOW,
        "section": "",
    }


@lru_cache(maxsize=1)
def component() -> ComponentRenderer:
    """Load the approved component from the same package as the dashboard theme."""
    design = design_assets()
    return st.components.v2.component(
        "bc02.approved_workspace",
        html=(design / "artifact-workspace.html").read_text(encoding="utf-8"),
        css=(design / "artifact-workspace.css").read_text(encoding="utf-8"),
        js=(design / "artifact-workspace.js").read_text(encoding="utf-8"),
    )


def published_links(links: list[str]) -> list[str]:
    """Allow only navigable source links in the visual component."""
    result = []
    for link in links:
        try:
            url = urlsplit(link)
        except ValueError:
            continue
        if url.scheme in {"http", "https"} and url.hostname and not url.username:
            result.append(link)
    return result


def public_id(version: tuple[str, str, str]) -> str:
    return sha256("|".join(version).encode()).hexdigest()


def story_data(row: Row, entities: EntityCatalog) -> Row:
    facts = []
    for fact in row.get("facts", []):
        entity = entities.canonical(fact["entity"], row["country"])
        facts.append(
            [fact[key] for key in ("kind", "entity", "value", "unit", "as_of")]
            + [entity.id if entity else ""]
        )
    return {
        "id": public_id(story_version(row)),
        "d": row["domain_id"],
        "w": row["week"],
        "c": row["country"],
        "t": row["title"],
        "s": row["summary"],
        "tp": row["topics"],
        "l": published_links(row["links"]),
        "n": row["independent_sources"],
        "e": evidence_level(row).code,
        "f": bool(row["flags"]),
        "p": row["published_date"],
        "sc": row["score"],
        "dm": row["dimension"],
        "st": sorted({step["stream"] for step in trail_of(row) if step["stream"]}),
        "rl": [step["role"] for step in trail_of(row) if step.get("published_at")],
        "fx": facts,
    }


def reading_data(
    engine: Engine, rows: list[Row], snapshots: list[Row], config: Configuration
) -> Row:
    summary = market_for_rows(engine, rows, config)
    if summary is None or "insights" not in summary.payload:
        return {}
    versions = {
        story_version(row): public_id(story_version(row))
        for row in snapshots
        if published_links(row["links"])
    }

    def cited(line: Row) -> list[str]:
        keys = [tuple(version) for version in line["versions"]]
        return (
            [versions[key] for key in keys] if keys and all(key in versions for key in keys) else []
        )

    payload = summary.payload
    cards = [
        {
            "claim": clean(line["claim"]),
            "why": clean(line["reason"]),
            "conf": CONFIDENCE.get(line["confidence"], 0),
            "watch": clean(line["watch"]),
            "ids": ids,
        }
        for line in payload["insights"]
        if (ids := cited(line))
    ]
    if not cards:
        return {}
    thesis = payload.get("thesis")
    return {
        "cards": cards,
        "thesis": {"text": clean(thesis["text"]), "ids": cited(thesis)}
        if thesis and cited(thesis)
        else None,
        "paragraph": " ".join(clean(line["text"]) for line in payload["summary"] if cited(line)),
        "model": summary.model,
        "version": summary.prompt_version,
        "cost": summary.cost,
    }


def admin_views(config: Configuration) -> list[tuple[str, str, str]]:
    views = list(ADMIN_VIEWS)
    if config.pipeline.dashboard.discourse_review:
        views.insert(-1, DISCOURSE_VIEW)
    return views


@st.cache_data(ttl=30, max_entries=4, show_spinner=False)
def stream_statistics(database: str, config: Configuration, fixture: bool, _engine: Engine) -> Row:
    """Aggregate operational metadata before it reaches the browser."""
    data = DatabaseFlowData(_engine, config)
    groups = Counter(source.stream for source in data.sources() if source.enabled)
    gate = config.pipeline.publish_gate
    collection: dict[str, Counter[str]] = defaultdict(Counter)
    errors: dict[str, Counter[str]] = defaultdict(Counter)
    filtered: dict[str, Counter[str]] = defaultdict(Counter)
    reasons: dict[str, Counter[str]] = defaultdict(Counter)
    per_scope: dict[str, dict[str, Counter[str]]] = defaultdict(lambda: defaultdict(Counter))
    by_scope_set: dict[str, dict[str, Counter[str]]] = defaultdict(lambda: defaultdict(Counter))
    raw: Counter[str] = Counter()
    processed: Counter[str] = Counter()
    run = None if fixture else data.latest_collection()
    if run:
        for item in run.sources:
            collection[item.stream].update(
                {
                    stage: getattr(item, stage)
                    for stage in ("discovered", "too_old", "off_topic", "fetched", "failed")
                }
            )
            if item.error:
                errors[item.stream][item.error] += 1
    if not fixture:
        for doc in data.collected_documents(preview=False):
            raw[doc.stream] += 1
            processed[doc.stream] += doc.processed
            filtered[doc.stream][doc.filter_status] += 1
            scope_key = "|".join(sorted(set(doc.scopes)))
            by_scope_set[doc.stream][scope_key][doc.filter_status] += 1
            reasons[doc.stream].update(doc.filter_reasons)
            for domain in doc.scopes:
                per_scope[doc.stream][domain][doc.filter_status] += 1
    return {
        "enabled": dict(groups),
        "collection": dict(collection),
        "errors": dict(errors),
        "filter": dict(filtered),
        "reasons": dict(reasons),
        "scope_filter": {stream: dict(scopes) for stream, scopes in per_scope.items()},
        "filter_by_scopes": {stream: dict(scopes) for stream, scopes in by_scope_set.items()},
        "raw": dict(raw),
        "processed": dict(processed),
        "latest_run": run.started_at.isoformat() if run else None,
        "gate": {
            "window": gate.source_stream_window_days,
            "min_streams": gate.min_source_streams_per_scope,
        },
    }


def content_key(value: object) -> str:
    """Cheap cache key for the published rows.

    Streamlit hashed the 3,811 rows (12 MB) item by item on every rerun, about 2 s per click
    on 26/11/2026. Pickling and hashing the same content takes about a tenth of that.
    """
    return blake2b(pickle.dumps(value, pickle.HIGHEST_PROTOCOL), digest_size=16).hexdigest()


@st.cache_data(max_entries=8, show_spinner=False)
def published_workspace(
    _rows: list[Row],
    _periods: list[Row],
    content: str,
    config: Configuration,
    entities: EntityCatalog,
    roles: dict[str, str],
    database: str,
    summary_revision: tuple[int, datetime | None],
    _engine: Engine,
) -> tuple[Row, list[Row]]:
    """Prepare the shared reading pages from the published snapshot; content keys the rows."""
    rows, periods = _rows, _periods
    snapshots = unique_rows(rows)
    weeks = sorted({row["week"] for row in snapshots})[-8:]
    snapshots = [row for row in snapshots if row["week"] in weeks]
    names = {pack.domain_id: pack.name for pack in config.domains}
    topics = {pack.domain_id: pack.topics for pack in config.domains}
    settings = config.pipeline.trends
    readings, shifts = {}, {}
    for week in weeks:
        matched = [row for row in snapshots if row["week"] == week]
        if reading := reading_data(_engine, matched, snapshots, config):
            readings[week] = reading
        shifts[week] = [
            {
                "d": signal["domain_id"],
                "id": signal["topic"],
                "label": signal["label"],
                "n": signal["latest"],
                "now": signal["share"],
                "base": signal["baseline_share"],
                "diff": signal["change_points"],
            }
            for signal in topic_signals([row for row in rows if row["week"] <= week], config)
            if signal["latest_week"] == week and signal["status"] in {RISING, FALLING}
        ]
    changes = [
        {
            **{key: value for key, value in change.items() if key not in {"row", "previous"}},
            "story": public_id(story_version(change["row"])),
            "title": change["row"]["title"],
        }
        for change in fact_changes(
            snapshots, names, datetime.min.replace(tzinfo=UTC), entities=entities
        )
    ]
    held = {}
    for item in periods:
        if item["published"] or item["no_news"]:
            continue
        timezone = config.pipeline.timezone
        latest = period_label(item["latest_at"], timezone)
        shown = (
            period_label(item["shown_at"], timezone) if item["shown_at"] else "chưa có kỳ xuất bản"
        )
        held[item["domain_id"]] = f"Kỳ {latest} chưa đạt publish gate. Kỳ hiển thị: {shown}."
    snapshot: Row = {
        "catalogue": {
            "scopes": names,
            "topics": topics,
            "kinds": FACT_KINDS,
            "stories": [story_data(row, entities) for row in snapshots],
        },
        "extras": {
            "entities": [entity.model_dump() for entity in entities.entities],
            "roles": roles,
            "changes": changes,
            "questions": [
                {"text": item["text"], "links": published_links(item["links"])}
                for item in open_questions(snapshots, config)
            ],
        },
        "weeks": weeks,
        "scopeOrder": list(names),
        "trends": {
            "minStories": settings.min_week_stories,
            "change": settings.share_change_points,
            "baseline": settings.baseline_weeks,
        },
        "dimensions": config.pipeline.dimension_labels,
        "readings": readings,
        "shifts": shifts,
        "held": held,
        "brand": brand_mark(),
        "navMarks": {route: icon_url(page, "black") for route, page in NAV_MARKS.items()},
    }
    version = sha256(json.dumps(snapshot, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return {"snapshot": snapshot, "snapshotVersion": version}, snapshots


def workspace_data(
    rows: list[Row], periods: list[Row], engine: Engine, config: Configuration, demo: bool
) -> tuple[Row, list[Row], Follows]:
    entities = load_entities(config)
    database = engine.url.render_as_string(hide_password=False)
    user = current_user()
    identity = user if config.pipeline.dashboard.personal_assistant else ""
    profile: Profile | None = load(engine, identity) if identity else None
    follows = workspace_follows(config, database).for_profile(user)
    can_operate = user == "admin" and not demo
    summary_revision: tuple[int, datetime | None] = (0, None)
    if rows and config.pipeline.delivery.market_summary.enabled:
        with Session(engine) as session:
            count, latest = session.execute(
                select(func.count(MarketSummary.id), func.max(MarketSummary.created_at))
            ).one()
            summary_revision = count, latest
    payload, snapshots = published_workspace(
        rows,
        periods,
        content_key((rows, periods)),
        config,
        entities,
        load_codebook().source_roles,
        database,
        summary_revision,
        engine,
    )
    payload.update(
        {
            "streams": stream_statistics(database, config, False, engine) if can_operate else {},
            "follows": [topic.replace("/", "|", 1) for topic in follows.read()[0]],
            "profile": (
                {
                    "name": identity,
                    "scopes": profile.domains,
                    "countries": profile.countries,
                    "kinds": profile.fact_kinds,
                    "entities": [item.name for item in profile.watched_entities],
                    "entityStories": [
                        public_id(story_version(row))
                        for row in snapshots
                        if profile.watched_entities and watched_names(row, profile, entities)
                    ],
                }
                if profile
                else None
            ),
            "admin": admin_views(config) if can_operate else [],
            "fixture": demo,
        }
    )
    return payload, snapshots, follows


def render_artifact_workspace(
    rows: list[Row],
    periods: list[Row],
    engine: Engine,
    config: Configuration,
    demo: bool,
    navigate: Callable[[str], None],
    page: str = QUICK_PAGE,
) -> str | None:
    """Draw the workspace for the page; return the native page to draw under it, if any."""
    payload, snapshots, follows = workspace_data(rows, periods, engine, config, demo)
    user = current_user()
    can_operate = bool(payload["admin"])
    account_name = str(
        st.session_state.get("account_display") or st.session_state.get("account_name") or user
    ).strip()
    native = (
        native_header(page, payload["admin"], account_name)
        if (can_operate or page not in ADMIN_PAGES)
        else None
    )
    payload["native"] = native
    if page == "Báo cáo":
        options = report_week_options(rows)
        selected = st.session_state.get("report_week")
        payload["reportWeek"] = selected if selected in options else next(iter(options), "")
        payload["reportWeeks"] = options
        # The current report may include a carried-forward week for some scopes.
        current = {(row["domain_id"], row["run_id"]) for row in rows if row["current"]}
        latest = payload["snapshot"]["weeks"][-1] if payload["snapshot"]["weeks"] else ""
        weekly = {(row["domain_id"], row["run_id"]) for row in snapshots if row["week"] == latest}
        payload["currentSummaryWeek"] = latest if current == weekly else ""
    payload["accountName"] = account_name
    payload["profileName"] = user
    payload["theme"] = workspace_theme()
    payload["nativeRoutes"] = {
        **{
            route: target
            for route, target in NATIVE_ROUTES.items()
            if can_operate or target not in ADMIN_PAGES
        },
        **(
            {"ho-so": PROFILE_PAGE, "cua-toi": "Cập nhật của tôi"}
            if config.pipeline.dashboard.personal_assistant
            else {}
        ),
    }
    payload["route"] = (
        st.session_state.get("aw_route", "tong-quan")
        if page == QUICK_PAGE
        else COMPONENT_ROUTES.get(page, "tong-quan")
    )
    payload["go"] = st.session_state.get("aw_token", "")
    version = payload["snapshotVersion"]
    if st.session_state.get("aw_snapshot_sent") == version:
        del payload["snapshot"]

    def open_view() -> None:
        # Handle the click before the script reads data for the destination page.
        if not user or current_user() != user:
            return
        action = st.session_state.get(WORKSPACE_KEY, {}).get("open_view")
        if isinstance(action, dict) and isinstance(target := action.get("page"), str):
            if target == "reload-snapshot":
                st.session_state.pop("aw_snapshot_sent", None)
            elif target == "logout":
                logout()
            elif not can_operate and (
                target in ADMIN_PAGES or (target == "route" and action.get("route") == "luong-loc")
            ):
                return
            else:
                if target == "Báo cáo" and action.get("week") in report_week_options(rows):
                    st.session_state["report_week"] = action["week"]
                handle_action(target, action, snapshots, follows, config, navigate)

    component()(data=payload, key=WORKSPACE_KEY, on_open_view_change=open_view)
    st.session_state["aw_snapshot_sent"] = version
    return native["page"] if native else None


def handle_action(
    page: str,
    action: Row,
    snapshots: list[Row],
    follows: Follows,
    config: Configuration,
    navigate: Callable[[str], None],
) -> None:
    """Apply one click from the workspace: follow a topic, ask the chatbot or open a page."""
    if page == "follow-topic":
        name = action.get("topic")
        active = action.get("active")
        if isinstance(name, str) and name in catalogue(config) and isinstance(active, bool):
            follows.toggle(name, active)
        return
    if page == "route":
        # Leave a native page for a reading page the workspace draws itself.
        if action.get("route") in ROUTES:
            navigate(QUICK_PAGE)
            st.session_state["aw_route"] = action["route"]
        return
    if page == "profile":
        page = PROFILE_PAGE if config.pipeline.dashboard.personal_assistant else "Cập nhật của tôi"
    if page == PROFILE_PAGE and not config.pipeline.dashboard.personal_assistant:
        return
    if page == "Chủ đề" and isinstance(name := action.get("topic"), str):
        if name in catalogue(config):
            open_topic(name, navigate)
        return
    if page == "Hỏi đáp" and isinstance(question := action.get("question"), str):
        question = question.strip()[: config.pipeline.chatbot.max_question_chars]
        if question:
            context = ChatContext()
            story = next(
                (row for row in snapshots if public_id(story_version(row)) == action.get("story")),
                None,
            )
            if story:
                context = ChatContext(
                    domains=(story["domain_id"],),
                    countries=(story["country"],),
                    snapshots=((story["domain_id"], story["run_id"]),),
                    entity=story_version(story),
                )
            elif isinstance(topic := action.get("topic"), str) and topic in catalogue(config):
                context = ChatContext(topic_id=topic, domains=(topic.split("/", 1)[0],))
            set_chat_context(context)
            use_suggestion(question)
    if page in NATIVE_PAGES or page in ADMIN_PAGES:
        navigate(page)
