"""Manual collection controls with offline demo clients and live policy checks."""

import logging
import os
from _thread import LockType
from pathlib import Path
from threading import Lock

import httpx
import streamlit as st
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from bc02.adapters.clients import FakeEmbeddingClient, FakeLLMClient
from bc02.config import Configuration
from bc02.db.models import CrawlRun
from bc02.pipeline.collect import run_collection
from bc02.pipeline.progress import CollectionProgress, ProgressCallback
from bc02.pipeline.runner import run_fixture
from bc02.policy.gate import Blocklist

logger = logging.getLogger(__name__)


@st.cache_resource
def collection_lock(database: str) -> LockType:
    """Share one lock across browser sessions using the same dashboard database."""
    return Lock()


def collection_blocker(
    config: Configuration, demo: bool, root: Path = Path("config")
) -> str | None:
    try:
        Blocklist(root / "blocklist.txt")
    except (OSError, UnicodeError):
        return "Không đọc được blocklist. Thu thập bị khóa."
    if demo:
        return None
    if os.getenv("BLOCKLIST_APPROVED", "false").lower() != "true":
        return "Blocklist chưa được duyệt. Chỉ được chạy dữ liệu mẫu."
    if config.sources.review_status != "approved":
        return "Danh sách nguồn chưa được rà soát và duyệt."
    contact = os.getenv("CONTACT_EMAIL", "")
    if "@" not in contact or "example" in contact.lower():
        return "Cần email liên hệ thật cho User-Agent trước khi thu thập."
    if not any(source.enabled for source in config.sources.sources):
        return "Chưa có nguồn được bật để thu thập."
    return None


def run_dashboard_collection(
    engine: Engine,
    config: Configuration,
    demo: bool,
    on_progress: ProgressCallback | None = None,
    root: Path = Path("config"),
) -> str:
    lock = collection_lock(engine.url.render_as_string(hide_password=False))
    if not lock.acquire(blocking=False):
        raise PermissionError("Đang có lượt thu thập khác. Vui lòng chờ hoàn tất.")
    try:
        reason = collection_blocker(config, demo, root)
        if reason:
            raise PermissionError(reason)
        if demo:
            # Explicit fake clients prevent environment settings from enabling paid APIs.
            return run_fixture(
                engine,
                config,
                root,
                llm=FakeLLMClient(),
                embedding=FakeEmbeddingClient(),
                on_progress=on_progress,
            )
        with httpx.Client(timeout=config.pipeline.crawler.request_timeout_seconds) as http:
            return run_collection(engine, config, http, root=root, on_progress=on_progress)
    finally:
        lock.release()


def render_collection_controls(engine: Engine, config: Configuration, demo: bool) -> None:
    st.subheader("Chạy thu thập")
    if demo:
        st.caption(
            "DEMO: thu thập từ 4 nguồn giả lập, sau đó xử lý mẫu và kiểm tra publish gate. "
            "Không truy cập website thật hoặc gọi API trả phí."
        )
    else:
        st.caption(
            "Thu thập các nguồn đã bật và được duyệt. Kết quả lưu vào kho thô; "
            "tin chỉ lên dashboard sau bước xử lý AI và publish gate."
        )
    reason = collection_blocker(config, demo)
    busy = collection_lock(engine.url.render_as_string(hide_password=False)).locked()
    label = "Chạy thu thập mẫu" if demo else "Chạy thu thập"
    clicked = st.button(label, key="start_collection", disabled=bool(reason) or busy)
    if reason:
        st.warning(reason)
    elif busy:
        st.info("Đang có lượt thu thập khác. Tải lại trang sau khi lượt đó hoàn tất.")
    if clicked:
        st.session_state.pop("collection_run_id", None)
        with st.status("Đang thu thập", expanded=True) as status:
            bar = st.progress(0.0, text="Đang chuẩn bị nguồn")
            activity = st.empty()

            def update(event: CollectionProgress) -> None:
                phases = {
                    "discovering": "Đang đọc danh sách bài",
                    "fetching": "Đang tải bài",
                    "source_complete": "Đã duyệt nguồn",
                    "processing": "Đang xử lý mẫu và kiểm tra publish gate",
                    "complete": "Đã hoàn tất",
                }
                bar.progress(
                    event.completed / event.total if event.total else 1.0,
                    text=f"{event.completed}/{event.total} nguồn đã duyệt",
                )
                message = phases[event.phase]
                activity.write(f"{message}: {event.source_id}" if event.source_id else message)
                if event.phase == "source_complete":
                    status.write(
                        f"{event.source_id}: tìm thấy {event.discovered}, tải {event.fetched}, "
                        f"giữ lại {event.saved}, lỗi {event.failed}."
                    )

            try:
                run_id = run_dashboard_collection(engine, config, demo, update)
            except PermissionError as exc:
                status.update(label="Chưa thể chạy thu thập", state="error")
                st.error(str(exc))
            except Exception:
                # Keep exception details in server logs, away from article data and secrets.
                logger.exception("Dashboard collection failed")
                status.update(label="Thu thập chưa hoàn tất", state="error")
                st.error("Thu thập gặp lỗi. Kiểm tra nhật ký máy chủ rồi thử lại.")
            else:
                st.session_state["collection_run_id"] = run_id
                status.update(label="Đã hoàn tất lượt thu thập", state="complete")
    previous_run_id = st.session_state.get("collection_run_id")
    if previous_run_id:
        with Session(engine) as session:
            run = session.get(CrawlRun, previous_run_id)
            if run is not None and run.fixture == demo:
                st.success(f"Đã hoàn tất lượt thu thập: {run.id}")
                if run.status == "held":
                    st.warning("Kỳ mẫu chưa đạt publish gate. Dashboard giữ kỳ đã đạt trước đó.")
                stats = run.metrics.get("sources", {})
                st.dataframe(
                    [
                        {
                            "Nguồn": source_id,
                            "Tìm thấy": values.get("discovered", 0),
                            "Đã tải": values.get("fetched", 0),
                            "Bài mới": values.get("new", 0),
                            "Bài trùng": values.get("duplicates", 0),
                            "Có lỗi": bool(values.get("error")) or bool(values.get("failed")),
                        }
                        for source_id, values in stats.items()
                    ],
                    hide_index=True,
                )
                if not demo:
                    st.info(
                        "Bài thô đã lưu. Cần chạy xử lý AI và publish gate trước khi hiển thị tin."
                    )
