"""Export the 28-slide BC02 Market Trends deck to an editable Google Slides file.

Generates chunked gslides CLI batch JSON files with native editable shapes,
connectors, tables, vector bar/grouped-bar charts, Speaker Notes, and local
image upload commands, validates layout/purity constraints, executes via gslides,
and exports rendered PNG thumbnails for visual inspection.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from html import unescape
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from typing import Any

from PIL import Image

from build_presentation import MD_PATH, SHORT_TAKEAWAYS, SlideMeta, parse_markdown_deck

ROOT = Path(__file__).resolve().parent
FONT_FAMILY = "Roboto"
CANVAS_W = 720.0
CANVAS_H = 405.0
SAFE_X = 22.0
SAFE_W = 676.0
CONTENT_TOP = 66.0
CONTENT_BOTTOM = 384.0

PURE_TECH_SLIDES = {4, 5, 6, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 26}

FORBIDDEN_LIVE_COUNTS = [
    "18.584",
    "3.811",
    "406",
    "4d749cac",
    "1.149",
    "60,21",
    "70 nguồn",
    "843",
    "0,855",
]

FORBIDDEN_CODE_NAMES = [
    "raw_documents",
    "crawl_urls",
    "StoryDomain",
    "enrichment_runs",
    "scoped_content",
    "myriad_unit",
    "evidence_map",
    "LANGUAGE_REMINDER",
    "relevance_or_post_type",
    "facts-v1",
    "sections-v2",
    "chat-v23",
    "highlights",
    "contradictions",
]

FORBIDDEN_META_PHRASES = [
    "Mẹo Trình chiếu",
    "Nhấn phím",
    "Phím tắt",
    "bấm [N]",
]

VARIANTS: dict[str, dict[str, str]] = {
    "rule": {"fill": "#F0FDFA", "stroke": "#0D9488", "title": "#115E59", "text": "#1E3A3A", "badge": "#0F766E"},
    "ai": {"fill": "#EFF6FF", "stroke": "#2563EB", "title": "#1E3A8A", "text": "#1E3A5F", "badge": "#1D4ED8"},
    "decision": {"fill": "#FFFBEB", "stroke": "#D97706", "title": "#92400E", "text": "#573B12", "badge": "#D97706"},
    "stop": {"fill": "#FFF1F2", "stroke": "#E11D48", "title": "#9F1239", "text": "#5E2334", "badge": "#BE123C"},
    "pass": {"fill": "#ECFDF5", "stroke": "#16A34A", "title": "#166534", "text": "#1E4630", "badge": "#15803D"},
    "store": {"fill": "#F1F5F9", "stroke": "#64748B", "title": "#0F172A", "text": "#334155", "badge": "#475569"},
    "neutral": {"fill": "#FFFFFF", "stroke": "#CBD5E1", "title": "#0F172A", "text": "#334155", "badge": "#64748B"},
}

EDGE_COLORS = {
    "ink": "#475569",
    "blue": "#2563EB",
    "teal": "#0D9488",
    "gold": "#D97706",
    "stop": "#E11D48",
    "pass": "#16A34A",
    "slate": "#64748B",
}


@dataclass
class ImagePlacement:
    slide_key: str
    slide_num: int
    rel_path: str
    x: float
    y: float
    width: float
    height: float


def clean_markdown_text(text: str) -> str:
    """Convert inline markdown and HTML entities to clean plain text."""
    out = unescape(text)
    out = re.sub(r"<br\s*/?>", "\n", out)
    out = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", out)
    out = out.replace("`", "")
    out = re.sub(r"\*\*((?:[^*]|\*(?!\*))+?)\*\*", r"\1", out)
    out = re.sub(r"\*([^*]+?)\*", r"\1", out)
    out = re.sub(r"\$([^$\n]{1,40})\$", lambda m: m.group(1).replace("{,}", ","), out)
    return out.strip()


def fit_image_box(rel_path: str, box_x: float, box_y: float, box_w: float, box_h: float) -> tuple[float, float, float, float]:
    """Compute centered aspect-preserving target rectangle for a local PNG."""
    abs_path = ROOT / rel_path
    with Image.open(abs_path) as im:
        iw, ih = im.size
    ratio = iw / ih
    if box_w / box_h >= ratio:
        target_h = box_h
        target_w = round(target_h * ratio, 2)
    else:
        target_w = box_w
        target_h = round(target_w / ratio, 2)
    tx = round(box_x + (box_w - target_w) / 2.0, 2)
    ty = round(box_y + (box_h - target_h) / 2.0, 2)
    return tx, ty, round(target_w, 2), round(target_h, 2)


class SlideOpsBuilder:
    """Collect batch operations and image placements for the 28-slide deck."""

    def __init__(self) -> None:
        self.per_slide_ops: dict[int, list[dict[str, Any]]] = {n: [] for n in range(1, 29)}
        self.images: list[ImagePlacement] = []
        self._table_seq = 0
        self.slide_keys: dict[int, str] = {1: "p"}
        for n in range(2, 29):
            self.slide_keys[n] = f"SLIDE_{n}"

    def next_table_id(self, slide_num: int) -> str:
        self._table_seq += 1
        return f"TBL_S{slide_num}_{self._table_seq}"

    def add(self, slide_num: int, op: dict[str, Any]) -> None:
        self.per_slide_ops[slide_num].append(op)

    def textbox(
        self,
        slide_num: int,
        text: str,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        font_size: float = 9.0,
        color: str = "#0F172A",
        bold: bool = False,
        italic: bool = False,
        alignment: str = "left",
        content_alignment: str = "TOP",
        background_color: str | None = None,
        alpha: float | None = None,
        line_spacing: int | None = None,
    ) -> None:
        op: dict[str, Any] = {
            "op": "add-textbox",
            "slide": self.slide_keys[slide_num],
            "text": text,
            "x": round(x, 2),
            "y": round(y, 2),
            "width": round(w, 2),
            "height": round(h, 2),
            "font_size": font_size,
            "color": color,
            "font_family": FONT_FAMILY,
            "bold": bold,
            "italic": italic,
            "alignment": alignment,
            "content_alignment": content_alignment,
        }
        if background_color and background_color.lower() != "transparent":
            op["background_color"] = background_color
        if alpha is not None:
            op["alpha"] = alpha
        if line_spacing is not None:
            op["line_spacing"] = line_spacing
        self.add(slide_num, op)

    def shape(
        self,
        slide_num: int,
        shape_type: str,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        background_color: str,
        alpha: float | None = None,
    ) -> None:
        op: dict[str, Any] = {
            "op": "add-shape",
            "slide": self.slide_keys[slide_num],
            "shape_type": shape_type,
            "x": round(x, 2),
            "y": round(y, 2),
            "width": round(w, 2),
            "height": round(h, 2),
            "background_color": background_color,
        }
        if alpha is not None:
            op["alpha"] = alpha
        self.add(slide_num, op)

    def bordered_box(
        self,
        slide_num: int,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        fill: str,
        stroke: str,
        border: float = 1.0,
        rounded: bool = True,
    ) -> None:
        stype = "ROUND_RECTANGLE" if rounded else "RECTANGLE"
        self.shape(slide_num, stype, x, y, w, h, background_color=stroke)
        if w > 2 * border and h > 2 * border:
            self.shape(
                slide_num,
                stype,
                x + border,
                y + border,
                w - 2 * border,
                h - 2 * border,
                background_color=fill,
            )

    def card_panel(
        self,
        slide_num: int,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        *,
        tag: str = "",
        tag_variant: str = "neutral",
        bg: str = "#FFFFFF",
        stroke: str = "#CBD5E1",
        header_h: float = 20.0,
    ) -> float:
        """Draw a card container with optional header bar and return body start y."""
        self.bordered_box(slide_num, x, y, w, h, fill=bg, stroke=stroke, border=1.0, rounded=True)
        if title:
            if w < 190.0 and tag:
                v = VARIANTS[tag_variant]
                tag_w = min(w - 12.0, max(40.0, len(tag) * 3.9 + 12.0))
                self.bordered_box(
                    slide_num,
                    x + 6.0,
                    y + 4.0,
                    tag_w,
                    11.5,
                    fill=v["fill"],
                    stroke=v["stroke"],
                    border=0.75,
                    rounded=True,
                )
                self.textbox(
                    slide_num,
                    tag,
                    x + 6.0,
                    y + 4.0,
                    tag_w,
                    11.5,
                    font_size=5.8,
                    bold=True,
                    color=v["title"],
                    alignment="center",
                    content_alignment="MIDDLE",
                )
                self.textbox(
                    slide_num,
                    title,
                    x + 6.0,
                    y + 17.0,
                    w - 12.0,
                    15.0,
                    font_size=7.9,
                    bold=True,
                    color="#0F172A",
                    content_alignment="MIDDLE",
                )
                self.shape(slide_num, "RECTANGLE", x + 5.0, y + 32.5, w - 10.0, 0.8, background_color="#E2E8F0")
                return y + 34.5

            tag_w = max(44.0, min(96.0, len(tag) * 4.1 + 14.0)) if tag else 0.0
            title_w = w - 12.0 - (tag_w + 4.0 if tag else 0.0)
            self.textbox(
                slide_num,
                title,
                x + 6.0,
                y + 2.5,
                title_w,
                header_h - 3.0,
                font_size=8.3,
                bold=True,
                color="#0F172A",
                content_alignment="MIDDLE",
            )
            if tag:
                v = VARIANTS[tag_variant]
                self.bordered_box(
                    slide_num,
                    x + w - tag_w - 6.0,
                    y + 4.0,
                    tag_w,
                    12.5,
                    fill=v["fill"],
                    stroke=v["stroke"],
                    border=0.75,
                    rounded=True,
                )
                self.textbox(
                    slide_num,
                    tag,
                    x + w - tag_w - 6.0,
                    y + 4.0,
                    tag_w,
                    12.5,
                    font_size=6.3,
                    bold=True,
                    color=v["title"],
                    alignment="center",
                    content_alignment="MIDDLE",
                )
            self.shape(slide_num, "RECTANGLE", x + 5.0, y + header_h, w - 10.0, 0.8, background_color="#E2E8F0")
            return y + header_h + 2.0
        return y + 4.0

    def flow_node(
        self,
        slide_num: int,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        body: str = "",
        *,
        variant: str = "neutral",
        badge: str = "",
        title_size: float = 7.5,
        body_size: float = 6.5,
        align: str = "center",
    ) -> None:
        v = VARIANTS[variant]
        self.bordered_box(slide_num, x, y, w, h, fill=v["fill"], stroke=v["stroke"], border=1.1, rounded=True)

        # Tall vertical pillar cards (Slides 26 & 28)
        if h >= 140.0 and body:
            top_y = y + 5.0
            if badge:
                bw = min(w - 12.0, max(42.0, len(badge) * 4.0 + 12.0))
                self.shape(slide_num, "ROUND_RECTANGLE", x + 6.0, top_y, bw, 12.0, background_color=v["badge"])
                self.textbox(
                    slide_num,
                    badge,
                    x + 6.0,
                    top_y,
                    bw,
                    12.0,
                    font_size=6.0,
                    bold=True,
                    color="#FFFFFF",
                    alignment="center",
                    content_alignment="MIDDLE",
                )
                top_y += 14.0
            self.textbox(
                slide_num,
                title,
                x + 6.0,
                top_y,
                w - 12.0,
                24.0,
                font_size=max(title_size, 7.8),
                bold=True,
                color=v["title"],
                alignment="left",
                content_alignment="TOP",
                line_spacing=108,
            )
            div_y = top_y + 24.5
            self.shape(slide_num, "RECTANGLE", x + 6.0, div_y, w - 12.0, 0.75, background_color=v["stroke"])
            self.textbox(
                slide_num,
                body,
                x + 6.0,
                div_y + 3.0,
                w - 12.0,
                max(16.0, y + h - div_y - 6.0),
                font_size=body_size,
                bold=False,
                color=v["text"],
                alignment="left",
                content_alignment="TOP",
                line_spacing=118,
            )
            return

        if not body:
            top_pad = 2.0
            if badge:
                bw = min(w - 8.0, max(34.0, len(badge) * 3.8 + 10.0))
                bx = x + w - bw - 4.0 if align == "left" else x + (w - bw) / 2.0
                self.shape(slide_num, "ROUND_RECTANGLE", bx, y + 3.0, bw, 10.0, background_color=v["badge"])
                self.textbox(slide_num, badge, bx, y + 3.0, bw, 10.0, font_size=5.8, bold=True, color="#FFFFFF", alignment="center", content_alignment="MIDDLE")
                if align == "center":
                    top_pad = 13.0
            self.textbox(
                slide_num,
                title,
                x + 4.0,
                y + top_pad,
                w - 8.0,
                max(12.0, h - top_pad - 2.0),
                font_size=title_size,
                bold=True,
                color=v["title"],
                alignment=align,
                content_alignment="MIDDLE",
                line_spacing=105,
            )
            return

        if badge and align == "center":
            bw = min(w - 8.0, max(34.0, len(badge) * 3.8 + 10.0))
            bx = x + (w - bw) / 2.0
            self.shape(slide_num, "ROUND_RECTANGLE", bx, y + 2.5, bw, 10.5, background_color=v["badge"])
            self.textbox(slide_num, badge, bx, y + 2.5, bw, 10.5, font_size=5.8, bold=True, color="#FFFFFF", alignment="center", content_alignment="MIDDLE")
            title_y = y + 13.0
            title_h = 16.0
            tw = w - 6.0
            body_y = y + 28.0
        elif badge and align == "left":
            bw = min(w - 8.0, max(34.0, len(badge) * 3.8 + 10.0))
            bx = x + w - bw - 4.0
            self.shape(slide_num, "ROUND_RECTANGLE", bx, y + 3.0, bw, 11.0, background_color=v["badge"])
            self.textbox(slide_num, badge, bx, y + 3.0, bw, 11.0, font_size=5.8, bold=True, color="#FFFFFF", alignment="center", content_alignment="MIDDLE")
            title_y = y + 1.5
            title_h = 17.0
            tw = max(30.0, w - bw - 10.0)
            body_y = y + 18.0
        else:
            title_y = y + 2.0
            title_h = 17.0
            tw = w - 6.0
            body_y = y + 18.5

        self.textbox(
            slide_num,
            title,
            x + 4.0 if align == "left" else x + 3.0,
            title_y,
            tw - (1.0 if align == "left" else 0.0),
            title_h,
            font_size=title_size,
            bold=True,
            color=v["title"],
            alignment=align,
            content_alignment="MIDDLE",
        )
        self.textbox(
            slide_num,
            body,
            x + 4.0 if align == "left" else x + 3.0,
            body_y,
            w - (8.0 if align == "left" else 6.0),
            max(14.0, y + h - body_y - 2.0),
            font_size=body_size,
            bold=False,
            color=v["text"],
            alignment=align,
            content_alignment="TOP",
            line_spacing=106,
        )

    def arrow(
        self,
        slide_num: int,
        points: list[tuple[float, float]],
        *,
        color_key: str = "ink",
        dashed: bool = False,
        label: str = "",
        label_pos: tuple[float, float] | None = None,
        weight: float = 1.3,
    ) -> None:
        """Emit orthogonal horizontal/vertical STRAIGHT line segments with terminal arrowhead."""
        color = EDGE_COLORS[color_key]
        dash = "DASH" if dashed else "SOLID"
        slide_key = self.slide_keys[slide_num]
        last_idx = len(points) - 2
        for idx in range(len(points) - 1):
            x1, y1 = points[idx]
            x2, y2 = points[idx + 1]
            dx = x2 - x1
            dy = y2 - y1
            is_last = idx == last_idx
            start_arrow = "NONE"
            end_arrow = "NONE"
            if abs(dx) >= abs(dy):
                lx = min(x1, x2)
                ly = y1
                lw = max(0.05, abs(dx))
                lh = 0.05
                if is_last:
                    if dx >= 0:
                        end_arrow = "FILL_ARROW"
                    else:
                        start_arrow = "FILL_ARROW"
            else:
                lx = x1
                ly = min(y1, y2)
                lw = 0.05
                lh = max(0.05, abs(dy))
                if is_last:
                    if dy >= 0:
                        end_arrow = "FILL_ARROW"
                    else:
                        start_arrow = "FILL_ARROW"
            self.add(
                slide_num,
                {
                    "op": "add-line",
                    "slide": slide_key,
                    "line_category": "STRAIGHT",
                    "x": round(lx, 2),
                    "y": round(ly, 2),
                    "width": round(lw, 2),
                    "height": round(lh, 2),
                    "start_arrow": start_arrow,
                    "end_arrow": end_arrow,
                    "line_weight": weight,
                    "color": color,
                    "dash_style": dash,
                },
            )
        if label:
            if label_pos is not None:
                cx, cy = label_pos
            else:
                mx = sum(p[0] for p in points) / len(points)
                my = sum(p[1] for p in points) / len(points)
                cx, cy = mx, my
            pw = max(24.0, len(label) * 4.2 + 8.0)
            ph = 11.0
            px = max(24.0, min(694.0 - pw, cx - pw / 2.0))
            py = max(68.0, min(380.0 - ph, cy - ph / 2.0))
            self.bordered_box(slide_num, px, py, pw, ph, fill="#FFFFFF", stroke=color, border=0.6, rounded=True)
            self.textbox(
                slide_num,
                label,
                px,
                py,
                pw,
                ph,
                font_size=6.0,
                bold=True,
                color=color,
                alignment="center",
                content_alignment="MIDDLE",
            )

    def styled_table(
        self,
        slide_num: int,
        x: float,
        y: float,
        w: float,
        h: float,
        headers: list[str],
        rows: list[list[str]],
        col_widths: list[float],
        *,
        header_size: float = 8.0,
        body_size: float = 7.5,
        bold_col0: bool = True,
    ) -> None:
        tid = self.next_table_id(slide_num)
        num_rows = 1 + len(rows)
        num_cols = len(headers)
        self.add(
            slide_num,
            {
                "op": "add-table",
                "slide": self.slide_keys[slide_num],
                "rows": num_rows,
                "cols": num_cols,
                "x": round(x, 2),
                "y": round(y, 2),
                "width": round(w, 2),
                "height": round(h, 2),
                "id": tid,
            },
        )
        for c_idx, cw in enumerate(col_widths):
            self.add(
                slide_num,
                {
                    "op": "updateTableColumnProperties",
                    "updateTableColumnProperties": {
                        "objectId": tid,
                        "columnIndices": [c_idx],
                        "tableColumnProperties": {
                            "columnWidth": {"magnitude": round(cw, 2), "unit": "PT"}
                        },
                        "fields": "columnWidth",
                    },
                },
            )
        for c_idx, h_text in enumerate(headers):
            self.add(
                slide_num,
                {
                    "op": "set-table-cell",
                    "table": tid,
                    "row": 0,
                    "col": c_idx,
                    "text": h_text or "-",
                    "color": "#FFFFFF",
                    "bold": True,
                    "font_size": header_size,
                    "font_family": FONT_FAMILY,
                    "background_color": "#1E3A8A",
                },
            )
        for r_idx, row in enumerate(rows, start=1):
            bg = "#FFFFFF" if r_idx % 2 == 1 else "#F8FAFC"
            for c_idx, val in enumerate(row):
                is_first = c_idx == 0 and bold_col0
                self.add(
                    slide_num,
                    {
                        "op": "set-table-cell",
                        "table": tid,
                        "row": r_idx,
                        "col": c_idx,
                        "text": val or "-",
                        "color": "#0F172A" if is_first else "#334155",
                        "bold": is_first,
                        "font_size": body_size,
                        "font_family": FONT_FAMILY,
                        "background_color": bg,
                    },
                )

    def bar_chart(
        self,
        slide_num: int,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        labels: list[str],
        bars: list[float],
        *,
        y_min: float,
        y_max: float,
        bar_label: str,
        bar_colors: list[str] | None = None,
        bars2: list[float] | None = None,
        bar2_label: str = "",
        bar2_color: str = "#D97706",
        bar1_color: str = "#1D4ED8",
        decimals: int = 1,
        suffix: str = "",
        bar_val_suffix: str | None = None,
        compact_decimals: bool = False,
        ref_line: tuple[float, str, str] | None = None,
        ref_x_frac: float = 0.02,
        ref_y_offset: float = 16.0,
        tag: str = "",
    ) -> None:
        """Render a crisp editable native bar or grouped-bar chart in Google Slides."""
        body_y = self.card_panel(slide_num, x, y, w, h, title, tag=tag, tag_variant="ai", header_h=19.0)
        val_suffix = suffix if bar_val_suffix is None else bar_val_suffix

        # Legend row
        legend_y = body_y + 1.0
        self.shape(slide_num, "RECTANGLE", x + 8.0, legend_y + 2.5, 9.0, 6.0, background_color=bar1_color)
        self.textbox(
            slide_num,
            bar_label,
            x + 19.0,
            legend_y,
            135.0,
            11.0,
            font_size=6.8,
            bold=True,
            color="#334155",
            content_alignment="MIDDLE",
        )
        if bars2 is not None and bar2_label:
            lx2 = x + 150.0
            self.shape(slide_num, "RECTANGLE", lx2, legend_y + 2.5, 9.0, 6.0, background_color=bar2_color)
            self.textbox(
                slide_num,
                bar2_label,
                lx2 + 11.0,
                legend_y,
                145.0,
                11.0,
                font_size=6.8,
                bold=True,
                color="#334155",
                content_alignment="MIDDLE",
            )

        plot_x = x + 44.0
        plot_r = x + w - 10.0
        plot_w = plot_r - plot_x
        plot_top = legend_y + 16.0
        plot_bottom = y + h - 24.0
        plot_h = plot_bottom - plot_top

        def val_to_y(v: float) -> float:
            ratio = (v - y_min) / (y_max - y_min)
            return plot_bottom - ratio * plot_h

        def fmt_axis(v: float) -> str:
            s = f"{v:.{decimals}f}".replace(".", ",")
            return f"{s}{suffix}"

        def fmt_bar(v: float) -> str:
            if compact_decimals:
                dec = 2 if abs(v) < 1.0 else 1
                s = f"{v:.{dec}f}".replace(".", ",")
            else:
                s = f"{v:.{decimals}f}".replace(".", ",")
            return f"{s}{val_suffix}"

        # Gridlines & Y ticks
        ticks = 4
        for idx in range(ticks + 1):
            tv = y_min + (y_max - y_min) * (idx / ticks)
            ty = val_to_y(tv)
            self.add(
                slide_num,
                {
                    "op": "add-line",
                    "slide": self.slide_keys[slide_num],
                    "line_category": "STRAIGHT",
                    "x": round(plot_x, 2),
                    "y": round(ty, 2),
                    "width": round(plot_w, 2),
                    "height": 0.05,
                    "line_weight": 0.6,
                    "color": "#E2E8F0",
                    "dash_style": "SOLID",
                },
            )
            self.textbox(
                slide_num,
                fmt_axis(tv),
                x + 2.0,
                ty - 5.5,
                40.0,
                11.0,
                font_size=6.1,
                color="#64748B",
                alignment="right",
                content_alignment="MIDDLE",
            )

        # Baseline (zero if inside range else y_min)
        base_val = 0.0 if (y_min <= 0.0 <= y_max) else y_min
        base_y = val_to_y(base_val)
        self.add(
            slide_num,
            {
                "op": "add-line",
                "slide": self.slide_keys[slide_num],
                "line_category": "STRAIGHT",
                "x": round(plot_x, 2),
                "y": round(base_y, 2),
                "width": round(plot_w, 2),
                "height": 0.05,
                "line_weight": 1.0,
                "color": "#64748B",
                "dash_style": "SOLID",
            },
        )

        # Optional reference threshold line
        if ref_line is not None:
            rv, rlabel, rcolor = ref_line
            ry = val_to_y(rv)
            self.add(
                slide_num,
                {
                    "op": "add-line",
                    "slide": self.slide_keys[slide_num],
                    "line_category": "STRAIGHT",
                    "x": round(plot_x, 2),
                    "y": round(ry, 2),
                    "width": round(plot_w, 2),
                    "height": 0.05,
                    "line_weight": 1.3,
                    "color": rcolor,
                    "dash_style": "DASH",
                },
            )
            lw = min(135.0, max(78.0, len(rlabel) * 4.0 + 10.0))
            lx = min(plot_r - lw - 2.0, plot_x + plot_w * ref_x_frac)
            ly = max(plot_top, ry - ref_y_offset)
            self.bordered_box(slide_num, lx, ly, lw, 12.0, fill="#ECFDF5", stroke=rcolor, border=0.7, rounded=True)
            self.textbox(
                slide_num,
                rlabel,
                lx,
                ly,
                lw,
                12.0,
                font_size=6.0,
                bold=True,
                color=rcolor,
                alignment="center",
                content_alignment="MIDDLE",
            )

        n = len(labels)
        step = plot_w / n
        for i, lbl in enumerate(labels):
            cx = plot_x + (i + 0.5) * step
            if bars2 is None:
                bw = min(30.0, max(10.0, step * 0.52))
                v1 = bars[i]
                c1 = bar_colors[i] if bar_colors else bar1_color
                y_val = val_to_y(v1)
                if v1 >= base_val:
                    by = y_val
                    bh = max(2.0, base_y - y_val)
                    lbl_y = max(plot_top - 10.0, by - 11.5)
                else:
                    by = base_y
                    bh = max(2.0, y_val - base_y)
                    lbl_y = min(plot_bottom - 10.0, by + bh + 1.0)
                self.shape(slide_num, "RECTANGLE", cx - bw / 2.0, by, bw, bh, background_color=c1)
                val_w = max(40.0, step * 0.98)
                self.textbox(
                    slide_num,
                    fmt_bar(v1),
                    cx - val_w / 2.0,
                    lbl_y,
                    val_w,
                    10.5,
                    font_size=5.8,
                    bold=True,
                    color="#0F172A",
                    alignment="center",
                    content_alignment="MIDDLE",
                )
            else:
                bw = min(17.0, max(7.5, step * 0.30))
                gap = max(2.0, bw * 0.16)
                v1 = bars[i]
                v2 = bars2[i]
                c1 = bar_colors[i] if bar_colors else bar1_color
                x1 = cx - bw - gap / 2.0
                x2 = cx + gap / 2.0

                y1 = val_to_y(v1)
                bh1 = max(2.0, base_y - y1)
                self.shape(slide_num, "RECTANGLE", x1, y1, bw, bh1, background_color=c1)

                y2 = val_to_y(v2)
                bh2 = max(2.0, base_y - y2)
                self.shape(slide_num, "RECTANGLE", x2, y2, bw, bh2, background_color=bar2_color)

                vw = max(36.0, bw + 20.0)
                ly1 = max(plot_top - 10.0, y1 - 11.0)
                ly2 = max(plot_top - 10.0, y2 - 11.0)
                if abs(ly1 - ly2) < 9.5:
                    if y1 <= y2:
                        ly1 = max(plot_top - 13.0, min(ly1, ly2) - 8.5)
                        ly2 = min(plot_bottom - 10.5, ly1 + 8.5)
                    else:
                        ly2 = max(plot_top - 13.0, min(ly1, ly2) - 8.5)
                        ly1 = min(plot_bottom - 10.5, ly2 + 8.5)
                self.textbox(
                    slide_num,
                    fmt_bar(v1),
                    x1 + bw / 2.0 - vw / 2.0,
                    ly1,
                    vw,
                    10.0,
                    font_size=5.4,
                    bold=True,
                    color="#0F172A",
                    alignment="center",
                    content_alignment="MIDDLE",
                )
                self.textbox(
                    slide_num,
                    fmt_bar(v2),
                    x2 + bw / 2.0 - vw / 2.0,
                    ly2,
                    vw,
                    10.0,
                    font_size=5.4,
                    bold=True,
                    color=bar2_color,
                    alignment="center",
                    content_alignment="MIDDLE",
                )

            # X-axis category label
            xw = max(40.0, step * 0.96)
            self.textbox(
                slide_num,
                lbl,
                cx - xw / 2.0,
                plot_bottom + 2.0,
                xw,
                20.0,
                font_size=6.2,
                color="#334155",
                alignment="center",
                content_alignment="TOP",
                line_spacing=98,
            )


def apply_standard_chrome(b: SlideOpsBuilder, slide: SlideMeta, total_slides: int = 28) -> None:
    """Apply consistent Cobalt/Navy header, takeaway banner, and footer to Slides 2..28."""
    n = slide.num
    b.add(n, {"op": "add-slide", "layout": "BLANK", "id": b.slide_keys[n]})
    b.add(n, {"op": "set-background", "slide": b.slide_keys[n], "color": "#F4F7FB"})

    # Top accent bar
    b.shape(n, "RECTANGLE", 0.0, 0.0, CANVAS_W, 3.0, background_color="#1D4ED8")

    # Kicker + Slide index
    if slide.chang_num >= 1:
        kicker = f"CHẶNG {slide.chang_num} · {slide.chang_title.upper()}  |  {slide.buoc}"
    else:
        kicker = "MỤC LỤC · LỘ TRÌNH XÂY DỰNG SẢN PHẨM BC02"
    b.textbox(n, kicker, SAFE_X, 6.0, 580.0, 12.0, font_size=7.2, bold=True, color="#1D4ED8", content_alignment="MIDDLE")
    b.textbox(
        n,
        f"SLIDE {n:02d} / {total_slides}",
        610.0,
        6.0,
        88.0,
        12.0,
        font_size=7.2,
        bold=True,
        color="#64748B",
        alignment="right",
        content_alignment="MIDDLE",
    )

    # Slide title
    title_text = slide.title if n == 2 else f"{slide.buoc} · {slide.title}"
    b.textbox(
        n,
        title_text,
        SAFE_X,
        18.0,
        SAFE_W,
        22.0,
        font_size=14.0 if len(title_text) < 58 else 12.5,
        bold=True,
        color="#0F172A",
        content_alignment="MIDDLE",
    )

    # Key takeaway strip
    takeaway = SHORT_TAKEAWAYS.get(n, slide.takeaway)
    b.bordered_box(n, SAFE_X, 42.0, SAFE_W, 19.0, fill="#EFF6FF", stroke="#BFDBFE", border=0.75, rounded=True)
    b.shape(n, "RECTANGLE", SAFE_X, 42.0, 3.5, 19.0, background_color="#2563EB")
    b.textbox(
        n,
        clean_markdown_text(takeaway),
        SAFE_X + 8.0,
        42.0,
        SAFE_W - 12.0,
        19.0,
        font_size=8.2,
        bold=False,
        color="#1E3A8A",
        content_alignment="MIDDLE",
    )

    # Bottom clean footer
    b.shape(n, "RECTANGLE", SAFE_X, 386.5, SAFE_W, 0.75, background_color="#CBD5E1")
    b.textbox(
        n,
        "BC02 Market Trends · VMEC · 27/11/2026",
        SAFE_X,
        388.5,
        260.0,
        11.0,
        font_size=6.5,
        color="#64748B",
        content_alignment="MIDDLE",
    )
    b.textbox(
        n,
        "Tóm tắt AI — cần đối chiếu nguồn gốc; không phải tư vấn y khoa hoặc chiến lược.",
        300.0,
        388.5,
        398.0,
        11.0,
        font_size=6.5,
        color="#64748B",
        alignment="right",
        content_alignment="MIDDLE",
    )


def build_slide_1(b: SlideOpsBuilder) -> None:
    """Cover slide on pre-created slide 'p'."""
    n = 1
    b.add(n, {"op": "delete-element", "element": "i0"})
    b.add(n, {"op": "delete-element", "element": "i1"})
    b.add(n, {"op": "set-background", "slide": "p", "color": "#0B1936"})

    # Subtle decorative geometry on cover
    b.shape(n, "RECTANGLE", 0.0, 0.0, CANVAS_W, 4.0, background_color="#38BDF8")
    b.shape(n, "ROUND_RECTANGLE", 404.0, 26.0, 294.0, 354.0, background_color="#102347")

    # Left column
    b.textbox(
        n,
        "HỆ THỐNG TRÍ TUỆ THỊ TRƯỜNG · VMEC · 27/11/2026",
        34.0,
        36.0,
        356.0,
        18.0,
        font_size=8.5,
        bold=True,
        color="#7DD3FC",
        content_alignment="MIDDLE",
    )
    b.textbox(
        n,
        "BC02\nMARKET TRENDS",
        34.0,
        66.0,
        356.0,
        96.0,
        font_size=36.0,
        bold=True,
        color="#FFFFFF",
        line_spacing=105,
    )
    b.shape(n, "RECTANGLE", 34.0, 168.0, 96.0, 3.5, background_color="#38BDF8")
    b.textbox(
        n,
        "Hệ thống AI tự động thu thập, xác thực 2 lớp và hỏi đáp xu hướng thị trường mẹ & bé đa ngôn ngữ.",
        34.0,
        184.0,
        352.0,
        48.0,
        font_size=11.0,
        color="#E2E8F0",
        line_spacing=130,
    )

    # Scope pills
    pills = [
        ("Ở cữ", 34.0, 248.0, 68.0),
        ("Chăm sóc sau sinh", 108.0, 248.0, 118.0),
        ("Dịch vụ thai sản", 232.0, 248.0, 108.0),
        ("Hỗ trợ sinh sản (IVF)", 34.0, 276.0, 134.0),
    ]
    for label, px, py, pw in pills:
        b.bordered_box(n, px, py, pw, 22.0, fill="#1E3A8A", stroke="#38BDF8", border=0.8, rounded=True)
        b.textbox(
            n,
            label,
            px,
            py,
            pw,
            22.0,
            font_size=8.0,
            bold=True,
            color="#FFFFFF",
            alignment="center",
            content_alignment="MIDDLE",
        )

    b.textbox(
        n,
        "7 Chặng · 22 Bước (Bước 0 → Bước 21):\nBài toán → Thu thập & EDA → Phễu Lọc → Lõi AI → Trợ lý RAG → Kiểm chứng & A/B → Go-Live",
        34.0,
        322.0,
        356.0,
        46.0,
        font_size=8.8,
        color="#BAE6FD",
        line_spacing=130,
    )

    # Right 4 glass info cards
    cards = [
        ("4 Phạm vi (Scope)", "Ở cữ · Chăm sóc sau sinh · Thai sản · IVF", False),
        ("Đầu vào → Đầu ra", "5 Ngôn ngữ (VI/EN/ZH/KO/JA) → Tiếng Việt có nguồn", False),
        ("3 Kênh đầu ra", "Dashboard nội bộ · Excel/Email tuần · RAG chỉ đọc", False),
        ("Mốc cập nhật 27/11/2026", "BRD v1.1 + Pilot MVP · 1.149/1.151 kiểm thử đạt", True),
    ]
    cy = 44.0
    for title, desc, accent in cards:
        stroke = "#38BDF8" if accent else "#2563EB"
        fill = "#163366" if accent else "#132952"
        b.bordered_box(n, 420.0, cy, 262.0, 72.0, fill=fill, stroke=stroke, border=1.2, rounded=True)
        b.textbox(
            n,
            title,
            432.0,
            cy + 9.0,
            238.0,
            15.0,
            font_size=8.5,
            bold=True,
            color="#7DD3FC",
            content_alignment="MIDDLE",
        )
        b.textbox(
            n,
            desc,
            432.0,
            cy + 27.0,
            238.0,
            36.0,
            font_size=10.5,
            bold=True,
            color="#FFFFFF",
            content_alignment="TOP",
            line_spacing=118,
        )
        cy += 82.0


def build_slide_2(b: SlideOpsBuilder, changs: list[dict[str, str]]) -> None:
    """Clean 7-row Agenda / Table of Contents (zero side-notes)."""
    n = 2
    rows_meta = [
        ("01", "Chặng 1 · Khởi điểm", "Bài toán thủ công 5 ngôn ngữ · Giải pháp Single Source of Truth · Kiến trúc Docker + pgvector", "Bước 0–2", "Slide 3–5"),
        ("02", "Chặng 2 · Nền móng Dữ liệu", "Thu thập 4 luồng an toàn (chống SSRF 2 tầng, robots.txt) · Khám phá dữ liệu thật (EDA)", "Bước 3–4", "Slide 6–9"),
        ("03", "Chặng 3 · Phễu Lọc Sơ cấp", "Phễu 7 Cổng phân vai · Lọc đồng đoạn & gộp cụm BGE-M3 · Đóng gói bảng đoạn 240 ký tự", "Bước 5–7", "Slide 10–12"),
        ("04", "Chặng 4 · Lõi Trí tuệ AI", "Cây chấm điểm Rubric 0–3 · Hợp đồng AI 4 bước & Kiểm toán 2 lớp · Cổng Xuất bản", "Bước 8–10B", "Slide 13–16"),
        ("05", "Chặng 5 · Trợ lý RAG", "Kiến trúc RAG chỉ đọc Snapshot · Hợp đồng Chatbot 4 chặng · Thông số Runtime & 12 công cụ", "Bước 11–12B", "Slide 17–19"),
        ("06", "Chặng 6 · Kiểm chứng & A/B", "Công thức Ranking & E5 (0,855) · Chứng thực 27/11 · Chatbot Eval & A/B · Tối ưu Cache 0s", "Bước 13–18", "Slide 20–25"),
        ("07", "Chặng 7 · Sản phẩm & Go-Live", "Bản đồ 4 Phân hệ người dùng · Demo Desktop thực tế 26/11 · Lộ trình 4 bước Go-Live", "Bước 19–21", "Slide 26–28"),
    ]
    y = 70.0
    for idx, (num_str, ch_title, desc, buocs, sl_rng) in enumerate(rows_meta):
        b.bordered_box(n, SAFE_X, y, SAFE_W, 38.0, fill="#FFFFFF", stroke="#CBD5E1", border=1.0, rounded=True)
        # Cobalt number pill
        b.shape(n, "ROUND_RECTANGLE", SAFE_X + 8.0, y + 6.0, 28.0, 26.0, background_color="#1D4ED8")
        b.textbox(n, num_str, SAFE_X + 8.0, y + 6.0, 28.0, 26.0, font_size=10.5, bold=True, color="#FFFFFF", alignment="center", content_alignment="MIDDLE")
        # Chặng title
        b.textbox(n, ch_title, SAFE_X + 44.0, y + 4.0, 152.0, 30.0, font_size=9.0, bold=True, color="#0F172A", content_alignment="MIDDLE")
        # Concise description
        b.textbox(n, desc, SAFE_X + 200.0, y + 4.0, 344.0, 30.0, font_size=8.0, color="#334155", content_alignment="MIDDLE", line_spacing=110)
        # Right tags
        b.bordered_box(n, SAFE_X + 550.0, y + 8.0, 60.0, 22.0, fill="#EFF6FF", stroke="#93C5FD", border=0.75, rounded=True)
        b.textbox(n, buocs, SAFE_X + 550.0, y + 8.0, 60.0, 22.0, font_size=6.8, bold=True, color="#1D4ED8", alignment="center", content_alignment="MIDDLE")
        b.bordered_box(n, SAFE_X + 614.0, y + 8.0, 54.0, 22.0, fill="#F1F5F9", stroke="#CBD5E1", border=0.75, rounded=True)
        b.textbox(n, sl_rng, SAFE_X + 614.0, y + 8.0, 54.0, 22.0, font_size=6.8, bold=True, color="#334155", alignment="center", content_alignment="MIDDLE")
        y += 44.0


def build_slide_3(b: SlideOpsBuilder) -> None:
    n = 3
    by = b.card_panel(n, 22.0, 68.0, 372.0, 312.0, "AS-IS & Nút thắt Vận hành", tag="Thực trạng", tag_variant="decision")
    # Native diagram inside (28..388, 94..374)
    b.flow_node(n, 28.0, 180.0, 96.0, 82.0, "Nguồn 5 ngôn ngữ", "RSS, Web, Search,\nCộng đồng công khai", variant="store", title_size=7.5, body_size=6.5)
    b.flow_node(n, 144.0, 180.0, 96.0, 82.0, "Thủ công (AS-IS)", "Tìm & dịch rời rạc\nkhi phát sinh nhu cầu", variant="decision", title_size=7.5, body_size=6.5)
    b.flow_node(n, 260.0, 102.0, 126.0, 66.0, "Sót xu hướng quốc tế", "Không có lịch định kỳ\ntheo dõi tự động", variant="stop", title_size=7.5, body_size=6.5)
    b.flow_node(n, 260.0, 188.0, 126.0, 66.0, "Nhiễu & Sai đơn vị", "Quảng cáo trá hình,\nkiêng cữ dân gian", variant="stop", title_size=7.5, body_size=6.5)
    b.flow_node(n, 260.0, 274.0, 126.0, 66.0, "Rủi ro AI", "Ảo giác, sai số liệu,\ntư vấn ngoài thẩm quyền", variant="stop", title_size=7.5, body_size=6.5)

    b.arrow(n, [(124.0, 221.0), (144.0, 221.0)], color_key="ink")
    b.arrow(n, [(240.0, 206.0), (250.0, 206.0), (250.0, 135.0), (260.0, 135.0)], color_key="stop")
    b.arrow(n, [(240.0, 221.0), (260.0, 221.0)], color_key="stop")
    b.arrow(n, [(240.0, 236.0), (250.0, 236.0), (250.0, 307.0), (260.0, 307.0)], color_key="stop")

    # Right 3 challenge cards
    challenges = [
        ("1. Phân mảnh & đa ngôn ngữ", "Chậm trễ", "stop", "Tìm, dịch thủ công rời rạc theo kinh nghiệm cá nhân; dễ sót xu hướng Nhật, Hàn, Trung, Đài Loan."),
        ("2. Nhiễu & sai lệch đơn vị", "Lệch 100×", "decision", "Quảng cáo trá hình lẫn tin thật; nhầm đơn vị vạn / ức (만/万/억) làm lệch giá gấp 100 lần."),
        ("3. Tuân thủ & ảo giác AI", "Ranh giới cứng", "stop", "Cấm suy diễn số liệu, cấm tư vấn y khoa/chiến lược; bắt buộc tuân thủ robots.txt và chặn SSRF."),
    ]
    cy = 68.0
    for title, tag, tv, desc in challenges:
        body_start = b.card_panel(n, 404.0, cy, 294.0, 98.0, title, tag=tag, tag_variant=tv)
        b.textbox(n, desc, 412.0, body_start + 4.0, 278.0, 62.0, font_size=8.8, color="#334155", line_spacing=125)
        cy += 107.0


def build_slide_4(b: SlideOpsBuilder) -> None:
    n = 4
    b.card_panel(n, 22.0, 68.0, 676.0, 190.0, "Kiến trúc Single Source of Truth", tag="TO-BE", tag_variant="pass")
    b.flow_node(n, 30.0, 144.0, 102.0, 78.0, "Nguồn công khai", "4 luồng · 5 ngôn ngữ", variant="store", badge="Đầu vào")
    b.flow_node(n, 152.0, 140.0, 128.0, 86.0, "Pipeline Tự động", "Lọc · Gộp BGE-M3\nAI 2 lớp · Ranking", variant="ai", badge="AI + Quy tắc")
    b.flow_node(n, 300.0, 144.0, 108.0, 78.0, "Publish Gate", "Kiểm độc lập từng Scope\n(4 điều kiện cứng)", variant="decision", badge="Cổng khóa")
    b.flow_node(n, 444.0, 140.0, 112.0, 86.0, "Snapshot Xuất bản", "(Single Source of Truth)\nChỉ đọc qua con trỏ", variant="pass", badge="Kho chuẩn")

    b.flow_node(n, 578.0, 95.0, 112.0, 44.0, "Dashboard Streamlit", "Xu hướng & Số liệu", variant="store", title_size=7.0, body_size=6.2)
    b.flow_node(n, 578.0, 149.0, 112.0, 44.0, "Excel & Email Tuần", "Báo cáo định kỳ 4 sheet", variant="store", title_size=7.0, body_size=6.2)
    b.flow_node(n, 578.0, 203.0, 112.0, 44.0, "Trợ lý Hỏi đáp RAG", "Chỉ đọc + Trích dẫn nguồn", variant="ai", title_size=7.0, body_size=6.2)

    b.arrow(n, [(132.0, 183.0), (152.0, 183.0)], color_key="ink")
    b.arrow(n, [(280.0, 183.0), (300.0, 183.0)], color_key="gold")
    b.arrow(n, [(408.0, 183.0), (444.0, 183.0)], color_key="pass", label="Đạt", label_pos=(426.0, 173.0))
    b.arrow(n, [(556.0, 165.0), (567.0, 165.0), (567.0, 117.0), (578.0, 117.0)], color_key="teal")
    b.arrow(n, [(556.0, 183.0), (578.0, 183.0)], color_key="teal")
    b.arrow(n, [(556.0, 201.0), (567.0, 201.0), (567.0, 225.0), (578.0, 225.0)], color_key="blue")

    cards = [
        ("Nguyên tắc 1", "high", "Chỉ thu văn bản công khai", "Không ảnh/video, không đăng nhập, không vượt CAPTCHA hay xoay proxy."),
        ("Nguyên tắc 2", "pass", "100% bám nguồn trích", "Mọi nhận định gắn mã đoạn; thiếu dữ kiện ghi [Chưa có thông tin]."),
        ("Nguyên tắc 3", "decision", "Giữ & gắn cờ, không xóa", "Quảng cáo trá hình / kiêng cữ bị trừ điểm và gắn cờ Cần kiểm tra."),
        ("Nguyên tắc 4", "stop", "Không tư vấn y khoa", "Chỉ thuật lại dữ kiện, chỉ ra mâu thuẫn liên nguồn và khoảng trống dữ liệu."),
    ]
    cx = 22.0
    for tag, tv, htitle, desc in cards:
        tv_map = {"high": "rule", "pass": "pass", "decision": "decision", "stop": "stop"}[tv]
        by = b.card_panel(n, cx, 268.0, 161.5, 112.0, htitle, tag=tag, tag_variant=tv_map)
        b.textbox(n, desc, cx + 6.0, by + 3.0, 149.5, 68.0, font_size=8.0, color="#334155", line_spacing=116)
        cx += 171.5


def build_slide_5(b: SlideOpsBuilder) -> None:
    n = 5
    b.card_panel(n, 22.0, 68.0, 676.0, 190.0, "E2E 4 Pha · Offline Local Stack", tag="Docker + pgvector", tag_variant="ai")
    # Row 1: 4 phase boxes
    b.flow_node(n, 36.0, 96.0, 148.0, 60.0, "1. Thu thập", "Mỗi 2 giờ · Policy Gate", variant="rule", badge="Quy tắc")
    b.flow_node(n, 204.0, 96.0, 148.0, 60.0, "2. Lọc & Gộp", "Từ khóa · BGE-M3 1024d", variant="rule", badge="Vector")
    b.flow_node(n, 372.0, 96.0, 148.0, 60.0, "3. Xử lý AI", "Triage · Extract · Verify", variant="ai", badge="LLM")
    b.flow_node(n, 540.0, 96.0, 148.0, 60.0, "4. Xuất bản & Giao", "Thứ Hai 01:00 UTC+7", variant="pass", badge="Snapshot")
    # Row 2: 3 infrastructure boxes
    b.flow_node(n, 204.0, 186.0, 148.0, 60.0, "PostgreSQL 16 + pgvector", "Kho thô · Snapshot · Chỉ mục", variant="store")
    b.flow_node(n, 372.0, 186.0, 148.0, 60.0, "BGE-M3 Local", "TEI CPU (127.0.0.1:8080)", variant="store")
    b.flow_node(n, 540.0, 186.0, 148.0, 60.0, "Đầu ra Phục vụ", "Dashboard · Excel · Email · RAG", variant="pass")

    b.arrow(n, [(184.0, 126.0), (204.0, 126.0)], color_key="teal")
    b.arrow(n, [(352.0, 126.0), (372.0, 126.0)], color_key="blue")
    b.arrow(n, [(520.0, 126.0), (540.0, 126.0)], color_key="pass")
    b.arrow(n, [(278.0, 156.0), (278.0, 186.0)], color_key="slate", dashed=True)
    b.arrow(n, [(446.0, 156.0), (446.0, 186.0)], color_key="slate", dashed=True)
    b.arrow(n, [(614.0, 156.0), (614.0, 186.0)], color_key="pass")

    stacks = [
        ("Hạ tầng", "store", "Docker & PG 16", "Python 3.12 · PostgreSQL 16 + pgvector tách container."),
        ("Thu thập", "rule", "Parser đa tầng", "httpx · feedparser · Trafilatura · Readability (+Playwright JS)."),
        ("Local", "pass", "BAAI/bge-m3", "Self-host CPU qua TEI (1.024d), không gửi kho thô ra ngoài."),
        ("Adapter", "ai", "Tách vai mô hình", "gpt-5.4-mini (trích, kiểm toán, RAG) · Gemini (dịch)."),
        ("UI & Trace", "neutral", "UI & Langfuse v4", "Streamlit chuẩn DESIGN.md (localhost) · Trace chỉ metadata."),
    ]
    cx = 22.0
    for tag, tv, title, desc in stacks:
        by = b.card_panel(n, cx, 268.0, 128.8, 112.0, title, tag=tag, tag_variant=tv)
        b.textbox(n, desc, cx + 5.0, by + 3.0, 118.8, 68.0, font_size=7.6, color="#334155", line_spacing=116)
        cx += 136.8


def build_slide_6(b: SlideOpsBuilder) -> None:
    n = 6
    b.card_panel(n, 22.0, 68.0, 298.0, 312.0, "Cổng 1 · Chính sách & An toàn", tag="0% AI", tag_variant="pass")
    nodes = [
        (94.0, 42.0, "Các Nguồn đang bật", "4 luồng · Đa luồng song song", "store", ""),
        (146.0, 54.0, "Cổng Chính sách An toàn (Policy Gate)", "Chống SSRF 2 tầng (URL + DNS) · Redirect ≤ 10\nTuân thủ robots.txt fail-closed · 1 req/2s/domain", "rule", "0% AI"),
        (210.0, 52.0, "Hàng đợi URL có trạng thái & Retry", "HTTP 403 dừng nguồn · 429 chờ Retry-After ≤ 3 lần\nURL Canonicalization (gỡ tham số theo dõi)", "decision", ""),
        (272.0, 52.0, "Trích xuất Nội dung chính & Thời gian", "Boilerplate Removal (bỏ bình luận, ảnh/video)\nPhân tích thẻ Meta + JSON-LD lấy ngày đăng", "rule", ""),
        (334.0, 40.0, "Kho lưu trữ văn bản thô", "Văn bản thuần + Hash nội dung + Metadata", "store", ""),
    ]
    for idx, (ny, nh, t, body, var, bdg) in enumerate(nodes):
        b.flow_node(n, 30.0, ny, 282.0, nh, t, body, variant=var, badge=bdg, title_size=7.3, body_size=6.1, align="left" if bdg else "center")
        if idx < len(nodes) - 1:
            next_y = nodes[idx + 1][0]
            b.arrow(n, [(171.0, ny + nh), (171.0, next_y)], color_key="teal")

    by = b.card_panel(n, 330.0, 68.0, 368.0, 312.0, "4 Luồng nguồn & Giới hạn An toàn", tag="0% AI", tag_variant="pass")
    b.styled_table(
        n,
        336.0,
        by + 4.0,
        356.0,
        214.0,
        ["Luồng nguồn", "Phương pháp", "Giới hạn & An toàn"],
        [
            ["RSS / Atom", "Đọc feed định kỳ, chuẩn hoá URL vào hàng đợi.", "URL công khai; gỡ tham số theo dõi quảng cáo."],
            ["Web / Sitemap", "Tải bất đồng bộ httpx (+Playwright khi JS động).", "Không đăng nhập, CAPTCHA hay xoay proxy."],
            ["Search API", "Adapter tìm kiếm tin tức công khai theo từ khóa.", "Trần 1 req/2s/domain; chống tải trùng URL."],
            ["Cộng đồng", "Mamari QA, Hello Bacsi, MarryBaby (xác nhận).", "Chỉ bài/câu hỏi chính; 0 bình luận hay ID người."],
        ],
        [84.0, 134.0, 138.0],
        header_size=8.0,
        body_size=7.6,
    )
    b.bordered_box(n, 336.0, 316.0, 356.0, 56.0, fill="#EFF6FF", stroke="#93C5FD", border=0.8, rounded=True)
    b.textbox(
        n,
        "Kiểm soát cốt lõi: Chống SSRF 2 tầng (URL + DNS trước socket) · robots.txt fail-closed (lỗi là dừng nguồn) · bóc ngày đăng từ Meta/JSON-LD.",
        344.0,
        320.0,
        340.0,
        48.0,
        font_size=8.0,
        bold=False,
        color="#1E3A8A",
        content_alignment="MIDDLE",
        line_spacing=118,
    )


def build_eda_slide(
    b: SlideOpsBuilder,
    n: int,
    img1: str,
    cap1: str,
    img2: str,
    cap2: str,
    c1_title: str,
    c1_tag: str,
    c1_body: str,
    c2_title: str,
    c2_tag: str,
    c2_body: str,
) -> None:
    """Shared layout for EDA image slides 7, 8, and 9."""
    # Top 2 image cards: y=68..252 (h=184)
    for idx, (img_rel, cap, cx) in enumerate([(img1, cap1, 22.0), (img2, cap2, 366.0)]):
        b.bordered_box(n, cx, 68.0, 332.0, 184.0, fill="#FFFFFF", stroke="#CBD5E1", border=1.0, rounded=True)
        tx, ty, tw, th = fit_image_box(img_rel, cx + 6.0, 74.0, 320.0, 152.0)
        b.images.append(ImagePlacement(b.slide_keys[n], n, img_rel, tx, ty, tw, th))
        b.shape(n, "RECTANGLE", cx + 6.0, 230.0, 320.0, 0.75, background_color="#E2E8F0")
        b.textbox(n, cap, cx + 8.0, 232.0, 316.0, 18.0, font_size=7.4, bold=True, color="#334155", alignment="center", content_alignment="MIDDLE")

    # Bottom 2 insight cards: y=260..380 (h=120)
    for title, tag, tv, body, cx in [
        (c1_title, c1_tag, "ai", c1_body, 22.0),
        (c2_title, c2_tag, "decision", c2_body, 366.0),
    ]:
        by = b.card_panel(n, cx, 260.0, 332.0, 120.0, title, tag=tag, tag_variant=tv)
        b.textbox(n, body, cx + 8.0, by + 6.0, 316.0, 86.0, font_size=9.0, color="#334155", content_alignment="TOP", line_spacing=125)


def build_slide_10(b: SlideOpsBuilder) -> None:
    n = 10
    b.card_panel(n, 22.0, 68.0, 316.0, 312.0, "7 Cổng · Quy tắc vs AI", tag="Rẻ → Đắt", tag_variant="rule")
    gates = [
        ("Cổng 1 [Quy tắc] · Thu thập & An toàn", "SSRF 2 tầng · robots.txt fail-closed · URL Canonicalization", "rule", "0% AI"),
        ("Cổng 2 [Quy tắc] · Lọc Đồng đoạn", "Same-Paragraph Co-occurrence · Gắn nhãn đảo ngược được", "rule", "0% AI"),
        ("Cổng 3 [BGE-M3 + Quy tắc] · Gộp cụm", "Argmax cos ≥ 0,88 (30d) + 5-gram Shingling (Jaccard ≥ 0,80)", "rule", "Vector"),
        ("Cổng 4 [LLM] · Sàng lọc Triage & Trích xuất", "Grade 0 dừng sớm · Dynamic Strict JSON Schema · Gắn cờ", "ai", "LLM"),
        ("Cổng 5 [Quy tắc + LLM] · Kiểm toán 2 lớp", "Hậu kiểm tất định → AI Verifier độc lập → Tự sửa ≤ 1 lần", "ai", "Audit 2L"),
        ("Cổng 6 [Vector + Quy tắc] · Chọn Top 10", "Grade ≥ 2 · Tuổi ≤ 14d · MMR λ=0,7 · ≤ 3 tin/chiều", "pass", "0% LLM"),
        ("Cổng 7 [Quy tắc] · Publish Gate & Dịch", "≥ 1 tin · Lỗi < 10% · ≥ 3/4 luồng (42d) · 100% link", "pass", "Snapshot"),
    ]
    gy = 91.0
    for idx, (t, sub, var, bdg) in enumerate(gates):
        b.flow_node(n, 29.0, gy, 302.0, 36.0, t, sub, variant=var, badge=bdg, title_size=6.9, body_size=5.8, align="left")
        if idx < len(gates) - 1:
            b.arrow(n, [(180.0, gy + 36.0), (180.0, gy + 41.0)], color_key="ink", weight=1.1)
        gy += 41.0

    by = b.card_panel(n, 346.0, 68.0, 352.0, 312.0, "Phân vai Phương pháp theo Giai đoạn", tag="Tối ưu chi phí", tag_variant="ai")
    b.styled_table(
        n,
        352.0,
        by + 4.0,
        340.0,
        276.0,
        ["Giai đoạn", "Tỷ trọng", "Quy tắc Tất định", "AI đảm nhiệm"],
        [
            ["Cổng 1–2", "0% AI", "SSRF 2 tầng, robots.txt, lọc đồng đoạn lưu chữ ký.", "Không dùng (chặn rác 0 USD)."],
            ["Cổng 3", "Vector", "5-gram Shingling (Jaccard ≥ 0,80) khử đăng lại, bỏ seeding.", "BGE-M3 (1.024d) gộp sự kiện (cosine ≥ 0,88)."],
            ["Cổng 4", "LLM", "Cách ly ngữ cảnh, chia ngân sách, tắt toàn bộ tool.", "AI Triage (0–3) + AI Extract & gắn cờ rủi ro."],
            ["Cổng 5", "Rule+AI", "Lớp 1: phủ 100%, quy đổi 만/억, map SHA-256.", "Verifier độc lập chấm 7 nhãn lỗi."],
            ["Cổng 6–7", "0% LLM", "MMR trên vector sẵn có + Publish Gate theo scope.", "Không gọi LLM (tái sử dụng vector)."],
            ["Hậu xuất bản", "Dịch+Rule", "Kiểm số quy đổi, ngày, tiền tệ, URL, phủ định, CJK.", "Dịch lớp hiển thị (giữ Snapshot gốc)."],
        ],
        [56.0, 52.0, 120.0, 112.0],
        header_size=7.8,
        body_size=7.2,
    )


def build_slide_11(b: SlideOpsBuilder) -> None:
    n = 11
    b.card_panel(n, 22.0, 68.0, 676.0, 222.0, "Lọc Đảo Ngược Được + Gộp Sự Kiện (Cổng 2–3)", tag="0 USD LLM", tag_variant="rule")
    # Row 1 decision chain
    b.flow_node(n, 28.0, 118.0, 74.0, 54.0, "Kho thô", "Bài mới thu thập", variant="store", title_size=7.2, body_size=6.0)
    b.flow_node(n, 118.0, 112.0, 112.0, 66.0, "1. URL Pattern", "Host công khai &\nkhông phải tìm kiếm/thẻ?", variant="decision", title_size=7.0, body_size=5.9)
    b.flow_node(n, 250.0, 112.0, 112.0, 66.0, "2. Cỡ & Độ mới", "Độ dài ≥ 200 ký tự\n& Tuổi ≤ 42 ngày?", variant="decision", title_size=7.0, body_size=5.9)
    b.flow_node(n, 382.0, 112.0, 116.0, 66.0, "3. Unicode & Mask", "Khử cụm đồng âm\nQuét từ khóa từng đoạn", variant="rule", title_size=7.0, body_size=5.9)
    b.flow_node(n, 524.0, 92.0, 152.0, 44.0, "4A. Cộng đồng công khai?", "Nhu cầu trực tiếp → Ứng viên", variant="pass", title_size=6.8, body_size=5.8)
    b.flow_node(n, 524.0, 144.0, 152.0, 48.0, "4B. Báo / Web / Search", "Tín hiệu thị trường CÙNG ĐOẠN?", variant="decision", title_size=6.8, body_size=5.8)

    # Row 2 stops
    b.flow_node(n, 118.0, 198.0, 112.0, 34.0, "Loại trừ", "URL lỗi / trang danh mục", variant="stop", title_size=6.8, body_size=5.8)
    b.flow_node(n, 250.0, 198.0, 112.0, 34.0, "Loại trừ", "Quá ngắn / Quá cũ", variant="stop", title_size=6.8, body_size=5.8)
    b.flow_node(n, 382.0, 198.0, 116.0, 34.0, "Loại trừ", "Ngoài phạm vi lĩnh vực", variant="stop", title_size=6.8, body_size=5.8)
    b.flow_node(n, 524.0, 206.0, 152.0, 30.0, "Giữ rà soát (Thiếu tín hiệu)", "", variant="stop", title_size=6.6)

    # Row 3 Gate 3
    b.flow_node(
        n,
        250.0,
        242.0,
        426.0,
        42.0,
        "Cổng 3 · Gộp Cụm Sự Kiện & Khử Trùng Đa Ngôn Ngữ",
        "Argmax Dense Clustering (BGE-M3 cosine ≥ 0,88, 30d) + Character 5-gram Shingling (Jaccard ≥ 0,80) + Loại seeding",
        variant="ai",
        badge="Bước tiếp",
        title_size=7.4,
        body_size=6.1,
        align="left",
    )

    b.arrow(n, [(102.0, 145.0), (118.0, 145.0)], color_key="ink")
    b.arrow(n, [(230.0, 145.0), (250.0, 145.0)], color_key="pass", label="Có")
    b.arrow(n, [(362.0, 145.0), (382.0, 145.0)], color_key="pass", label="Có")
    b.arrow(n, [(498.0, 134.0), (511.0, 134.0), (511.0, 114.0), (524.0, 114.0)], color_key="pass")
    b.arrow(n, [(498.0, 158.0), (524.0, 158.0)], color_key="teal")
    b.arrow(n, [(174.0, 178.0), (174.0, 198.0)], color_key="stop")
    b.arrow(n, [(306.0, 178.0), (306.0, 198.0)], color_key="stop")
    b.arrow(n, [(440.0, 178.0), (440.0, 198.0)], color_key="stop")
    b.arrow(n, [(600.0, 192.0), (600.0, 206.0)], color_key="stop")
    b.arrow(n, [(676.0, 114.0), (688.0, 114.0), (688.0, 263.0), (676.0, 263.0)], color_key="blue")
    b.arrow(n, [(676.0, 168.0), (688.0, 168.0), (688.0, 263.0), (676.0, 263.0)], color_key="pass", label="Có", label_pos=(686.0, 224.0))

    signals = [
        ("1. Dịch vụ / Sản phẩm mới", "Mới", "pass", "ra mắt · khai trương · launches · 개원 · 출시 · 開業"),
        ("2. Đầu tư / Mở rộng", "Vốn", "decision", "gọi vốn · mua lại · funding · 투자 · 인수 · 融资 · 買収"),
        ("3. Nhu cầu / Giá cả", "Giá", "ai", "khảo sát · bảng giá · pricing · 이용료 · 市场规模 · 料金"),
        ("4. Chính sách / Xử phạt", "Luật", "store", "chính sách · bảo hiểm · xử phạt · policy · 과태료 · 行政処分"),
    ]
    cx = 22.0
    for title, tag, tv, desc in signals:
        by = b.card_panel(n, cx, 298.0, 161.5, 82.0, title, tag=tag, tag_variant=tv)
        b.textbox(n, desc, cx + 6.0, by + 3.0, 149.5, 42.0, font_size=7.4, color="#334155", line_spacing=114)
        cx += 171.5


def build_slide_12(b: SlideOpsBuilder) -> None:
    n = 12
    b.card_panel(n, 22.0, 68.0, 676.0, 152.0, "Raw → Prompt (Chạy lại an toàn & Công bằng luồng)", tag="Pre-LLM", tag_variant="rule")
    b.flow_node(n, 28.0, 98.0, 92.0, 56.0, "Cụm Ứng viên", "Đã gộp BGE-M3", variant="store", title_size=7.2, body_size=6.2)
    b.flow_node(n, 140.0, 96.0, 128.0, 60.0, "1. Content Caching", "Kiểm tra SHA-256\n(Nội dung+Rubric+Prompt)", variant="decision", title_size=7.0, body_size=5.9)
    b.flow_node(n, 134.0, 174.0, 68.0, 36.0, "Đã xuất bản", "Bỏ qua (0$)", variant="stop", title_size=6.5, body_size=5.6)
    b.flow_node(n, 206.0, 174.0, 68.0, 36.0, "Đã xác minh", "Tái dùng (0$)", variant="pass", title_size=6.5, body_size=5.6)
    b.flow_node(n, 292.0, 96.0, 132.0, 60.0, "2. Priority Queuing", "Nhiều nguồn → Mới hơn\nTrần ≤ 60 cụm/lĩnh vực", variant="rule", title_size=7.0, body_size=5.9)
    b.flow_node(n, 310.0, 174.0, 96.0, 36.0, "Hoãn kỳ sau", "Vượt trần 60 cụm", variant="stop", title_size=6.5, body_size=5.6)
    b.flow_node(n, 446.0, 96.0, 114.0, 60.0, "3. Context Packing", "Bài gốc + ≤ 2 bài\nQuỹ 24.000 ký tự", variant="rule", title_size=7.0, body_size=5.9)
    b.flow_node(n, 578.0, 96.0, 112.0, 60.0, "4. Chunk & Cách ly", "Đoạn 240 (s0.p0...)\nEscape · Tắt tool", variant="ai", badge="Đầu vào LLM", title_size=6.8, body_size=5.8)

    b.arrow(n, [(120.0, 126.0), (140.0, 126.0)], color_key="ink")
    b.arrow(n, [(168.0, 156.0), (168.0, 174.0)], color_key="stop")
    b.arrow(n, [(240.0, 156.0), (240.0, 174.0)], color_key="pass")
    b.arrow(n, [(268.0, 126.0), (292.0, 126.0)], color_key="teal", label="Mới")
    b.arrow(n, [(358.0, 156.0), (358.0, 174.0)], color_key="stop", label=">60")
    b.arrow(n, [(424.0, 126.0), (446.0, 126.0)], color_key="teal")
    b.arrow(n, [(560.0, 126.0), (578.0, 126.0)], color_key="blue")

    by = b.card_panel(n, 22.0, 226.0, 676.0, 154.0, "4 Phương pháp Tiền xử lý Trước LLM", tag="Raw → Prompt", tag_variant="neutral")
    b.styled_table(
        n,
        28.0,
        by + 3.0,
        664.0,
        122.0,
        ["Phương pháp", "Cơ chế xử lý chính"],
        [
            ["1. Content-Addressed Caching", "Băm SHA-256 (cụm bài + lĩnh vực + Rubric + model/prompt) để tái sử dụng an toàn; bài trượt kiểm toán luôn chạy lại."],
            ["2. Stream-Stratified Priority Queuing", "Ưu tiên nhiều nguồn độc lập → mới hơn; nhấc đại diện từng luồng trước khi cắt trần 60 cụm/lĩnh vực (giữ ≥ 3/4 luồng)."],
            ["3. Multi-Document Context Packing", "Chọn bài dài nhất làm gốc (s0) + tối đa 2 bài liên quan; trừ 3.000 ký tự hướng dẫn rồi chia đều quỹ trong 24.000 ký tự."],
            ["4. Indexed Chunking & Cách ly", "Cắt đoạn 240 ký tự (s0.p0...), escape thẻ đánh dấu, bọc dữ liệu cách ly, tắt tool và nhắc tiếng Việt cuối khối."],
        ],
        [204.0, 460.0],
        header_size=8.0,
        body_size=7.6,
    )


def build_slide_13(b: SlideOpsBuilder) -> None:
    n = 13
    b.card_panel(n, 22.0, 68.0, 676.0, 158.0, "Cây Quyết định 4 Nấc cho 1 Bản tin", tag="Quyết định", tag_variant="ai")
    b.flow_node(n, 28.0, 100.0, 72.0, 56.0, "1 Bản tin", "Kho lưu trữ thô", variant="store", title_size=7.0, body_size=6.0)
    b.flow_node(n, 114.0, 96.0, 108.0, 64.0, "Nấc 1 · Đồng đoạn", "≥ 200ch · ≤ 42d\nTín hiệu cùng đoạn", variant="rule", badge="Cổng 2", title_size=6.8, body_size=5.8)
    b.flow_node(n, 238.0, 96.0, 102.0, 64.0, "Nấc 2 · AI Triage", "6.000 ký tự đầu\nRubric 0–3", variant="ai", badge="Cổng 4A", title_size=6.8, body_size=5.8)
    b.flow_node(n, 356.0, 96.0, 116.0, 64.0, "Nấc 3 · Audit 2 lớp", "Qua Rule + Verifier\n(sửa ≤ 1) & ≥ 1đ?", variant="ai", badge="Cổng 4B–5", title_size=6.8, body_size=5.8)
    b.flow_node(n, 488.0, 98.0, 96.0, 60.0, "CHẤM ĐIỂM D", "0,70R+0,15F+0,15S−P", variant="decision", badge="Xếp hạng", title_size=6.8, body_size=5.8)
    b.flow_node(n, 598.0, 92.0, 94.0, 38.0, "LỌT TOP 10", "Grade ≥ 2 · ≤ 14d · MMR", variant="pass", title_size=6.8, body_size=5.6)
    b.flow_node(n, 598.0, 138.0, 94.0, 38.0, "Lưu Snapshot", "Grade 1 / >14d (RAG)", variant="store", title_size=6.8, body_size=5.6)

    b.flow_node(n, 114.0, 180.0, 108.0, 38.0, "Loại / Giữ rà soát", "Chưa vào AI · 0 chấm D", variant="stop", title_size=6.6, body_size=5.6)
    b.flow_node(n, 238.0, 180.0, 102.0, 38.0, "Grade 0 · Dừng sớm", "0 Extract · 0 tính lỗi", variant="stop", title_size=6.6, body_size=5.6)
    b.flow_node(n, 356.0, 180.0, 116.0, 38.0, "Trượt Audit / Grade 0", "Cộng tỷ lệ lỗi LLM", variant="stop", title_size=6.6, body_size=5.6)

    b.arrow(n, [(100.0, 128.0), (114.0, 128.0)], color_key="ink")
    b.arrow(n, [(222.0, 128.0), (238.0, 128.0)], color_key="teal")
    b.arrow(n, [(340.0, 128.0), (356.0, 128.0)], color_key="blue")
    b.arrow(n, [(472.0, 128.0), (488.0, 128.0)], color_key="pass")
    b.arrow(n, [(584.0, 118.0), (591.0, 118.0), (591.0, 111.0), (598.0, 111.0)], color_key="pass")
    b.arrow(n, [(584.0, 138.0), (591.0, 138.0), (591.0, 157.0), (598.0, 157.0)], color_key="slate")
    b.arrow(n, [(168.0, 160.0), (168.0, 180.0)], color_key="stop")
    b.arrow(n, [(289.0, 160.0), (289.0, 180.0)], color_key="stop")
    b.arrow(n, [(414.0, 160.0), (414.0, 180.0)], color_key="stop")

    by = b.card_panel(n, 22.0, 232.0, 676.0, 148.0, "Thang Chấm Rubric (0–3) & Đầu ra Từng Mức", tag="Độc lập theo Scope", tag_variant="ai")
    b.styled_table(
        n,
        28.0,
        by + 3.0,
        664.0,
        118.0,
        ["Điểm (Trị R)", "Tiêu chí nội dung", "Nấc 2", "Chấm D (Nấc 3)", "Top 10 (Nấc 4)"],
        [
            ["3 (1,00)", "Trực tiếp thị trường: dịch vụ/công nghệ mới, giá cả, đầu tư, số liệu, chính sách, biến đổi nhu cầu.", "Qua", "Có (đạt audit)", "Có (≤ 14d & MMR)"],
            ["2 (0,67)", "Liên quan, có chi tiết cụ thể nhưng phạm vi hẹp hoặc không phải tin mới nổi bật.", "Qua", "Có (đạt audit)", "Có (≤ 14d & MMR)"],
            ["1 (0,33)", "Chạm chủ đề: nhắc thoáng qua, chuyện cá nhân, lời khuyên chung không có dữ kiện thị trường.", "Qua (0/1)", "Có (đạt audit)", "Không (lưu Snapshot)"],
            ["0 (0,00)", "Lạc đề, tin rác, từ khóa đồng âm hoặc rơi vào danh mục loại trừ chéo của lĩnh vực khác.", "Dừng sớm", "Không", "Không"],
        ],
        [72.0, 358.0, 62.0, 82.0, 90.0],
        header_size=7.8,
        body_size=7.3,
    )


def build_slide_14(b: SlideOpsBuilder) -> None:
    n = 14
    b.card_panel(n, 22.0, 68.0, 676.0, 132.0, "Vòng lặp Cổng 4–5 & Kiểm toán 2 lớp", tag="Cổng 4–5", tag_variant="ai")
    b.flow_node(n, 28.0, 91.0, 96.0, 54.0, "Cổng 4A · Triage", "Rubric 0–3 · Cache\nLỗi → sang Extract", variant="ai", badge="AI 2", title_size=6.8, body_size=5.6)
    b.flow_node(n, 28.0, 160.0, 96.0, 33.0, "Dừng sớm (Grade 0)", "0 Extract · 0 lỗi cổng", variant="stop", title_size=6.3, body_size=5.4)
    b.flow_node(n, 140.0, 91.0, 92.0, 54.0, "Đoạn 240 ký tự", "Mã s0.p0...\nCụm ≤ 3 bài", variant="rule", title_size=6.8, body_size=5.6)
    b.flow_node(n, 248.0, 91.0, 108.0, 54.0, "Cổng 4B · Extract", "Dynamic Strict JSON\nTắt toàn bộ tool", variant="ai", badge="AI 3", title_size=6.8, body_size=5.6)
    b.flow_node(n, 372.0, 91.0, 108.0, 54.0, "Cổng 5A · Audit L1", "Đổi vạn/ức · Phủ 100%\nNgoại ngữ ≤ 20%", variant="rule", badge="Quy tắc", title_size=6.8, body_size=5.6)
    b.flow_node(n, 496.0, 91.0, 104.0, 54.0, "Cổng 5B · Verifier L2", "Chấm 7 nhãn lỗi\nKiểm ngược chứng cứ", variant="ai", badge="AI 4", title_size=6.8, body_size=5.6)
    b.flow_node(n, 616.0, 91.0, 76.0, 54.0, "Map SHA-256", "Từ điển chuẩn\nVào Cổng 6–7", variant="pass", badge="Đạt", title_size=6.5, body_size=5.4)

    b.flow_node(n, 372.0, 160.0, 228.0, 33.0, "Gom lỗi L1 + L2 → Tự sửa ≤ 1 lần", "Vẫn trượt → Giữ tin (cộng vào tỷ lệ lỗi Gate)", variant="decision", title_size=6.5, body_size=5.5)

    b.arrow(n, [(76.0, 145.0), (76.0, 160.0)], color_key="stop")
    b.arrow(n, [(124.0, 118.0), (140.0, 118.0)], color_key="pass")
    b.arrow(n, [(232.0, 118.0), (248.0, 118.0)], color_key="blue")
    b.arrow(n, [(356.0, 118.0), (372.0, 118.0)], color_key="teal")
    b.arrow(n, [(480.0, 118.0), (496.0, 118.0)], color_key="blue")
    b.arrow(n, [(600.0, 118.0), (616.0, 118.0)], color_key="pass")
    b.arrow(n, [(426.0, 145.0), (426.0, 160.0)], color_key="stop")
    b.arrow(n, [(548.0, 145.0), (548.0, 160.0)], color_key="stop")
    b.arrow(n, [(372.0, 176.5), (318.0, 176.5), (318.0, 145.0)], color_key="gold", label="Sửa ≤1", label_pos=(332.0, 168.0))

    by = b.card_panel(n, 22.0, 206.0, 676.0, 176.0, "Đặc tả Hợp đồng AI 4 Bước", tag="Tools = rỗng · Strict Schema", tag_variant="ai")
    b.styled_table(
        n,
        30.0,
        by + 3.0,
        660.0,
        142.0,
        ["Bước AI", "Đầu vào", "Hành vi & Quy tắc", "Output Schema & Cổng"],
        [
            ["AI 1 · Nhúng\nBAAI/bge-m3", "≤ 8.000 ký tự ứng viên (0% AI).", "Vector hóa 5 ngôn ngữ · gộp sự kiện (cos ≥ 0,88, 30d) & tính MMR.", "1.024d kiểm cứng chiều · local CPU · 0 gửi kho thô ra ngoài."],
            ["AI 2 · Triage\ngpt-5.4-mini", "6.000 ký tự đầu + Rubric 0–3 (cách ly).", "Chặn sớm lạc đề · chỉ chấm 0 khi chắc chắn · phân vân 0/1 → 1.", "{điểm 0–3, lý do} (≤300 tok) · 0 dừng sớm · lỗi đẩy sang Extract."],
            ["AI 3 · Extract\ngpt-5.4-mini", "≤ 3 bài / 24k ký tự (đoạn 240 sX.pY).", "Tóm tắt ≤ 3 câu · 1 chiều, 0–3 chủ đề · 7 loại số · mâu thuẫn ≥ 2 URL · 1 mã sX.pY/câu.", "Schema enum + regex (≤2.500 tok) · thiếu ghi [Chưa có thông tin]."],
            ["AI 4 · Verifier\n+ Gemini", "Bảng đoạn gốc + nháp; Gemini lô ≤ 20 cụm.", "Verifier chấm theo 7 nhãn lỗi · Dịch chạy sau Gate, giữ Snapshot gốc.", "Bảng kiểm + kiểm ngược chứng cứ · sửa ≤ 1, trượt giữ tin."],
        ],
        [86.0, 138.0, 248.0, 188.0],
        header_size=7.3,
        body_size=6.6,
    )


def build_slide_15(b: SlideOpsBuilder) -> None:
    n = 15
    b.card_panel(n, 22.0, 68.0, 676.0, 178.0, "Cổng 6 → Cổng 7 → Dịch Hậu kiểm → Snapshot", tag="Publish Gate", tag_variant="pass")
    b.flow_node(n, 28.0, 102.0, 84.0, 74.0, "Tin đã kiểm toán", "Theo từng Lĩnh vực", variant="store", title_size=7.0, body_size=6.0)
    b.flow_node(n, 128.0, 98.0, 104.0, 82.0, "Cổng 6 · Top 10", "Grade ≥ 2 · ≤ 14d\nMMR λ = 0,7\nTối đa 3 tin / chiều", variant="rule", badge="0% LLM", title_size=6.9, body_size=5.8)
    b.flow_node(n, 248.0, 98.0, 114.0, 82.0, "Cổng 7 · Publish Gate", "1. ≥1 tin · 2. Lỗi <10%\n3. ≥3/4 luồng (42d)\n4. 100% link gốc", variant="decision", badge="Khóa Scope", title_size=6.9, body_size=5.8)
    b.flow_node(n, 248.0, 196.0, 114.0, 40.0, "KHÔNG ĐẠT: Giữ kỳ cũ", "Ghi lý do · Chặn ghi đè", variant="stop", title_size=6.6, body_size=5.6)
    b.flow_node(n, 384.0, 102.0, 100.0, 74.0, "Dịch & Hậu kiểm", "Cụm CJK sót\nBảo toàn số/URL", variant="ai", badge="Gemini", title_size=6.9, body_size=5.8)
    b.flow_node(n, 500.0, 102.0, 88.0, 74.0, "Lập chỉ mục RAG", "BGE-M3 + Chunk\nChỉ Snapshot đạt", variant="rule", title_size=6.9, body_size=5.8)
    b.flow_node(n, 604.0, 98.0, 88.0, 82.0, "Con trỏ Snapshot", "Dashboard · Excel\nEmail · RAG", variant="pass", badge="Bất biến", title_size=6.9, body_size=5.8)

    b.arrow(n, [(112.0, 139.0), (128.0, 139.0)], color_key="teal")
    b.arrow(n, [(232.0, 139.0), (248.0, 139.0)], color_key="gold")
    b.arrow(n, [(305.0, 180.0), (305.0, 196.0)], color_key="stop", label="Trượt", label_pos=(305.0, 186.0))
    b.arrow(n, [(362.0, 139.0), (384.0, 139.0)], color_key="pass", label="Đạt")
    b.arrow(n, [(484.0, 139.0), (500.0, 139.0)], color_key="teal")
    b.arrow(n, [(588.0, 139.0), (604.0, 139.0)], color_key="pass")

    cards = [
        ("Cổng xuất bản cô lập", "Scoped Gate", "pass", "Xét từng lĩnh vực độc lập dưới khóa đồng bộ; chặn kỳ chạy bù cũ ghi đè kỳ mới."),
        ("Dịch hậu kiểm định lượng", "Post-Audit", "ai", "Khớp số sau quy đổi bậc 만/억, ngày, tiền tệ, URL, phủ định và CJK còn sót."),
        ("Snapshot bất biến", "Immutable", "store", "Dịch giao diện không sửa văn bản gốc và bằng chứng trích dẫn trong Snapshot."),
        ("Sổ cái gửi chống trùng", "Ledger", "decision", "Tối đa 1 email/tuần; danh sách người nhận chỉ đọc từ biến môi trường."),
    ]
    cx = 22.0
    for title, tag, tv, desc in cards:
        by = b.card_panel(n, cx, 256.0, 161.5, 124.0, title, tag=tag, tag_variant=tv)
        b.textbox(n, desc, cx + 6.0, by + 4.0, 149.5, 78.0, font_size=8.0, color="#334155", line_spacing=118)
        cx += 171.5


def build_slide_16(b: SlideOpsBuilder) -> None:
    n = 16
    by = b.card_panel(n, 22.0, 68.0, 422.0, 312.0, "Tham số & Ngân sách Pipeline", tag="Config-driven", tag_variant="neutral")
    b.styled_table(
        n,
        28.0,
        by + 4.0,
        410.0,
        274.0,
        ["Thành phần", "Ngưỡng kỹ thuật cấu hình"],
        [
            ["Thu thập", "120p/lượt · 16 luồng · ≤ 200 bài/nguồn · 1 req/2s · 403 dừng · 429×3 · AI Thứ Hai 01:00."],
            ["Lọc & Gộp", "≥ 200 ký tự · ≤ 42d · 129 từ khóa (4 nhóm) · BGE-M3 (8k ký tự), cos ≥ 0,88 (30d), Jaccard ≥ 0,80."],
            ["Đóng gói", "60 cụm/scope · ≤ 3 bài trong 24k ký tự · đoạn 240 · trần 810 req / 10 USD / 60s."],
            ["AI & Dịch", "Triage (6k, 300t) · Extract 5.4-mini (2,5k t, 7 số liệu, 5 lý do, ngoại ≤ 20%) · Verifier 7 nhãn (≤1 sửa) · Gemini lô 20."],
            ["Rank & Gate", "0,70R+0,15F+0,15S−P · Top 10 (R≥2, ≤14d, MMR 0,7) · Gate (≥1, lỗi <10%, ≥3/4 luồng, 100% link) · 4 sheet."],
        ],
        [88.0, 322.0],
        header_size=7.8,
        body_size=7.4,
    )

    by1 = b.card_panel(n, 454.0, 68.0, 244.0, 198.0, "Gói Lĩnh vực (Domain Pack)", tag="0 rẽ nhánh", tag_variant="pass")
    b.textbox(
        n,
        "4 lĩnh vực cấu hình độc lập:\n• 4 chiều & 7 chủ đề chuẩn.\n• Từ khóa 5 ngôn ngữ & cụm loại trừ.\n• Từ điển thuật ngữ chuẩn (glossary).\n• Thang Rubric 0–3 & loại trừ chéo.",
        462.0,
        by1 + 6.0,
        228.0,
        158.0,
        font_size=8.6,
        color="#334155",
        line_spacing=130,
    )
    by2 = b.card_panel(n, 454.0, 276.0, 244.0, 104.0, "Adapter & Pre-flight Reserve", tag="Đa provider", tag_variant="ai")
    b.textbox(
        n,
        "Model AI, dịch và embedding chọn qua môi trường; dự trữ ngân sách chi phí trước khi gọi mạng.",
        462.0,
        by2 + 6.0,
        228.0,
        66.0,
        font_size=8.5,
        color="#334155",
        line_spacing=125,
    )


def build_slide_17(b: SlideOpsBuilder) -> None:
    n = 17
    b.card_panel(n, 22.0, 68.0, 676.0, 178.0, "RAG Chỉ đọc trên Snapshot + Rào chắn 0 LLM", tag="Read-Only RAG", tag_variant="ai")
    b.flow_node(n, 28.0, 102.0, 68.0, 68.0, "Câu hỏi", "≤ 1.000 ký tự", variant="store", title_size=7.0, body_size=6.0)
    b.flow_node(n, 110.0, 96.0, 104.0, 80.0, "1. Guard & Che PII", "Ẩn email/SĐT/CCCD\nChặn ngoài phạm vi\nTách phủ định", variant="rule", badge="0 LLM", title_size=6.8, body_size=5.8)
    b.flow_node(n, 232.0, 96.0, 104.0, 80.0, "2. Lệnh xác định?", "Theo dõi · Danh mục\nthực thể chuẩn", variant="decision", title_size=6.8, body_size=5.8)
    b.flow_node(n, 232.0, 194.0, 104.0, 42.0, "Human-in-the-Loop", "Chỉ ghi DB khi bấm", variant="pass", title_size=6.5, body_size=5.5)
    b.flow_node(n, 356.0, 96.0, 112.0, 80.0, "3. Router & Hybrid", "BGE-M3 + BM25 → RRF\nRải đa quốc gia (40)\nBù số hạng 9–20", variant="ai", badge="AI 1 + Code", title_size=6.7, body_size=5.7)
    b.flow_node(n, 482.0, 96.0, 104.0, 80.0, "4. Writer & Audit 2L", "Bù số → Quy tắc\nAI Verifier từng câu\nSửa ≤1 / Cắt câu lỗi", variant="ai", badge="AI 2–4", title_size=6.7, body_size=5.7)
    b.flow_node(n, 598.0, 96.0, 94.0, 80.0, "5. Tổng hợp & Mục", "Chủ thể · Nhận định\nChưa xác minh\nMẫu dự phòng", variant="pass", badge="Đáp án", title_size=6.7, body_size=5.7)

    b.arrow(n, [(96.0, 136.0), (110.0, 136.0)], color_key="teal")
    b.arrow(n, [(214.0, 136.0), (232.0, 136.0)], color_key="pass")
    b.arrow(n, [(284.0, 176.0), (284.0, 194.0)], color_key="pass", label="Có", label_pos=(284.0, 184.0))
    b.arrow(n, [(336.0, 136.0), (356.0, 136.0)], color_key="blue", label="Hỏi")
    b.arrow(n, [(468.0, 136.0), (482.0, 136.0)], color_key="blue")
    b.arrow(n, [(586.0, 136.0), (598.0, 136.0)], color_key="pass")

    pillars = [
        ("Rào chắn & Che PII", "0 LLM", "pass", "Chỉ đọc Snapshot đạt Gate; ẩn email/SĐT/CCCD trước LLM, không lưu nguyên văn hội thoại."),
        ("Truy xuất lai đa ngữ", "Rải đa nước", "ai", "BGE-M3 + BM25 (CJK 2-gram) qua RRF; rải đều 40 tin đầu & bù ≤ 12 số liệu hạng 9–20."),
        ("Kiểm toán 2 lớp", "Chống ảo giác", "ai", "Bù nguồn thiếu số → quy tắc (만/억, ngoại ngữ, từ cấm) → AI Verifier → cắt riêng câu lỗi."),
        ("Bố cục & Lệnh 0 LLM", "Human-in-Loop", "rule", "Tách mục chủ thể · Nhận định · Chưa xác minh; lệnh theo dõi/danh mục chỉ ghi khi bấm nút."),
    ]
    cx = 22.0
    for title, tag, tv, desc in pillars:
        by = b.card_panel(n, cx, 256.0, 161.5, 124.0, title, tag=tag, tag_variant=tv)
        b.textbox(n, desc, cx + 6.0, by + 4.0, 149.5, 78.0, font_size=7.9, color="#334155", line_spacing=118)
        cx += 171.5


def build_slide_18(b: SlideOpsBuilder) -> None:
    n = 18
    by = b.card_panel(n, 22.0, 68.0, 676.0, 312.0, "Đặc tả Hợp đồng AI Chatbot (4 Chặng)", tag="Tools = rỗng · Cách ly web", tag_variant="ai")
    b.styled_table(
        n,
        28.0,
        by + 4.0,
        664.0,
        276.0,
        ["Chặng AI", "Đầu vào", "Hành vi & Luật bắt buộc", "Output Schema & Hậu kiểm"],
        [
            ["Lượt AI 1\nRouter (5.4-mini)", "Câu hỏi che PII (≤ 1k) + 6 lượt phiên + hồ sơ.", "Phân loại 8 ý định · rút bộ lọc · viết lại truy vấn độc lập · rút sở thích (cấm y tế/PII).", "JSON (≤ 400 tok) · Nhánh đếm/xu hướng/báo cáo chạy công thức 0 LLM."],
            ["Chặng 0 LLM\nTruy xuất & Gói", "Bộ lọc + truy vấn trên Snapshot đã Gate.", "BGE-M3 + BM25 → RRF (Top 20→8, rải 40 tin đa nước) · đoạn ≤ 240 + bù ≤ 12 số liệu hạng 9–20.", "Ngữ cảnh gán mã (s1, c1, f1...) trong 16k + 3k ký tự làm enum khóa Lượt 2."],
            ["Lượt AI 2\nWriter (5.4-mini)", "Hỏi + ngữ cảnh gán mã + từ điển (khối cách ly).", "Gắn ≥ 1 mã/câu · tách giờ đặt/phục vụ, ngày đăng/ra mắt, giá gốc/phụ phí · 5 vai trò.", "JSON Schema khóa cứng enum mã cho từng câu + cờ (≤ 1.500 tok)."],
            ["Lượt AI 3–4\nVerifier + Rule", "Nháp từng câu kèm mục trích dẫn.", "Quy tắc: bù nguồn (≤ 2), kiểm số/만/억, ngoại ≤ 20% · Verifier chấm 5 nhãn lỗi.", "Bảng kiểm từng câu · sửa ≤ 1 · trượt cắt riêng câu lỗi · rỗng dùng dự phòng (≤ 3 tin)."],
        ],
        [104.0, 146.0, 236.0, 178.0],
        header_size=8.2,
        body_size=7.9,
    )


def build_slide_19(b: SlideOpsBuilder) -> None:
    n = 19
    by = b.card_panel(n, 22.0, 68.0, 368.0, 312.0, "Thông số Runtime & Hạn mức", tag="CPU Local RAG", tag_variant="neutral")
    b.styled_table(
        n,
        28.0,
        by + 4.0,
        356.0,
        274.0,
        ["Thông số", "Cấu hình (27/11/2026)"],
        [
            ["Model", "gpt-5.4-mini (t=0, tắt lưu API & suy luận) · Schema 400t (8 ý định) / 1.500t (5 vai trò)."],
            ["Chunk", "1.000 VI/EN · 500 KO · 400 ZH/JA · BAAI/bge-m3 1.024d CPU local."],
            ["Truy xuất", "BM25 (1,2/0,75) + Cosine → RRF (60) · Top 20→8 (≤240, ≤3/bài) · 16k+3k · rải 40 tin."],
            ["Dự phòng", "Đơn tin bù ≤ 2 câu + ≤ 2 số liệu · mẫu dự phòng ≤ 3 tin · ngoại ngữ ≤ 20%."],
            ["Hạn mức", "Hỏi ≤ 1k · 6 lượt · log 30d · 8 lượt · 0,10$/câu · 3$/ngày · 300/ngày · sửa ≤ 1."],
        ],
        [76.0, 280.0],
        header_size=7.8,
        body_size=7.4,
    )

    by1 = b.card_panel(n, 400.0, 68.0, 298.0, 148.0, "Đang BẬT mặc định", tag="Active 27/11", tag_variant="pass", bg="#F6FEF9", stroke="#86EFAC")
    b.textbox(
        n,
        "• Guardrails & che PII (0 LLM); Lệnh theo dõi/tra thực thể (≤ 10 câu chờ, 60d).\n• Rải đa quốc gia + Bổ sung số liệu hạng 9–20 & biến động tuần.\n• Bố cục mục (Nhận định · Chưa xác minh), ngày dd/mm/yyyy, truy vết đơn tin.",
        408.0,
        by1 + 4.0,
        282.0,
        112.0,
        font_size=8.2,
        color="#1E4630",
        line_spacing=125,
    )

    by2 = b.card_panel(n, 400.0, 224.0, 298.0, 156.0, "Đang TẮT (Chờ chuẩn)", tag="12 công cụ sẵn", tag_variant="stop", bg="#FFF8F9", stroke="#FDA4AF")
    b.textbox(
        n,
        "• Read-Only Agent: 12 công cụ đọc trên Snapshot (tìm/chi tiết, báo cáo, kiểm chứng, số liệu, biến động, so sánh, dòng thời gian, luồng, đếm, câu mở), trần 6 lượt / 6k.\n• Lập kế hoạch câu ghép (≤ 4 phần), trả lời thích ứng, sinh biểu đồ, lọc tập trung & suy luận viết.",
        408.0,
        by2 + 4.0,
        282.0,
        122.0,
        font_size=8.1,
        color="#5E2334",
        line_spacing=122,
    )


def build_slide_20(b: SlideOpsBuilder) -> None:
    n = 20
    by = b.card_panel(n, 22.0, 68.0, 344.0, 312.0, "Công thức Xếp hạng & MMR", tag="Duyệt MVP 10/11", tag_variant="ai")
    b.bordered_box(n, 30.0, by + 4.0, 328.0, 26.0, fill="#EFF6FF", stroke="#93C5FD", border=0.9, rounded=True)
    b.textbox(n, "D(i, s, t) = 0,70·R + 0,15·F + 0,15·S − P", 34.0, by + 4.0, 320.0, 26.0, font_size=10.2, bold=True, color="#1E3A8A", alignment="center", content_alignment="MIDDLE")

    boxes = [
        ("Liên quan (R)", "R = điểm_rubric / 3", "+1 bậc tăng +0,233 điểm D", 30.0, 126.0),
        ("Độ mới (F · bán rã 14d)", "F = 2^(−tuổi_ngày / 14)", "Thiếu ngày gắn F = 0 (giữ cờ)", 198.0, 126.0),
        ("Nguồn độc lập (S · bão hòa 5)", "S = min(1, ln(1+n)/ln 6)", "Đã loại seeding/đăng lại", 30.0, 200.0),
        ("Phạt (P · giữ nguyên tin)", "P = 0,07·I(C) + 0,21·I(Cờ xấu)", "Hạ ~1 bậc R nếu quảng cáo/kiêng", 198.0, 200.0),
    ]
    for lbl, formula, note, bx, fy in boxes:
        b.bordered_box(n, bx, fy, 160.0, 66.0, fill="#F8FAFC", stroke="#CBD5E1", border=0.8, rounded=True)
        b.textbox(n, lbl, bx + 6.0, fy + 4.0, 148.0, 14.0, font_size=7.0, bold=True, color="#64748B")
        b.textbox(n, formula, bx + 6.0, fy + 19.0, 148.0, 22.0, font_size=8.4, bold=True, color="#0F172A", content_alignment="MIDDLE")
        b.textbox(n, note, bx + 6.0, fy + 43.0, 148.0, 18.0, font_size=6.8, color="#334155")

    b.bordered_box(n, 30.0, 274.0, 328.0, 38.0, fill="#F0FDFA", stroke="#5EEAD4", border=0.8, rounded=True)
    b.textbox(n, "Đa dạng Top 10: MMR(i) = 0,70·D(i) − 0,30·max cos(i, j)", 36.0, 276.0, 316.0, 34.0, font_size=8.0, bold=True, color="#115E59", alignment="center", content_alignment="MIDDLE")

    b.bordered_box(n, 30.0, 320.0, 328.0, 48.0, fill="#FFFBEB", stroke="#FCD34D", border=0.8, rounded=True)
    b.textbox(n, "Ngưỡng Top 10 (≤ 10 tin/scope, ≤ 3/chiều): Grade ≥ 2, có tiêu đề, tuổi ≤ 14 ngày.", 38.0, 324.0, 312.0, 40.0, font_size=7.9, color="#78350F", content_alignment="MIDDLE", line_spacing=115)

    b.bar_chart(
        n,
        376.0,
        68.0,
        322.0,
        312.0,
        "Biên độ tác động cực đại lên điểm D",
        ["+1 bậc R", "Nguồn 1→5", "Mới 14→0d", "Phạt C", "Phạt Xấu"],
        [0.233, 0.092, 0.075, -0.070, -0.210],
        y_min=-0.25,
        y_max=0.28,
        bar_label="Biên độ ΔD",
        bar_colors=["#1D4ED8", "#0D9488", "#0284C7", "#D97706", "#E11D48"],
        decimals=3,
    )


def build_slide_21(b: SlideOpsBuilder) -> None:
    n = 21
    b.bordered_box(n, 22.0, 68.0, 676.0, 22.0, fill="#F1F5F9", stroke="#CBD5E1", border=0.8, rounded=True)
    b.textbox(
        n,
        "Tập đánh giá E5 (12/11): 843 mục tin–scope · 43 danh sách tuần × scope (11 tuần, 4 scope), trước MMR, nhãn llm_proxy listwise.",
        30.0,
        68.0,
        660.0,
        22.0,
        font_size=7.9,
        bold=True,
        color="#1E3A8A",
        content_alignment="MIDDLE",
    )

    b.bar_chart(
        n,
        22.0,
        96.0,
        332.0,
        214.0,
        "Chất lượng xếp hạng: NDCG@10 vs P@5",
        ["Runtime 0.7", "0.6/0.2/0.2", "Chỉ R", "Base 0.4", "BRD V1"],
        [0.855, 0.854, 0.853, 0.842, 0.723],
        bars2=[0.750, 0.750, 0.760, 0.738, 0.584],
        y_min=0.50,
        y_max=0.92,
        bar_label="NDCG@10",
        bar2_label="P@5",
        bar1_color="#1D4ED8",
        bar2_color="#D97706",
        decimals=3,
    )
    b.bar_chart(
        n,
        366.0,
        96.0,
        332.0,
        214.0,
        "Max Regret (SE — thấp hơn tốt hơn)",
        ["0.6/0.2/0.2", "Runtime 0.7", "Chỉ R", "Base 0.4", "BRD V1"],
        [0.01, 0.98, 4.76, 6.23, 23.29],
        y_min=0.0,
        y_max=26.5,
        bar_label="Max Regret (SE)",
        bar_colors=["#15803D", "#0D9488", "#D97706", "#D97706", "#E11D48"],
        decimals=2,
        ref_line=(1.0, "Ngưỡng ổn định ≤ 1,0 SE", "#15803D"),
        ref_x_frac=0.02,
        ref_y_offset=132.0,
    )

    stats = [
        ("ERR@10", "0,657", "Base 0,644 · BRD V1 0,563", "#1D4ED8"),
        ("Pairwise Agreement", "84,3%", "364/432 cặp (Chỉ R 78,9%)", "#0D9488"),
        ("95% Bootstrap CI", "+0,004..+0,023", "ΔNDCG@10 dương hoàn toàn", "#15803D"),
        ("Zero@5 & α", "4,03 · α=0,64", "Chờ nhãn người chốt D3", "#D97706"),
    ]
    cx = 22.0
    for sname, sval, sbot, accent in stats:
        b.bordered_box(n, cx, 316.0, 161.5, 64.0, fill="#FFFFFF", stroke="#CBD5E1", border=1.0, rounded=True)
        b.shape(n, "RECTANGLE", cx, 316.0, 161.5, 3.0, background_color=accent)
        b.textbox(n, sname, cx + 8.0, 321.0, 145.5, 13.0, font_size=7.4, bold=True, color="#64748B")
        b.textbox(n, sval, cx + 8.0, 334.0, 145.5, 24.0, font_size=13.5 if len(sval) < 12 else 11.5, bold=True, color="#0F172A", content_alignment="MIDDLE")
        b.textbox(n, sbot, cx + 8.0, 359.0, 145.5, 16.0, font_size=7.0, color="#475569", content_alignment="MIDDLE")
        cx += 171.5


def build_slide_22(b: SlideOpsBuilder) -> None:
    n = 22
    b.bar_chart(
        n,
        22.0,
        68.0,
        676.0,
        148.0,
        "Chỉ số chứng thực vận hành & độ phủ hệ thống (%, cập nhật 27/11/2026)",
        ["Link Cov", "Date Cov", "URL Integ", "Quote Match", "RAG Index", "Pytest", "Dịch VI", "Full Supp*", "Gate Lịch sử"],
        [100.0, 97.5, 100.0, 100.0, 100.0, 99.8, 96.97, 50.0, 33.7],
        y_min=0.0,
        y_max=114.0,
        bar_label="Tỷ lệ đạt (%)",
        bar_colors=["#15803D", "#0D9488", "#15803D", "#15803D", "#15803D", "#15803D", "#0284C7", "#D97706", "#1D4ED8"],
        decimals=1,
        suffix="%",
    )

    b.card_panel(n, 22.0, 224.0, 422.0, 156.0, "Publish Gate thực tế 4d749cac & Langfuse Audit", tag="24/11", tag_variant="pass")
    b.flow_node(n, 28.0, 268.0, 102.0, 74.0, "Lượt 4d749cac", "(24/11 · 4/4 luồng)\n100% liên kết gốc", variant="store", badge="Snapshot", title_size=7.0, body_size=6.0)
    scope_rows = [
        ("Ở cữ: lỗi 0,0% → Xuất bản (26)", "pass", 248.0),
        ("CSSS: lỗi 4,0% → Xuất bản (216)", "pass", 279.0),
        ("Thai sản: lỗi 4,2% → Xuất bản (68)", "pass", 310.0),
        ("IVF: lỗi 17,2% → Giữ kỳ cũ (96)", "stop", 341.0),
    ]
    for txt, var, ry in scope_rows:
        b.flow_node(n, 146.0, ry, 162.0, 26.0, txt, "", variant=var, title_size=6.6, align="left")
        b.arrow(n, [(130.0, 305.0), (138.0, 305.0), (138.0, ry + 13.0), (146.0, ry + 13.0)], color_key="pass" if var == "pass" else "stop", weight=1.0)
    b.flow_node(n, 316.0, 262.0, 122.0, 94.0, "Langfuse Audit (20/11)", "44/44 trace hợp lệ\n0/384 rò rỉ payload\n1.550/1.550 Quote 100%", variant="rule", badge="Bảo mật", title_size=6.8, body_size=6.0)

    by = b.card_panel(n, 454.0, 224.0, 244.0, 156.0, "Giảm Lỗi AI & Kiểm toán", tag="1.149/1.151 Pytest", tag_variant="pass")
    b.textbox(
        n,
        "• Lỗi LLM v9 → v16: 47,6%/52% → 4,3%/12% (v11 Schema) → 0,0%–4,2% ở 3 scope đạt (v16).\n• Lượt 4d749cac: Loại sớm 26 Triage, sửa đạt 27, giữ 22/163 lượt (chặn IVF 17,2%).\n• Kiểm thử 27/11: 1.149/1.151 đạt · mypy 119 tệp · RAG phủ 3.811/3.811 (4.202 chunks).",
        462.0,
        by + 4.0,
        228.0,
        122.0,
        font_size=7.9,
        color="#334155",
        line_spacing=120,
    )


def build_slide_23(b: SlideOpsBuilder) -> None:
    n = 23
    b.bar_chart(
        n,
        22.0,
        68.0,
        332.0,
        222.0,
        "Golden 32 câu (chat-v23, GPT-5.4 mini — %)",
        ["Faithful", "Correct", "URL Cov", "Instruct", "Compl.", "Relev", "Cite P", "Concise"],
        [100.0, 100.0, 100.0, 100.0, 98.44, 97.14, 95.69, 87.62],
        y_min=75.0,
        y_max=107.0,
        bar_label="Golden v23 (%)",
        bar_colors=["#15803D", "#15803D", "#15803D", "#15803D", "#0D9488", "#0284C7", "#1D4ED8", "#D97706"],
        decimals=1,
        suffix="%",
    )
    b.bar_chart(
        n,
        366.0,
        68.0,
        332.0,
        222.0,
        "30 câu Kho thật: Completeness vs Correctness (%)",
        ["V12 (4o)", "V15 (4o L2)", "V15 (5.4 Rt)", "V15 (5.4 Ag*)"],
        [66.67, 85.0, 83.33, 83.33],
        bars2=[93.55, 100.0, 97.92, 92.45],
        y_min=50.0,
        y_max=108.0,
        bar_label="Completeness (%)",
        bar2_label="Correctness (%)",
        bar1_color="#1D4ED8",
        bar2_color="#D97706",
        decimals=1,
        suffix="%",
        bar_val_suffix="",
    )

    by1 = b.card_panel(n, 22.0, 298.0, 332.0, 82.0, "Golden v23 (vs v22)", tag="UCR = 0%", tag_variant="pass")
    b.textbox(
        n,
        "Groundedness 100% · Cite Recall 100% · Focused 90,63% · Tách mâu thuẫn 4/4 · 2,09 req/câu · 137,9 token TB.",
        30.0,
        by1 + 5.0,
        316.0,
        46.0,
        font_size=8.3,
        color="#334155",
        line_spacing=120,
    )
    by2 = b.card_panel(n, 366.0, 298.0, 332.0, 82.0, "Kho thật & Nâng cấp 27/11", tag="facts-v1+sec-v2", tag_variant="ai")
    b.textbox(
        n,
        "Fact Coverage: 66,7% → 90,9% (30/33) · U01: 7 → 19 nguồn (12 số liệu) · Retrieval (49 câu): Intent 98%, Hit@20 91,3%.",
        374.0,
        by2 + 5.0,
        316.0,
        46.0,
        font_size=8.3,
        color="#334155",
        line_spacing=120,
    )


def build_slide_24(b: SlideOpsBuilder) -> None:
    n = 24
    b.bar_chart(
        n,
        22.0,
        68.0,
        332.0,
        312.0,
        "Trước vs Sau nâng cấp Trợ lý 26–27/11 (%)",
        ["Unseen Int", "Unseen Tgt", "Neg Safe", "Guard Acc", "Fact Code", "A/B Prompt"],
        [70.0, 55.6, 12.5, 75.0, 66.7, 66.7],
        bars2=[100.0, 100.0, 100.0, 100.0, 90.5, 44.4],
        y_min=0.0,
        y_max=114.0,
        bar_label="Trước đó (%)",
        bar2_label="Sau nâng cấp (%)",
        bar1_color="#64748B",
        bar2_color="#1D4ED8",
        decimals=1,
        suffix="%",
        bar_val_suffix="",
    )

    b.card_panel(n, 366.0, 68.0, 332.0, 312.0, "Quyết định Bật / Tắt bằng A/B", tag="26–27/11", tag_variant="ai")
    b.flow_node(
        n,
        372.0,
        94.0,
        306.0,
        42.0,
        "Kiểm chứng Tổng hợp 26–27/11/2026",
        "1.149/1.151 Pytest · E0–E8 Golden & Kho thật · Đấu A/B Terminal",
        variant="store",
        title_size=7.4,
        body_size=6.3,
    )
    b.flow_node(
        n,
        372.0,
        152.0,
        306.0,
        104.0,
        "ĐÃ BẬT & DEPLOY (27/11: chat-v23+facts-v1+sections-v2)",
        "• Composer: giữ số & link 32/32 · lỗi ngày ISO 19 → 0\n• Guard 8/8 (0,013 ms) · Lệnh 0 LLM Unseen 20/20 (15 ms)\n• story_facts 90,9% (0$) · facts-v1 đẩy U01: 7 → 19 nguồn\n• Bố cục sections-v2 + Rải đều đa quốc gia trong 40 tin đầu",
        variant="pass",
        badge="Triển khai",
        title_size=7.0,
        body_size=6.5,
        align="left",
    )
    b.flow_node(
        n,
        372.0,
        268.0,
        306.0,
        104.0,
        "KIÊN QUYẾT GIỮ TẮT (Trượt ngưỡng A/B 26–27/11)",
        "• behavior_enabled: Fact Coverage tụt 12/27 · chi +26%\n• focused_retrieval: Câu S03 tụt 7 → 2–4 nguồn\n• gpt-5.5 Writer: Đắt gấp 4–10× ($0,04–0,12/câu) · lỗi U01\n• reasoning=low: 37–453 tok · làm câu khác mỏng & lộ ID\n• Read-Only Agent (5.4*) / Adaptive Planner / Visuals",
        variant="stop",
        badge="Chờ E8",
        title_size=7.0,
        body_size=6.4,
        align="left",
    )
    b.arrow(n, [(525.0, 136.0), (525.0, 152.0)], color_key="pass")
    b.arrow(n, [(678.0, 115.0), (688.0, 115.0), (688.0, 320.0), (678.0, 320.0)], color_key="stop")


def build_slide_25(b: SlideOpsBuilder) -> None:
    n = 25
    b.bar_chart(
        n,
        22.0,
        68.0,
        332.0,
        218.0,
        "Độ trễ trước tối ưu 26/11: p50 vs p95 (giây)",
        ["Health", "BGE-M3", "Snap PG", "Excel", "Gold v23", "Live 5.4*", "Live 4o*"],
        [0.044, 0.085, 0.19, 3.98, 3.61, 19.37, 23.90],
        bars2=[0.045, 0.354, 0.461, 3.98, 11.26, 28.09, 30.80],
        y_min=0.0,
        y_max=36.0,
        bar_label="p50 (giây)",
        bar2_label="p95 (giây)",
        bar1_color="#1D4ED8",
        bar2_color="#E11D48",
        decimals=1,
        compact_decimals=True,
    )
    b.bar_chart(
        n,
        366.0,
        68.0,
        332.0,
        218.0,
        "Bộ nhớ RAM 4 Container Docker (26/11 — MiB)",
        ["BGE-M3 (idle)", "Dashboard", "Pipeline", "PostgreSQL"],
        [1022.0, 782.0, 361.0, 232.0],
        y_min=0.0,
        y_max=1200.0,
        bar_label="RAM thực tế (MiB)",
        bar_colors=["#1D4ED8", "#0284C7", "#0D9488", "#64748B"],
        decimals=0,
    )

    by1 = b.card_panel(n, 22.0, 294.0, 332.0, 86.0, "Tối ưu Chatbot Dashboard (26–27/11)", tag="7–8s → 0s", tag_variant="pass", bg="#F6FEF9", stroke="#86EFAC")
    b.textbox(
        n,
        "Cache key chung: 2,2s → 0,25s · Đọc lại 3.811 dòng: 7–8s → 0s · Còn lại: gọi LLM 5,7–14,8s (crawl 70 nguồn 7,7p).",
        30.0,
        by1 + 5.0,
        316.0,
        50.0,
        font_size=8.2,
        color="#1E4630",
        line_spacing=120,
    )
    by2 = b.card_panel(n, 366.0, 294.0, 332.0, 86.0, "Chi phí AI DB (26/11) & Đơn giá", tag="60,21 USD", tag_variant="ai")
    b.textbox(
        n,
        "60,21 USD (Pipeline 59,22 · Dịch 0,67 · Chat 0,30) + A/B ~2,72 USD · Giá/1M tok: 5.4-mini $0,75/$4,50 · 5.5 $5/$30.",
        374.0,
        by2 + 5.0,
        316.0,
        50.0,
        font_size=8.2,
        color="#334155",
        line_spacing=120,
    )


def build_slide_26(b: SlideOpsBuilder) -> None:
    n = 26
    b.card_panel(n, 22.0, 68.0, 676.0, 312.0, "4 Phân hệ Chức năng Khép kín", tag="Sản phẩm", tag_variant="ai")
    b.flow_node(
        n,
        196.0,
        96.0,
        328.0,
        42.0,
        "HỆ THỐNG BC02 MARKET TRENDS",
        "(4 Phân hệ Khép kín từ Dữ liệu sạch đến Hành động)",
        variant="ai",
        title_size=9.5,
        body_size=7.0,
    )
    cols = [
        ("1. Đọc & Theo dõi Thị trường", "Đọc hàng ngày", "store",
         "• Tổng quan nhanh & Insight tuần\n• Xu hướng 8 tuần (% tỷ trọng)\n• Hồ sơ Chủ đề chi tiết\n• Số liệu chuẩn (Thực thể, E0–E4)\n• Tin & nguồn (lọc 4 chiều, ngăn chi tiết, đối chiếu gốc)"),
        ("2. Trợ lý Hỏi đáp & Cá nhân", "Hỏi đáp AI", "ai",
         "• Hỏi đáp RAG có trích dẫn ID & tách mâu thuẫn liên nguồn\n• Lệnh theo dõi / tra thực thể chạy 0 LLM (bấm xác nhận)\n• Tôi: Đa hồ sơ & Cập nhật vắng\n• Câu hỏi chờ tự kiểm sau publish"),
        ("3. Báo cáo & Tổng hợp", "Giao định kỳ", "pass",
         "• Xem trước Kỳ báo cáo & Email (.eml chuẩn hóa từ Snapshot)\n• Xuất Excel đa sheet (cùng Snapshot đã qua gate)\n• Bản tổng hợp & Chuẩn bị họp\n• Tóm tắt thị trường tuần"),
        ("4. Quản trị & Vận hành", "Vận hành / QC", "rule",
         "• Chạy Pipeline E2E có khóa DB\n• Kho bài đã cào (chỉ metadata, tuyệt đối 0 lộ toàn văn)\n• Kiểm tra Publish Gate & lỗi LLM\n• Sức khỏe luồng thông tin\n• Gợi ý thực thể mới chờ duyệt"),
    ]
    cx = 28.0
    for title, bdg, var, body in cols:
        b.flow_node(n, cx, 162.0, 160.0, 210.0, title, body, variant=var, badge=bdg, title_size=7.5, body_size=7.0, align="left")
        b.arrow(n, [(360.0, 138.0), (360.0, 150.0), (cx + 80.0, 150.0), (cx + 80.0, 162.0)], color_key="blue" if var == "ai" else ("pass" if var == "pass" else ("teal" if var == "rule" else "slate")))
        cx += 168.0


def build_slide_27(b: SlideOpsBuilder) -> None:
    n = 27
    shots = [
        ("screenshots/01_tong_quan.png", "1. Tổng quan nhanh", "406 tin · 4 scope · 14 nước · Insight +17đ"),
        ("screenshots/02_thi_truong.png", "2. Thị trường", "Lọc 4 chiều · Thẻ số liệu E2 · 2 nguồn"),
        ("screenshots/03_tin_nguon.png", "3. Tin & nguồn", "Chi tiết tin #1 · Tóm tắt Việt & bảng số"),
        ("screenshots/04_tro_ly.png", "4. Trợ lý (Hỏi đáp)", "3.811 tin xuất bản · 4 gợi ý & miễn trừ AI"),
        ("screenshots/05_bao_cao.png", "5. Báo cáo", "Gate giữ kỳ cũ IVF · Excel & .eml xem trước"),
        ("screenshots/06_van_hanh.png", "6. Vận hành hệ thống", "6 bước E2E (70 nguồn · 3/4 scope đạt)"),
    ]
    cw, ch = 218.0, 151.0
    gx, gy = 11.0, 10.0
    for idx, (rel_path, title, desc) in enumerate(shots):
        col = idx % 3
        row = idx // 3
        cx = 22.0 + col * (cw + gx)
        cy = 68.0 + row * (ch + gy)
        b.bordered_box(n, cx, cy, cw, ch, fill="#FFFFFF", stroke="#CBD5E1", border=1.0, rounded=True)
        tx, ty, tw, th = fit_image_box(rel_path, cx + 6.0, cy + 5.0, cw - 12.0, 104.0)
        b.images.append(ImagePlacement(b.slide_keys[n], n, rel_path, tx, ty, tw, th))
        b.shape(n, "RECTANGLE", cx + 6.0, cy + 112.0, cw - 12.0, 0.75, background_color="#E2E8F0")
        b.textbox(n, title, cx + 8.0, cy + 114.0, cw - 16.0, 16.0, font_size=8.2, bold=True, color="#0F172A", content_alignment="MIDDLE")
        b.textbox(n, desc, cx + 8.0, cy + 130.0, cw - 16.0, 18.0, font_size=7.0, color="#475569", content_alignment="TOP")


def build_slide_28(b: SlideOpsBuilder) -> None:
    n = 28
    b.card_panel(n, 22.0, 68.0, 676.0, 312.0, "Nền tảng 27/11 → 4 Chặng Go-Live", tag="Roadmap", tag_variant="pass")
    cols = [
        ("Nền tảng 27/11", "Hoàn thành", "pass",
         "• 70 nguồn · 18.584 thô\n• 100% Link & Quote\n• 96,97% VI · 100% RAG\n• Deploy facts-v1+sec-v2\n• Cache: 7–8s → 0s\n• 1.149/1.151 Pytest\n• 0/384 rò rỉ Langfuse"),
        ("1. Rà UI & Dữ liệu", "Ngay lập tức", "ai",
         "• Kiểm trực quan giao diện dashboard deploy 27/11\n• Sửa tin lịch sử Jinju (20만/160만 lệch 100×)\n• Cài lại editable .venv xanh 100% test cục bộ"),
        ("2. Latency & E1–E4", "Hiệu năng", "decision",
         "• Giảm vòng gọi model hạ p95 (hiện 5,7–14,8s)\n• Đo Fact Coverage mẫu mù\n• Mở rộng nguồn VI/ZH/TW & công nghệ"),
        ("3. Gán Nhãn Người", "Khối KD", "rule",
         "• E4 Recall bộ lọc ngoại tuyến\n• E5 Ranking sau MMR (thay llm_proxy α=0,64)\n• I8 200 cặp đa ngữ JA–KO\n• I7 30 câu chấm Khối KD"),
        ("4. Pilot & BO / DPO", "Go-Live", "store",
         "• Ổn định 2 kỳ tuần liên tiếp đạt Publish Gate\n• BO duyệt D2 (Excel) & D3 (trọng số ranking)\n• DPO chốt D4 & D5 (SMTP)"),
    ]
    cx = 28.0
    cw = 123.0
    gap = 12.0
    for idx, (title, bdg, var, body) in enumerate(cols):
        b.flow_node(n, cx, 96.0, cw, 276.0, title, body, variant=var, badge=bdg, title_size=7.4, body_size=7.1, align="left")
        if idx < len(cols) - 1:
            ckey = ["pass", "blue", "gold", "teal"][idx]
            b.arrow(n, [(cx + cw, 234.0), (cx + cw + gap, 234.0)], color_key=ckey)
        cx += cw + gap


def build_all_slides(slides: list[SlideMeta], changs: list[dict[str, str]]) -> SlideOpsBuilder:
    b = SlideOpsBuilder()
    for s in slides:
        if s.num >= 2:
            apply_standard_chrome(b, s, total_slides=len(slides))

    build_slide_1(b)
    build_slide_2(b, changs)
    build_slide_3(b)
    build_slide_4(b)
    build_slide_5(b)
    build_slide_6(b)

    build_eda_slide(
        b,
        7,
        "eda_charts/01_eda_data_funnel.png",
        "Phễu dữ liệu 104.521 URL → 18.584 bản thô → 406 snapshot",
        "eda_charts/06_eda_source_efficiency_top_sources.png",
        "Hiệu suất Yield (%) theo nguồn (66 nguồn có bài)",
        "Chất lượng Metadata (18.580 hiện hành)",
        "Sạch sau 03/11",
        "Thiếu tiêu đề 0,38% (70), thiếu ngôn ngữ 0%, trùng hash 47; thiếu ngày tập thô 36,58% (chủ yếu ở nhánh loại).",
        "Hiệu suất 4 Luồng nguồn",
        "Top sản lượng",
        "Baby News KR dẫn đầu số lượng (934, Yield 13,7%); Mamari QA (64%) & Bing News (67–73%) trúng cao nhất.",
    )
    build_eda_slide(
        b,
        8,
        "eda_charts/02_eda_text_length_languages.png",
        "Độ dài văn bản 5 ngôn ngữ trên 2.438 bài (p25 / p50 / p75)",
        "eda_charts/03_eda_market_scope_dimension.png",
        "Phân bố Thị trường (14 nước), Scope & Chiều thông tin",
        "Chênh lệch độ dài (2.438 bài)",
        "Chia chunk riêng",
        "Trung vị p50: EN 6.263 · VI 4.536 vs ZH 1.320 · KO 1.050 · JA 319 → cấu hình chunk ja/zh=400, ko=500, default=1.000.",
        "Lệch thị trường & Ngưỡng lọc",
        "Nhật–Hàn 79,3%",
        "43,9% bài Nhật dài 200–300 ký tự (sát ngưỡng 200); Nhật (199) + Hàn (123) chiếm 79,3% của 406 dòng snapshot.",
    )
    build_eda_slide(
        b,
        9,
        "eda_charts/04_eda_evidence_quality_relevance.png",
        "Mức bằng chứng E0–E4, số nguồn độc lập & Relevance",
        "eda_charts/05_eda_weekly_timeseries.png",
        "Diễn biến sản lượng 9 tuần (28/09–23/11)",
        "Nguồn độc lập & Bằng chứng",
        "94,8% chỉ 1 nguồn",
        "385/406 (94,8%) có 1 nguồn · E1=56,2%, E0=40,6%, E2=3,2% · 42,6% Grade 1 bị loại Top 10 · 48% gắn Cần kiểm tra.",
        "Biến động 9 Tuần",
        "Đổi sang tỷ trọng %",
        "Tin tuần nhảy 22 → 167 (09/11) do mở nguồn & backfill 7.805 bài → đổi thước đo xu hướng sang tỷ trọng (%) trong scope.",
    )

    build_slide_10(b)
    build_slide_11(b)
    build_slide_12(b)
    build_slide_13(b)
    build_slide_14(b)
    build_slide_15(b)
    build_slide_16(b)
    build_slide_17(b)
    build_slide_18(b)
    build_slide_19(b)
    build_slide_20(b)
    build_slide_21(b)
    build_slide_22(b)
    build_slide_23(b)
    build_slide_24(b)
    build_slide_25(b)
    build_slide_26(b)
    build_slide_27(b)
    build_slide_28(b)

    # Speaker notes on all 28 slides
    for s in slides:
        if s.num == 2:
            notes = (
                "• Mục đích trang Mục lục: Giúp người nghe nắm toàn cảnh lộ trình xây dựng sản phẩm BC02 Market Trends "
                "gồm 7 Chặng · 22 Bước (Bước 0 → Bước 21) trước khi đi sâu vào từng phần.\n"
                "• Mỗi chặng sau trả lời nút thắt của chặng trước: Bài toán đa ngôn ngữ (Chặng 1) → thu thập & đo kho thật bằng EDA (Chặng 2) "
                "→ lọc thô 0 USD & đóng gói (Chặng 3) → AI 4 bước & kiểm toán 2 lớp (Chặng 4) → Trợ lý RAG chỉ đọc (Chặng 5) "
                "→ thực nghiệm & A/B (Chặng 6) → demo thật & Go-Live (Chặng 7)."
            )
        else:
            notes = clean_markdown_text(s.notes_plain)
        b.add(s.num, {"op": "set-notes", "slide": b.slide_keys[s.num], "text": notes})

    return b


def validate_export(b: SlideOpsBuilder, slides: list[SlideMeta]) -> list[str]:
    """Run automated purity, bounds, typography, and asset checks before running CLI."""
    errors: list[str] = []
    if len(slides) != 28:
        errors.append(f"Expected 28 slides, found {len(slides)}")
    if len(b.images) != 12:
        errors.append(f"Expected 12 local images, found {len(b.images)}")

    for img in b.images:
        p = ROOT / img.rel_path
        if not p.exists() or p.stat().st_size < 20_000:
            errors.append(f"Missing or small image: {p}")
        if img.x < 0 or img.y < 0 or img.x + img.width > CANVAS_W or img.y + img.height > CANVAS_H:
            errors.append(f"Slide {img.slide_num}: image out of canvas bounds ({img.x}, {img.y}, {img.width}, {img.height})")

    for snum, ops in b.per_slide_ops.items():
        notes_ops = [o for o in ops if o["op"] == "set-notes"]
        if len(notes_ops) != 1 or not notes_ops[0]["text"].strip():
            errors.append(f"Slide {snum}: missing or empty speaker notes")

        visible_texts: list[str] = []
        for idx, op in enumerate(ops):
            kind = op["op"]
            if kind in {"add-textbox", "add-shape", "add-table", "add-line"}:
                x = float(op.get("x", 0.0))
                y = float(op.get("y", 0.0))
                w = float(op.get("width", 0.0))
                h = float(op.get("height", 0.0))
                if x < -0.1 or y < -0.1 or x + w > CANVAS_W + 0.1 or y + h > CANVAS_H + 0.1:
                    errors.append(f"Slide {snum} op#{idx} ({kind}) out of bounds: x={x}, y={y}, w={w}, h={h}")
            if kind == "add-textbox":
                if not op.get("color") or not op.get("font_family"):
                    errors.append(f"Slide {snum} op#{idx} add-textbox missing color or font_family")
                visible_texts.append(op["text"])
            elif kind == "set-table-cell":
                if not op.get("text"):
                    errors.append(f"Slide {snum} op#{idx} set-table-cell has empty text")
                visible_texts.append(op["text"])

        joined_visible = "\n".join(visible_texts)
        joined_all = joined_visible + "\n" + "\n".join(o["text"] for o in notes_ops)
        for leak in ["**", "<br", "&amp;", "$D$"]:
            if leak in joined_all:
                errors.append(f"Slide {snum}: uncleaned markup token '{leak}'")
        for meta in FORBIDDEN_META_PHRASES:
            if meta in joined_all:
                errors.append(f"Slide {snum}: forbidden presenter meta phrase '{meta}'")

        if snum in PURE_TECH_SLIDES:
            for tok in FORBIDDEN_LIVE_COUNTS + FORBIDDEN_CODE_NAMES:
                if tok in joined_visible:
                    errors.append(f"Slide {snum} (Pure Tech): forbidden token '{tok}' leaked into visible text")

    return errors


def chunk_operations(b: SlideOpsBuilder) -> list[tuple[str, list[dict[str, Any]]]]:
    """Group 28 slides into 7 manageable batches."""
    groups = [
        ("chunk_01.json", [1, 2, 3, 4]),
        ("chunk_02.json", [5, 6, 7, 8, 9]),
        ("chunk_03.json", [10, 11, 12]),
        ("chunk_04.json", [13, 14, 15, 16]),
        ("chunk_05.json", [17, 18, 19]),
        ("chunk_06.json", [20, 21, 22, 23]),
        ("chunk_07.json", [24, 25, 26, 27, 28]),
    ]
    chunks: list[tuple[str, list[dict[str, Any]]]] = []
    for fname, slide_nums in groups:
        ops: list[dict[str, Any]] = []
        for snum in slide_nums:
            ops.extend(b.per_slide_ops[snum])
        chunks.append((fname, ops))
    return chunks


def run_cli(args: list[str], *, retries: int = 4) -> subprocess.CompletedProcess[str]:
    """Execute bare gslides CLI resolved from PATH with rate-limit backoff."""
    exe = shutil.which("gslides") or "gslides"
    for attempt in range(retries):
        proc = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8")
        if proc.returncode == 0:
            return proc
        err = (proc.stderr or "") + (proc.stdout or "")
        upper = err.upper()
        if "429" in err or "RATE_LIMIT" in upper or "RATELIMITEXCEEDED" in upper or "QUOTA EXCEEDED" in upper:
            wait_s = 12.0 * (attempt + 1)
            print(f"Rate limit hit, waiting {wait_s:.0f}s before retry {attempt + 1}/{retries - 1}...")
            time.sleep(wait_s)
            continue
        return proc
    return proc


def export_thumbnails(out_dir: Path, pres_id: str, slide_ids: dict[str, str], b: SlideOpsBuilder) -> None:
    """Export rendered PNG thumbnails for all 28 slides."""
    thumbs_dir = out_dir / "thumbs"
    thumbs_dir.mkdir(parents=True, exist_ok=True)
    for n in range(1, 29):
        sk = b.slide_keys[n]
        actual = slide_ids.get(sk, sk)
        out_png = thumbs_dir / f"slide_{n:02d}.png"
        res_th = run_cli(["readonly", "export-thumbnail", pres_id, str(out_png), "--slide", actual])
        if res_th.returncode != 0:
            raise RuntimeError(f"export-thumbnail failed for Slide {n} ({actual}):\n{res_th.stderr}\n{res_th.stdout}")
        time.sleep(0.35)
    print(f"EXPORTED 28 THUMBNAILS TO: {thumbs_dir}")


def upload_images_and_export_thumbs(out_dir: Path, pres_id: str, slide_ids: dict[str, str], b: SlideOpsBuilder) -> None:
    """Upload all 12 local PNGs, verify slide count, and export 28 thumbnails."""
    for img in b.images:
        actual_slide = slide_ids.get(img.slide_key)
        if not actual_slide:
            raise RuntimeError(f"Missing resolved slide ID for {img.slide_key}")
        abs_img = ROOT / img.rel_path
        res_img = run_cli(
            [
                "mutate",
                "insert-image-from-file",
                pres_id,
                "--slide",
                actual_slide,
                "--file",
                str(abs_img),
                "--x",
                str(img.x),
                "--y",
                str(img.y),
                "--width",
                str(img.width),
                "--height",
                str(img.height),
            ],
            retries=3,
        )
        if res_img.returncode != 0:
            raise RuntimeError(f"Upload failed for {img.rel_path} on Slide {img.slide_num}:\n{res_img.stderr}\n{res_img.stdout}")
        print(f"UPLOADED Slide {img.slide_num}: {img.rel_path} ({img.width}x{img.height} @ {img.x},{img.y})")
        time.sleep(1.2)

    res_list = run_cli(["readonly", "list-slides", pres_id, "--json"])
    if res_list.returncode != 0:
        raise RuntimeError(f"list-slides failed: {res_list.stderr}")
    slides_list = json.loads(res_list.stdout)
    print(f"VERIFIED SLIDE COUNT: {len(slides_list)}")
    export_thumbnails(out_dir, pres_id, slide_ids, b)


def execute_export(out_dir: Path, title: str, b: SlideOpsBuilder, chunks: list[tuple[str, list[dict[str, Any]]]]) -> None:
    """Create presentation, execute chunks, upload 12 PNGs, and verify slide count."""
    res_create = run_cli(["mutate", "create", "--title", title, "--json"])
    if res_create.returncode != 0:
        raise RuntimeError(f"gslides mutate create failed:\n{res_create.stderr}\n{res_create.stdout}")

    pres_id = ""
    try:
        payload = json.loads(res_create.stdout)
        pres_id = payload.get("presentationId") or payload.get("id") or ""
    except json.JSONDecodeError:
        pass
    if not pres_id:
        m = re.search(r"([A-Za-z0-9_-]{25,})", res_create.stdout)
        if m:
            pres_id = m.group(1)
    if not pres_id:
        raise RuntimeError(f"Could not extract presentationId from output: {res_create.stdout}")

    print(f"CREATED PRESENTATION: {pres_id}")
    print(f"URL: https://docs.google.com/presentation/d/{pres_id}/edit")

    slide_ids: dict[str, str] = {"SLIDE_1": "p"}
    for fname, _ops in chunks:
        fpath = out_dir / fname
        res_batch = run_cli(["mutate", "batch", pres_id, "-f", str(fpath), "--json"])
        if res_batch.returncode != 0:
            raise RuntimeError(f"Batch {fname} failed:\n{res_batch.stderr}\n{res_batch.stdout}")
        b_out = json.loads(res_batch.stdout)
        resolved = b_out.get("resolved_ids", {})
        slide_ids.update(resolved)
        print(f"EXECUTED {fname}: ops={b_out.get('operations')} api_requests={b_out.get('api_requests')}")
        time.sleep(1.0)

    (out_dir / "slide_ids.json").write_text(json.dumps({"presentation_id": pres_id, "slide_ids": slide_ids}, indent=2), encoding="utf-8")
    upload_images_and_export_thumbs(out_dir, pres_id, slide_ids, b)


def main() -> int:
    parser = argparse.ArgumentParser(description="Export 28-slide BC02 deck to Google Slides.")
    parser.add_argument("--dry-run", action="store_true", help="Write chunks and run pre-flight validation only.")
    parser.add_argument("--execute", action="store_true", help="Create deck, run batches, upload images, export thumbnails.")
    parser.add_argument("--resume-images", action="store_true", help="Upload 12 images and export thumbnails for existing slide_ids.json.")
    parser.add_argument("--thumbs-only", action="store_true", help="Export 28 thumbnails only for existing slide_ids.json.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for batch chunks and thumbnails.")
    parser.add_argument("--title", type=str, default="BC02 Market Trends — Báo cáo 27/11/2026 (28 slide)")
    args = parser.parse_args()

    md_text = MD_PATH.read_text(encoding="utf-8")
    _journey, changs, slides = parse_markdown_deck(md_text)
    builder = build_all_slides(slides, changs)
    chunks = chunk_operations(builder)

    errors = validate_export(builder, slides)
    if errors:
        for e in errors:
            print(f"VALIDATION ERROR: {e}", file=sys.stderr)
        return 1

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for fname, ops in chunks:
        (args.out_dir / fname).write_text(json.dumps(ops, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"WROTE {fname}: {len(ops)} ops")

    print("ALL PRE-FLIGHT CHECKS PASSED (28 slides, 12 images, 7 chunks, 0 purity/bounds issues)")
    if args.thumbs_only:
        saved = json.loads((args.out_dir / "slide_ids.json").read_text(encoding="utf-8"))
        export_thumbnails(args.out_dir, saved["presentation_id"], saved["slide_ids"], builder)
    elif args.resume_images:
        saved = json.loads((args.out_dir / "slide_ids.json").read_text(encoding="utf-8"))
        upload_images_and_export_thumbs(args.out_dir, saved["presentation_id"], saved["slide_ids"], builder)
    elif args.execute and not args.dry_run:
        execute_export(args.out_dir, args.title, builder, chunks)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
