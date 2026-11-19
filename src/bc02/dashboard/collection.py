"""Manual live collection and processing controls, without fixture fallback."""

import logging
import os
from _thread import LockType
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

import httpx
import streamlit as st
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from bc02.adapters.bge import check_connection
from bc02.adapters.clients import live_clients
from bc02.config import Configuration
from bc02.dashboard.reports import ReportBundle, published_report
from bc02.dashboard.repository import published_rows
from bc02.dashboard.time_display import display_time, period_label
from bc02.db.locks import LockBusy
from bc02.db.models import CrawlRun
from bc02.pipeline.collect import run_collection
from bc02.pipeline.filtering import run_filtering
from bc02.pipeline.process import run_processing
from bc02.pipeline.progress import CollectionProgress, ProgressCallback
from bc02.policy.gate import live_http_client

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class WorkflowResult:
    collection_id: str
    processing_id: str
    report: ReportBundle | None


def run_dashboard_workflow(
    engine: Engine,
    config: Configuration,
    on_progress: ProgressCallback | None = None,
    on_stage: Callable[[str, str], None] | None = None,
    root: Path = Path("config"),
) -> WorkflowResult:
    """Hold one lock across collection, real AI processing and published report creation."""
    lock = collection_lock(engine.url.render_as_string(hide_password=False))
    if not lock.acquire(blocking=False):
        raise PermissionError("Đang có lượt thu thập hoặc xử lý khác. Vui lòng chờ hoàn tất.")
    try:
        # Check both stages before spending any network requests or provider budget.
        reason = collection_blocker(config, root) or processing_blocker(config, root)
        if reason:
            raise PermissionError(reason)
        try:
            check_connection(config)
        except (httpx.HTTPError, ValueError):
            raise PermissionError(
                "BGE-M3 chưa sẵn sàng. Mở Xử lý AI để kiểm tra kết nối trước khi chạy lại."
            ) from None
        collected = live_collection(engine, config, on_progress, root)
        if on_stage:
            on_stage("collected", collected)
        processed = run_processing(engine, config, root)
        if on_stage:
            on_stage("processed", processed)
        report = published_report(engine, config) if published_rows(engine, False) else None
        return WorkflowResult(collected, processed, report)
    finally:
        lock.release()


@st.cache_resource
def collection_lock(database: str) -> LockType:
    """Share one lock across browser sessions using the same dashboard database."""
    return Lock()


def live_collection(
    engine: Engine,
    config: Configuration,
    on_progress: ProgressCallback | None,
    root: Path,
) -> str:
    # The database lock also covers the scheduler and CLI running in other processes.
    try:
        with live_http_client(config.pipeline.crawler) as http:
            return run_collection(engine, config, http, root=root, on_progress=on_progress)
    except LockBusy:
        raise PermissionError("Lượt thu thập định kỳ đang chạy. Vui lòng chờ hoàn tất.") from None


def collection_blocker(config: Configuration, root: Path = Path("config")) -> str | None:
    if config.sources.review_status != "approved":
        return "Danh sách nguồn chưa được rà soát và duyệt."
    if not any(source.enabled for source in config.sources.sources):
        return "Chưa có nguồn được bật để thu thập."
    return None


def run_dashboard_collection(
    engine: Engine,
    config: Configuration,
    on_progress: ProgressCallback | None = None,
    root: Path = Path("config"),
) -> str:
    lock = collection_lock(engine.url.render_as_string(hide_password=False))
    if not lock.acquire(blocking=False):
        raise PermissionError("Đang có lượt thu thập khác. Vui lòng chờ hoàn tất.")
    try:
        reason = collection_blocker(config, root)
        if reason:
            raise PermissionError(reason)
        return live_collection(engine, config, on_progress, root)
    finally:
        lock.release()


def processing_blocker(config: Configuration, root: Path = Path("config")) -> str | None:
    if os.getenv("LLM_PROVIDER") != "openai":
        return "Cần LLM_PROVIDER=openai để trích xuất và kiểm chứng thật."
    required = (
        "OPENAI_API_KEY",
        "OPENAI_MODEL",
        "OPENAI_INPUT_USD_PER_MILLION",
        "OPENAI_OUTPUT_USD_PER_MILLION",
    )
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        return "Thiếu cấu hình AI thật: " + ", ".join(missing) + "."
    if os.getenv("EMBEDDING_PROVIDER") != "bge_m3" or not os.getenv("BGE_M3_URL"):
        return "Cần EMBEDDING_PROVIDER=bge_m3 và BGE_M3_URL cho embedding thật."
    try:
        live_clients()
    except ValueError:
        return "Cấu hình AI không hợp lệ. Kiểm tra model, đơn giá dương và endpoint đã duyệt."
    return None


def run_dashboard_processing(
    engine: Engine, config: Configuration, root: Path = Path("config")
) -> str:
    lock = collection_lock(engine.url.render_as_string(hide_password=False))
    if not lock.acquire(blocking=False):
        raise PermissionError("Đang có lượt thu thập hoặc xử lý khác. Vui lòng chờ hoàn tất.")
    try:
        reason = processing_blocker(config, root)
        if reason:
            raise PermissionError(reason)
        return run_processing(engine, config, root)
    finally:
        lock.release()


def render_workflow_controls(engine: Engine, config: Configuration) -> None:
    st.caption(
        "Thu thập nguồn đã duyệt → gộp tin và kiểm chứng AI → publish gate → Excel. "
        "Báo cáo dùng kỳ đã xuất bản của từng scope. Email tải xuống là bản xem trước."
    )
    workflow_reason = collection_blocker(config) or processing_blocker(config)
    busy = collection_lock(engine.url.render_as_string(hide_password=False)).locked()
    if st.button(
        "Chạy toàn bộ luồng E2E",
        key="start_workflow",
        type="primary",
        disabled=bool(workflow_reason) or busy,
    ):
        st.session_state.pop("collection_run_id", None)
        st.session_state.pop("processing_run_id", None)
        with st.status("1/3 · Kiểm tra BGE-M3 và thu thập nguồn", expanded=True) as status:
            progress = st.progress(0.0, text="Đang kiểm tra kết nối BGE-M3")

            def workflow_progress(event: CollectionProgress) -> None:
                progress.progress(
                    event.completed / event.total if event.total else 1.0,
                    text=f"Thu thập: {event.completed}/{event.total} nguồn đã duyệt",
                )

            def stage_complete(stage: str, run_id: str) -> None:
                if stage == "collected":
                    st.session_state["collection_run_id"] = run_id
                    status.write("Đã lưu lượt thu thập. Bắt đầu xử lý AI thật.")
                    status.update(label="2/3 · Đang xử lý và kiểm chứng AI")
                else:
                    st.session_state["processing_run_id"] = run_id
                    status.update(label="3/3 · Đang kiểm tra dữ liệu báo cáo")

            try:
                result = run_dashboard_workflow(engine, config, workflow_progress, stage_complete)
            except PermissionError as exc:
                status.update(label="Chưa thể chạy E2E", state="error")
                st.error(str(exc))
            except Exception:
                logger.exception("Dashboard workflow failed")
                status.update(label="Luồng E2E chưa hoàn tất", state="error")
                st.error(
                    "Lượt chạy gặp lỗi. Dữ liệu đã thu vẫn được giữ; có thể chạy riêng bước AI "
                    "sau khi kiểm tra nhật ký máy chủ."
                )
            else:
                status.update(label="Đã hoàn tất luồng E2E", state="complete")
                if result.report is None:
                    st.warning("Chưa có kỳ đạt publish gate để tải Excel.")
                elif result.processing_id not in result.report.periods.values():
                    st.warning(
                        "Lượt mới chưa qua publish gate. Báo cáo tiếp tục dùng kỳ đã xuất bản."
                    )
                else:
                    st.success(
                        "Báo cáo đã cập nhật cho scope qua publish gate. Xem kết quả bên dưới."
                    )
    if workflow_reason:
        st.warning(workflow_reason)
    elif busy:
        st.info("Đang có lượt thu thập hoặc xử lý khác. Thử lại sau khi lượt đó kết thúc.")
    st.caption(
        f"Hạn mức mỗi lượt: {config.pipeline.llm.max_calls_per_run} lần gọi AI, "
        f"tối đa {config.pipeline.llm.max_cost_usd_per_run:g} USD. "
        "Giữ trang mở khi đang chạy. Có thể tiếp tục từng bước ở các trang riêng."
    )


def render_embedding_setup(config: Configuration) -> None:
    with st.expander("BGE-M3 là gì? Kết nối bộ gộp tin", expanded=False):
        st.write(
            "BGE-M3 giúp nhận ra các bài có nội dung tương tự để gộp thành một tin. "
            "OpenAI thực hiện phần trích xuất và kiểm chứng tóm tắt. "
            "BGE-M3 chạy trên máy hoặc máy chủ riêng theo thiết kế dự án."
        )
        st.caption(
            "Có sẵn cấu hình Docker chạy CPU, không cần chiếm VRAM. Lần đầu tải model "
            "và image cần vài GB dung lượng, thời gian tùy mạng. Tốc độ chưa được đo trên máy này."
        )
        st.code(
            "docker compose -f compose.embedding.yml up -d\n"
            "docker compose -f compose.embedding.yml logs -f bge-m3",
            language="bat",
        )
        st.caption("Với dashboard chạy bằng run.cmd, đặt trong .env rồi khởi động lại dashboard:")
        st.code("EMBEDDING_PROVIDER=bge_m3\nBGE_M3_URL=http://127.0.0.1:8080", language="dotenv")
        if st.button(
            "Kiểm tra kết nối BGE-M3",
            key="check_embedding",
            disabled=not bool(os.getenv("BGE_M3_URL")),
        ):
            try:
                with st.spinner("Đang kiểm tra dịch vụ gộp tin"):
                    checked = check_connection(config)
            except Exception:
                logger.exception("Embedding connection check failed")
                st.error("BGE-M3 chưa sẵn sàng. Kiểm tra endpoint và nhật ký dịch vụ.")
            else:
                st.success(f"BGE-M3 đã kết nối, trả {checked['dimensions']} chiều.")


def render_collection_controls(engine: Engine, config: Configuration) -> None:
    st.caption(
        "Thu thập thật từ các nguồn đang bật, không dùng dữ liệu mẫu. "
        "Danh sách bài đã lấy hiện bên dưới; tóm tắt được xuất bản sau xử lý AI và publish gate."
    )
    reason = collection_blocker(config)
    busy = collection_lock(engine.url.render_as_string(hide_password=False)).locked()
    clicked = st.button("Chạy thu thập thật", key="start_collection", disabled=bool(reason) or busy)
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
                run_id = run_dashboard_collection(engine, config, update)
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
            if run is not None and not run.fixture:
                started = display_time(run.started_at, config.pipeline.timezone)
                st.success(f"Đã hoàn tất lượt thu thập lúc {started} (giờ Việt Nam).")
                if run.status == "held":
                    st.warning("Kỳ chưa đạt publish gate. Dashboard giữ kỳ đã đạt trước đó.")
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
                st.info("Bài đã lưu. Chạy xử lý AI để tạo tóm tắt và kiểm tra publish gate.")


def render_filter_controls(engine: Engine, config: Configuration) -> None:
    st.caption(
        "Đối chiếu nội dung đã lưu với scope và tín hiệu thị trường, không cần gọi mạng. "
        "Bài gốc được giữ để rà soát. Ứng viên vẫn cần AI kiểm chứng trước khi xuất bản."
    )
    lock = collection_lock(engine.url.render_as_string(hide_password=False))
    if st.button("Lọc lại dữ liệu đã cào", key="filter_collected", disabled=lock.locked()):
        if not lock.acquire(blocking=False):
            st.info("Đang có lượt thu thập hoặc xử lý khác. Vui lòng chờ hoàn tất.")
            return
        try:
            with st.spinner("Đang lọc dữ liệu đã lưu"):
                result = run_filtering(engine, config)
        except Exception:
            logger.exception("Offline document filtering failed")
            st.error("Chưa lọc được dữ liệu. Kiểm tra cấu hình và kết nối DB.")
        else:
            counts = result["counts"]
            st.success(
                f"Đã lọc {result['total']} bài: {counts.get('candidate', 0)} ứng viên, "
                f"{counts.get('review', 0)} cần rà soát, "
                f"{counts.get('excluded', 0)} ngoài luồng xử lý."
            )
        finally:
            lock.release()


def render_processing_controls(engine: Engine, config: Configuration) -> None:
    reason = processing_blocker(config)
    busy = collection_lock(engine.url.render_as_string(hide_password=False)).locked()
    if st.button(
        "Xử lý AI thật và kiểm tra publish gate",
        key="start_processing",
        disabled=bool(reason) or busy,
    ):
        try:
            with st.spinner("Đang gộp tin, trích xuất và kiểm chứng với bài gốc"):
                run_id = run_dashboard_processing(engine, config)
        except PermissionError as exc:
            st.error(str(exc))
        except Exception:
            logger.exception("Dashboard processing failed")
            st.error("Xử lý AI gặp lỗi. Kiểm tra nhật ký máy chủ rồi thử lại.")
        else:
            st.session_state["processing_run_id"] = run_id
    if reason:
        st.warning(reason)
    previous = st.session_state.get("processing_run_id")
    if previous:
        with Session(engine) as session:
            processed = session.get(CrawlRun, previous)
            if processed is not None and not processed.fixture:
                publication = processed.metrics.get("publication", {})
                count = sum(bool(value) for value in publication.values())
                label = period_label(processed.started_at, config.pipeline.timezone)
                st.success(f"Đã xử lý xong {label} (giờ Việt Nam).")
                if count:
                    st.info(f"{count}/{len(publication)} scope được xuất bản. Xem trang Báo cáo.")
                else:
                    st.warning("Kỳ xử lý chưa đạt publish gate. Báo cáo giữ kỳ đã đạt trước đó.")
