"""Render verified chat visuals and their accessible data tables."""

import csv
import io
import re
from collections import Counter
from collections.abc import Sequence
from datetime import date
from html import escape
from typing import Any

import altair as alt
import streamlit as st

from bc02.chat.visuals import VisualSpec, reformat_visual, visual_view, visual_views
from bc02.config import ChatVisualSettings
from bc02.dashboard.charts import (
    bar_chart_spec,
    series_colors,
    timeline_chart,
    trend_chart_spec,
    trend_rows,
    week_columns_chart,
)
from bc02.dashboard.theme import design_color
from bc02.pipeline.trends import week_range

VIEW_LABELS = {
    "table": "Bảng",
    "bar": "Cột",
    "line": "Đường",
    "timeline": "Dòng thời gian",
    "diagram": "Sơ đồ",
}
COLUMNS = {
    "entity": "Thực thể",
    "country": "Quốc gia",
    "stage": "Mốc",
    "label": "Nhóm",
    "date": "Ngày đăng",
    "period": "Kỳ báo cáo",
    "week": "Kỳ báo cáo",
    "as_of": "Áp dụng",
    "value": "Giá trị",
    "unit": "Đơn vị",
    "kind_label": "Loại số liệu",
    "title": "Tiêu đề",
    "summary": "Tóm tắt",
    "text": "Nội dung",
    "source_number": "Nguồn",
}
FLOW_DIRECTIVES = re.compile(r"\b(?:click|href|javascript|https?|init)\b", re.IGNORECASE)


def chart_for(spec: VisualSpec) -> alt.LayerChart | None:
    weekly = spec.kind == "line_weekly" or spec.original_kind == "line_weekly"
    if weekly and spec.kind in {"line_weekly", "bar_category"}:
        name = spec.series or "Số tin"
        rows = trend_rows({name: {row["week"]: row["value"] for row in spec.rows}})
        if not rows:
            return None
        # Audit 24/11/2026: weekly counts as horizontal bars cut the week labels and dropped
        # weeks without a snapshot, so the column view keeps dated columns and empty slots.
        if spec.kind == "bar_category":
            return week_columns_chart(rows)
        return trend_chart_spec(rows, [name], show_legend=False)
    if spec.kind == "timeline":
        milestones: list[dict[str, str]] = []
        for order, row in enumerate(spec.rows):
            if row.get("date"):
                # Keep tooltip strings literal in the frontend, including source titles with tags.
                title = str(row["label"]).replace("<", "‹").replace(">", "›")
                short = title if len(title) <= 18 else title[:17].rstrip() + "…"
                milestones.append(
                    {
                        "date": row["date"],
                        "order": str(order),
                        "label": short,
                        "title": title,
                        "period": row.get("period", ""),
                    }
                )
        return timeline_chart(milestones) if milestones else None
    if spec.kind not in {"bar_category", "value_bar", "before_after"}:
        return None
    points = []
    for row in spec.rows:
        value = row.get("amount", row.get("value"))
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        label = row.get("label", "")
        if row.get("stage"):
            label = f"{row['stage']} · {row['period'][:5]}"
        elif row.get("amount") is not None and row.get("period"):
            label = f"{label} · {row['period']}"
        points.append((label, value, row.get("source_number")))
    duplicate = Counter(label for label, _, _ in points)
    counts = {
        (f"{label} · {index + 1} [{number}]" if duplicate[label] > 1 else label): value
        for index, (label, value, number) in enumerate(points)
    }
    measure = f"{spec.series} ({spec.unit})" if spec.unit and spec.unit != "tin" else spec.series
    return (
        bar_chart_spec(counts, measure, ordered=True, category=spec.x or "Nhóm", show_axis=True)
        if counts
        else None
    )


def _flow_label(row: dict[str, Any], limit: int) -> str:
    """Use only the structured source role, a hostname and a validated publication date."""
    role = re.sub(r"[^\w .-]", " ", str(row.get("role", "Nguồn")))
    host = str(row.get("host", ""))
    if not re.fullmatch(r"[A-Za-z0-9.-]+", host):
        host = ""
    source = " · ".join(filter(None, (" ".join(role.split()), host)))
    source = FLOW_DIRECTIVES.sub("", source).strip(" .·-") or "Nguồn"
    date_label = date.fromisoformat(row["date"]).strftime("%d/%m/%Y")
    limit -= len(date_label) + len(" · ")
    short = source if len(source) <= limit else source[: limit - 1].rstrip() + "…"
    return f"{short} · {date_label}"


def source_flow_spec(
    rows: Sequence[dict[str, Any]], settings: ChatVisualSettings, *, dot: bool = False
) -> tuple[str, str]:
    labels = [_flow_label(row, settings.max_label_chars) for row in rows[: settings.max_flow_nodes]]
    alt_text = "Thứ tự nguồn theo ngày đăng. " + ". ".join(labels)
    dark = getattr(getattr(st.context, "theme", None), "type", None) == "dark"
    ink = design_color("dark-text" if dark else "text")
    line = series_colors()[0]
    if dot:
        nodes = [f'  n{i} [label="{label}"]' for i, label in enumerate(labels)]
        edges = [f"  n{i - 1} -> n{i}" for i in range(1, len(labels))]
        return "\n".join(
            [
                "digraph {",
                '  rankdir=LR; bgcolor="transparent"',
                f'  node [shape=box style=rounded fontname="Inter" '
                f'color="{line}" fontcolor="{ink}"]',
                f'  edge [color="{line}"]',
                *nodes,
                *edges,
                "}",
            ]
        ), alt_text
    nodes = [f'  n{i}["{label}"]' for i, label in enumerate(labels)]
    edges = [f"  n{i - 1} --> n{i}" for i in range(1, len(labels))]
    members = ",".join(f"n{i}" for i in range(len(labels)))
    theme = (
        [
            f"  classDef source stroke:{line},color:{ink}",
            f"  class {members} source",
            f"  linkStyle default stroke:{line}",
        ]
        if labels
        else []
    )
    return "\n".join(["flowchart LR", *nodes, *edges, *theme]), alt_text


def source_flow(spec: VisualSpec, settings: ChatVisualSettings) -> None:
    mermaid = getattr(st, "mermaid_chart", None)
    body, alt_text = source_flow_spec(spec.rows, settings, dot=mermaid is None)
    if mermaid is not None:
        mermaid(body, width="stretch", alt=alt_text)
        st.html('<p class="chat-visual-note chat-visual-scroll">Cuộn ngang để xem sơ đồ.</p>')
    else:
        st.graphviz_chart(body, width="stretch")
        st.text(alt_text)


def table_for(spec: VisualSpec) -> tuple[list[str], list[list[str]]]:
    keys = [key for key in COLUMNS if any(row.get(key) not in {None, ""} for row in spec.rows)]
    if "period" in keys and "week" in keys:
        keys.remove("week")
    if "entity" in keys and "label" in keys:
        keys.remove("label")
    if "week" in keys and "label" in keys:
        keys.remove("label")
    labels = {"source_flow": "Nguồn quan sát", "timeline": "Mốc"}
    label_column = labels.get(spec.original_kind or spec.kind, spec.x or COLUMNS["label"])
    headers = [label_column if key == "label" else COLUMNS[key] for key in keys]
    cells = []
    for row in spec.rows:
        line = []
        for key in keys:
            value = row.get(key)
            if key == "week" and isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", value):
                value = week_range(value)
            elif key == "source_number" and value:
                value = f"[{value}]"
            elif key == "value" and value is None and row.get("week"):
                value = "Chưa có snapshot"
            line.append("" if value is None else str(value))
        cells.append(line)
    return headers, cells


def _table_html(title: str, headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    heading = "".join(f'<th scope="col">{escape(value)}</th>' for value in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{escape(value)}</td>" for value in row) + "</tr>" for row in rows
    )
    return (
        '<div class="chat-visual-table" tabindex="0"><table>'
        f"<caption>{escape(title)}</caption><thead><tr>{heading}</tr></thead>"
        f"<tbody>{body}</tbody></table></div>"
    )


def visual_csv(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> bytes:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(headers)
    for row in rows:
        # Guard values that spreadsheet applications could evaluate as formulas.
        writer.writerow(
            [f"'{cell}" if cell.lstrip().startswith(("=", "+", "-", "@")) else cell for cell in row]
        )
    return buffer.getvalue().encode("utf-8-sig")


@st.fragment
def render_visual(
    spec: VisualSpec, sources: Sequence[dict[str, Any]], key: str, settings: ChatVisualSettings
) -> None:
    # A fragment: switching Đường, Cột or Bảng reruns this card only, not the whole chat page
    # (about 15 s on the 24/11/2026 audit).
    with st.container(key=key, border=True):
        st.html(
            '<div class="chat-visual-title" role="heading" aria-level="3">'
            f"{escape(spec.title)}</div>"
        )
        view = visual_view(spec)
        views = visual_views(spec)
        if len(views) > 1:
            view = (
                st.segmented_control(
                    "Xem dạng",
                    views,
                    default=view,
                    format_func=lambda option: VIEW_LABELS[option],
                    key=f"{key}-mode",
                )
                or view
            )
        shown = reformat_visual(spec, view)
        if shown.kind == "source_flow":
            source_flow(shown, settings)
        elif (chart := chart_for(shown)) is not None:
            alt_text = " · ".join(filter(None, (shown.title, shown.unit)))
            st.altair_chart(chart, width="stretch", theme=None, alt=alt_text)
        if numbers := [n for n in spec.source_numbers if any(n == entry["n"] for entry in sources)]:
            st.caption("Nguồn: " + " ".join(f"[{n}]" for n in numbers))
        for note in spec.notes:
            st.html(f'<p class="chat-visual-note">{escape(note)}</p>')
        if not spec.rows:
            if not spec.notes:
                st.caption("Chưa có số liệu phù hợp để hiển thị.")
            return
        headers, rows = table_for(spec)
        with st.expander("Bảng số liệu của hình", expanded=shown.kind == "table"):
            st.html(_table_html(spec.title, headers, rows))
            st.download_button(
                "Tải bảng CSV",
                lambda: visual_csv(headers, rows),
                file_name="bc02-so-lieu.csv",
                mime="text/csv",
                key=f"{key}-csv",
                on_click="ignore",
            )
