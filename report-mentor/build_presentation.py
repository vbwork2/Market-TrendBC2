"""Build the self-contained interactive HTML presentation for BC02 Market Trends.

Reads the 7-stage narrative markdown deck, injects an interactive Table of
Contents (Slide 2) expanding the deck to 28 slides, condenses on-slide prose
for scanability while keeping full Speaker Notes in [N], embeds unique-ID
Cobalt/Navy SVG diagrams/charts, and writes BC02_2711.html.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parent
MD_PATH = ROOT / "slide_thuyet_trinh_bc02_2611.md"
OUT_PATH = ROOT / "BC02_2711.html"
BRAND_MARK_PATH = ROOT.parent / "design-system" / "brand-mark.svg"


@dataclass
class SlideMeta:
    num: int
    chang_num: int
    chang_title: str
    buoc: str
    title: str
    takeaway: str
    notes_html: str
    notes_plain: str


SHORT_TAKEAWAYS: dict[int, str] = {
    1: "Hệ thống AI tổng hợp, xác thực 2 lớp và hỏi đáp xu hướng mẹ & bé đa ngôn ngữ.",
    2: "Hành trình 7 Chặng (Bước 0 → Bước 21): từ bài toán thủ công đến sản phẩm vận hành thật.",
    3: "Theo dõi thủ công 5 ngôn ngữ vừa chậm, vừa lẫn quảng cáo và tiềm ẩn ảo giác AI.",
    4: "Một Snapshot duy nhất qua Publish Gate phục vụ Dashboard, Excel tuần và Chatbot.",
    5: "Thu thập 2 giờ/lần tách biệt xử lý AI tuần, chạy nội bộ trên Docker và pgvector.",
    6: "Thu thập 4 luồng an toàn với chống SSRF 2 tầng và robots.txt fail-closed.",
    7: "Phễu quy tắc loại 87% URL nhiễu trước AI; Sitemap, Mamari QA và Bing News dẫn đầu.",
    8: "Độ dài CJK ngắn gấp 4–20× Latin; kho tin hiện tập trung mạnh ở Nhật–Hàn (79,3%).",
    9: "94,8% tin chỉ có 1 nguồn độc lập; sản lượng tăng theo nguồn nên phải đo bằng tỷ trọng %.",
    10: "Kết hợp Quy tắc 0 USD (chặn nhiễu, ép Schema) với AI hiểu ngữ nghĩa đa ngôn ngữ.",
    11: "Lọc đồng đoạn không phá hủy dữ liệu, rồi gộp sự kiện bằng BGE-M3 và shingle 5 ký tự.",
    12: "Không đưa bài thô thẳng vào LLM: cache SHA-256, ưu tiên đều luồng & cắt đoạn 240 ký tự.",
    13: "Bản tin qua 3 tầng gạn lọc (Đồng đoạn → Triage → Kiểm toán 2 lớp) mới được chấm điểm D.",
    14: "Đặc tả 4 bước AI với đầu vào cách ly, tắt tool ngoài, Schema động và kiểm toán 2 lớp.",
    15: "Chọn Top 10 bằng MMR (0 LLM); Cổng 7 khóa cô lập từng Scope trước khi dịch và index.",
    16: "Tham số lọc, ngân sách AI và 4 lĩnh vực tách gọn vào Domain Pack không rẽ nhánh code.",
    17: "RAG chỉ đọc Snapshot: truy xuất lai đa ngữ, rải đa quốc gia và kiểm toán câu 2 lớp.",
    18: "Tách 4 chặng hỏi đáp (Router → Truy xuất 0 LLM → Writer → Verifier), khóa mã nguồn Schema.",
    19: "Khóa tham số runtime CPU local; tách bạch tính năng đang BẬT với nhánh TẮT chờ chuẩn.",
    20: "Trọng số 0,70 R + 0,15 F + 0,15 S − P giữ tin chuyên môn lên đầu và phá đồng hạng.",
    21: "Cấu hình 0,70/0,15/0,15 đạt NDCG@10 cao nhất (0,855), vượt xa BRD V1 (0,723) trong ≤ 1 SE.",
    22: "100% toàn vẹn URL & trích dẫn, 96,97% dịch Việt và 1.149/1.151 kiểm thử đạt (27/11).",
    23: "100% Faithfulness Golden; kho thật đạt 90,9% phủ số liệu & U01 tăng 7 → 19 nguồn.",
    24: "Đã deploy chat-v23+facts-v1+sections-v2; giữ tắt 5 nhánh thử nghiệm trượt ngưỡng A/B.",
    25: "Tối ưu 26/11 xóa bỏ 7–8s đọc lại Snapshot; nút thắt còn lại ở vòng gọi LLM (5,7–14,8s).",
    26: "Bốn phân hệ khép kín từ đọc xu hướng, hỏi đáp cá nhân đến báo cáo và quản trị.",
    27: "Giao diện vận hành thực tế 26/11/2026: minh bạch nguồn trích, bằng chứng và cổng xuất bản.",
    28: "Đã deploy tối ưu 27/11; 4 bước tiếp theo chốt UI mới, dữ liệu Jinju, latency và nhãn người.",
}


def md_inline_to_html(text: str) -> str:
    """Convert inline markdown bold, italic, math variables, and code spans into safe HTML."""
    escaped = escape(text, quote=False)
    code_tokens: list[str] = []

    def _stash_code(m: re.Match[str]) -> str:
        idx = len(code_tokens)
        code_tokens.append(f"<code>{m.group(1)}</code>")
        return f"\x00CODE{idx}\x00"

    staged = re.sub(r"`([^`]+)`", _stash_code, escaped)
    staged = _format_bold_italic(staged)
    staged = re.sub(r"&lt;br\s*/?&gt;", "<br/>", staged)
    for idx, tok in enumerate(code_tokens):
        staged = staged.replace(f"\x00CODE{idx}\x00", tok)
    staged = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: f'<span class="md-ref">{m.group(1)}</span>',
        staged,
    )
    return staged


def _format_bold_italic(segment: str) -> str:
    segment = re.sub(r"\*\*((?:[^*]|\*(?!\*))+?)\*\*", r"<strong>\1</strong>", segment)
    segment = re.sub(r"\*([^*]+?)\*", r"<em>\1</em>", segment)
    segment = re.sub(
        r"\$([^$\n]{1,36})\$",
        lambda m: "<em>" + m.group(1).replace("{,}", ",") + "</em>",
        segment,
    )
    return segment


def parse_notes_markdown(lines: list[str]) -> tuple[str, str]:
    """Convert speaker note markdown bullets and sub-bullets into clean HTML."""
    html_parts: list[str] = []
    plain_lines: list[str] = []
    in_main_ul = False
    in_sub_list = False
    sub_tag = "ul"

    def close_sub() -> None:
        nonlocal in_sub_list
        if in_sub_list:
            html_parts.append(f"</{sub_tag}>")
            in_sub_list = False

    def close_main() -> None:
        nonlocal in_main_ul
        close_sub()
        if in_main_ul:
            html_parts.append("</ul>")
            in_main_ul = False

    for raw in lines:
        stripped = raw.strip()
        if not stripped or stripped == "---":
            continue
        plain_lines.append(stripped)
        indent = len(raw) - len(raw.lstrip(" "))
        m_sub_num = re.match(r"^\s{2,}\d+\.\s+(.*)$", raw)
        m_sub_bul = re.match(r"^\s{2,}[-*]\s+(.*)$", raw)
        m_top_bul = re.match(r"^[-*]\s+(.*)$", raw)

        if m_sub_num and indent >= 2:
            if not in_main_ul:
                html_parts.append("<ul>")
                in_main_ul = True
            if not in_sub_list or sub_tag != "ol":
                close_sub()
                sub_tag = "ol"
                html_parts.append("<ol>")
                in_sub_list = True
            html_parts.append(f"<li>{md_inline_to_html(m_sub_num.group(1))}</li>")
        elif m_sub_bul and indent >= 2:
            if not in_main_ul:
                html_parts.append("<ul>")
                in_main_ul = True
            if not in_sub_list or sub_tag != "ul":
                close_sub()
                sub_tag = "ul"
                html_parts.append("<ul>")
                in_sub_list = True
            html_parts.append(f"<li>{md_inline_to_html(m_sub_bul.group(1))}</li>")
        elif m_top_bul:
            close_sub()
            if not in_main_ul:
                html_parts.append("<ul>")
                in_main_ul = True
            html_parts.append(f"<li>{md_inline_to_html(m_top_bul.group(1))}</li>")
        else:
            close_main()
            html_parts.append(f"<p>{md_inline_to_html(stripped)}</p>")

    close_main()
    return "".join(html_parts), "\n".join(plain_lines)


def parse_markdown_deck(md_text: str) -> tuple[list[dict[str, str]], list[dict[str, str]], list[SlideMeta]]:
    """Extract journey map, 7 changs, and 27 markdown slides, then insert Slide 2 TOC for 28 total."""
    lines = md_text.splitlines()

    journey_rows: list[dict[str, str]] = []
    in_journey = False
    for line in lines:
        if line.startswith("## Bản đồ Hành trình"):
            in_journey = True
            continue
        if in_journey:
            if line.strip() == "---":
                break
            if line.startswith("| **Chặng"):
                cols = [c.strip() for c in line.strip("|").split("|")]
                if len(cols) >= 4:
                    journey_rows.append(
                        {
                            "chang": cols[0],
                            "buoc": cols[1],
                            "slides": cols[2].strip("`"),
                            "handoff": cols[3],
                        }
                    )

    changs: list[dict[str, str]] = []
    raw_slides: list[SlideMeta] = []
    current_chang_num = 1
    current_chang_title = ""

    slide_indices: list[tuple[int, int, str, str]] = []
    for idx, line in enumerate(lines):
        m_ch = re.match(r"^# Chặng (\d+) — ([^\(]+)", line)
        if m_ch:
            c_num = int(m_ch.group(1))
            c_title = m_ch.group(2).strip()
            current_chang_num = c_num
            current_chang_title = c_title
            lead = ""
            if idx + 1 < len(lines) and lines[idx + 1].startswith(">"):
                lead = lines[idx + 1].lstrip("> ").strip()
            changs.append({"num": str(c_num), "title": c_title, "lead": lead, "first_slide": "3"})
        m_sl = re.match(r"^## Slide (\d+) — (.+)$", line)
        if m_sl:
            s_num = int(m_sl.group(1))
            raw_title = m_sl.group(2).strip()
            slide_indices.append((idx, s_num, raw_title, f"{current_chang_num}::{current_chang_title}"))

    for i, (start_idx, s_num, raw_title, ch_info) in enumerate(slide_indices):
        end_idx = slide_indices[i + 1][0] if i + 1 < len(slide_indices) else len(lines)
        block = lines[start_idx:end_idx]
        c_num_str, c_title = ch_info.split("::", 1)

        buoc = "Trang bìa"
        title = raw_title
        if raw_title.startswith("Trang bìa:"):
            title = raw_title.split(":", 1)[1].strip()
        else:
            m_b = re.match(r"^(Bước [^·]+) · (.+)$", raw_title)
            if m_b:
                buoc = m_b.group(1).strip()
                title = m_b.group(2).strip()

        takeaway = ""
        notes_start = None
        for j, bl in enumerate(block):
            if bl.startswith("- **Thông điệp chính (Key Takeaway):**"):
                takeaway = bl.split(":**", 1)[1].strip()
            elif bl.strip() == "### Ghi chú diễn giả (Speaker Notes)":
                notes_start = j + 1
                break

        note_lines: list[str] = []
        if notes_start is not None:
            for k in range(notes_start, len(block)):
                if block[k].strip() == "---" or re.match(r"^# Chặng \d+ ", block[k]):
                    break
                note_lines.append(block[k])
        notes_html, notes_plain = parse_notes_markdown(note_lines)

        new_num = 1 if s_num == 1 else s_num + 1
        raw_slides.append(
            SlideMeta(
                num=new_num,
                chang_num=0 if s_num == 1 else int(c_num_str),
                chang_title=c_title,
                buoc=buoc,
                title=title,
                takeaway=takeaway,
                notes_html=notes_html,
                notes_plain=notes_plain,
            )
        )

    # Insert Slide 2 (Mục lục) after Slide 1
    toc_notes_html = (
        "<ul>"
        "<li><strong>Mục đích trang Mục lục:</strong> Giúp người nghe nắm toàn cảnh lộ trình tạo nên sản phẩm "
        "<strong>BC02 Market Trends</strong> gồm <code>7 Chặng · 22 Bước (Bước 0 → Bước 21)</code> trước khi đi sâu vào từng phần.</li>"
        "<li><strong>Mỗi chặng sau trả lời nút thắt của chặng trước:</strong> Bắt đầu từ bài toán đa ngôn ngữ (Chặng 1) "
        "→ thu thập &amp; đo kho thật bằng EDA (Chặng 2) → lọc thô <code>0 USD</code> &amp; đóng gói (Chặng 3) → AI 4 bước &amp; kiểm toán 2 lớp (Chặng 4) "
        "→ Trợ lý RAG chỉ đọc (Chặng 5) → thực nghiệm &amp; A/B (Chặng 6) → demo thật &amp; Go-Live (Chặng 7).</li>"
        "<li><strong>Điều hướng nhanh:</strong> Nhấn trực tiếp vào từng thẻ Chặng trên màn hình hoặc bấm phím <code>M</code> / thanh <code>C1..C7</code> ở chân trang.</li>"
        "</ul>"
    )
    toc_slide = SlideMeta(
        num=2,
        chang_num=0,
        chang_title="Mục lục & Lộ trình",
        buoc="Mục lục",
        title="Mục lục · Hành trình Xây dựng Sản phẩm BC02 (7 Chặng)",
        takeaway=SHORT_TAKEAWAYS[2],
        notes_html=toc_notes_html,
        notes_plain="Mục lục 7 Chặng BC02 Market Trends (Bước 0 → Bước 21).",
    )

    slides = [raw_slides[0], toc_slide, *raw_slides[1:]]

    # Shift Chang slide ranges (+1 for slides >= 2) and map first_slide
    first_slide_by_chang: dict[int, int] = {}
    for s in slides:
        if s.chang_num >= 1 and s.chang_num not in first_slide_by_chang:
            first_slide_by_chang[s.chang_num] = s.num

    shifted_ranges = ["3–5", "6–9", "10–12", "13–16", "17–19", "20–25", "26–28"]
    for idx, ch in enumerate(changs):
        c_num = int(ch["num"])
        ch["first_slide"] = str(first_slide_by_chang[c_num])
        if idx < len(shifted_ranges):
            ch["slides"] = shifted_ranges[idx]
    for idx, row in enumerate(journey_rows):
        if idx < len(shifted_ranges):
            row["slides"] = shifted_ranges[idx]

    return journey_rows, changs, slides


def inline_brand_mark(raw_svg: str, uid: str) -> str:
    """Scope gradient IDs in brand-mark.svg so multiple slides never share IDs."""
    return (
        raw_svg.replace("mt-icon-warm", f"{uid}-warm")
        .replace("mt-icon-cool", f"{uid}-cool")
        .replace("#F43F5E", "#2563EB")
        .replace("#FDA481", "#38BDF8")
    )


# ---------------------------------------------------------------------------
# SVG Diagram & Chart Primitives (Blue Cobalt / Navy / Teal Theme, Unique IDs)
# ---------------------------------------------------------------------------

VARIANTS: dict[str, dict[str, str]] = {
    "rule": {"fill": "#F0FDFA", "stroke": "#0D9488", "title": "#115E59", "text": "#234E4B", "badge": "#0F766E"},
    "ai": {"fill": "#EFF6FF", "stroke": "#2563EB", "title": "#1E3A8A", "text": "#1E3A5F", "badge": "#1D4ED8"},
    "decision": {"fill": "#FFFBEB", "stroke": "#D97706", "title": "#92400E", "text": "#573B12", "badge": "#D97706"},
    "stop": {"fill": "#FFF1F2", "stroke": "#E11D48", "title": "#9F1239", "text": "#5E2334", "badge": "#BE123C"},
    "pass": {"fill": "#ECFDF5", "stroke": "#16A34A", "title": "#166534", "text": "#224B34", "badge": "#15803D"},
    "store": {"fill": "#F1F5F9", "stroke": "#64748B", "title": "#0F172A", "text": "#334155", "badge": "#475569"},
    "neutral": {"fill": "#FFFFFF", "stroke": "#CBD5E1", "title": "#0F172A", "text": "#475569", "badge": "#64748B"},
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


def unique_svg_defs(prefix: str) -> str:
    markers = []
    for name, col in EDGE_COLORS.items():
        markers.append(
            f'<marker id="{prefix}-arr-{name}" viewBox="0 0 10 10" refX="8.5" refY="5" '
            f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{col}"/></marker>'
        )
    return "<defs>" + "".join(markers) + "</defs>"


def svg_box(
    x: float,
    y: float,
    w: float,
    h: float,
    lines: list[str],
    variant: str = "neutral",
    title_lines: int = 1,
    font_size: int = 14,
    sub_size: int = 13,
    line_gap: int | None = None,
    rx: int = 12,
    badge: str | None = None,
    badge_x_offset: float | None = None,
    align: str = "middle",
) -> str:
    st = VARIANTS[variant]
    gap = line_gap if line_gap is not None else max(21, font_size + 7)
    parts: list[str] = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{st["fill"]}" stroke="{st["stroke"]}" stroke-width="2"/>'
    ]
    if badge:
        bw = max(58, len(badge) * 7.6 + 18)
        bx = badge_x_offset if badge_x_offset is not None else (x + w - bw - 12)
        by = y - 10
        parts.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="20" rx="10" fill="{st["badge"]}"/>'
        )
        parts.append(
            f'<text x="{bx + bw / 2:.1f}" y="{by + 14:.1f}" text-anchor="middle" '
            f'font-size="11" font-weight="700" fill="#FFFFFF">{escape(badge)}</text>'
        )

    n = len(lines)
    block_h = (n - 1) * gap
    start_y = y + (h - block_h) / 2 + font_size * 0.35
    if align == "left":
        tx = x + 16
        anchor = "start"
    else:
        tx = x + w / 2
        anchor = "middle"

    for i, line in enumerate(lines):
        ly = start_y + i * gap
        is_title = i < title_lines
        fs = font_size if is_title else sub_size
        fw = "700" if is_title else "500"
        col = st["title"] if is_title else st["text"]
        parts.append(
            f'<text x="{tx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" '
            f'font-size="{fs}" font-weight="{fw}" fill="{col}">{escape(line)}</text>'
        )
    return "".join(parts)


def svg_db(
    x: float,
    y: float,
    w: float,
    h: float,
    lines: list[str],
    variant: str = "store",
    font_size: int = 14,
    sub_size: int = 13,
    line_gap: int = 21,
) -> str:
    st = VARIANTS[variant]
    ry = 11
    parts = [
        f'<path d="M {x} {y + ry} A {w/2} {ry} 0 0 1 {x + w} {y + ry} '
        f'L {x + w} {y + h - ry} A {w/2} {ry} 0 0 1 {x} {y + h - ry} Z" '
        f'fill="{st["fill"]}" stroke="{st["stroke"]}" stroke-width="2"/>',
        f'<ellipse cx="{x + w/2}" cy="{y + ry}" rx="{w/2}" ry="{ry}" '
        f'fill="#FFFFFF" stroke="{st["stroke"]}" stroke-width="2"/>',
    ]
    n = len(lines)
    content_y = y + ry * 1.4
    content_h = h - ry * 2.0
    block_h = (n - 1) * line_gap
    start_y = content_y + (content_h - block_h) / 2 + font_size * 0.35
    for i, line in enumerate(lines):
        ly = start_y + i * line_gap
        is_title = i == 0
        parts.append(
            f'<text x="{x + w/2:.1f}" y="{ly:.1f}" text-anchor="middle" '
            f'font-size="{font_size if is_title else sub_size}" '
            f'font-weight="{"700" if is_title else "500"}" '
            f'fill="{st["title"] if is_title else st["text"]}">{escape(line)}</text>'
        )
    return "".join(parts)


def svg_arrow(
    prefix: str,
    pts: list[tuple[float, float]],
    label: str | None = None,
    label_pos: tuple[float, float] | None = None,
    color_key: str = "ink",
    dashed: bool = False,
    label_bg: str = "#FFFFFF",
) -> str:
    col = EDGE_COLORS[color_key]
    d = "M " + " L ".join(f"{px:.1f} {py:.1f}" for px, py in pts)
    dash_attr = ' stroke-dasharray="6 5"' if dashed else ""
    out = [
        f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2.1"{dash_attr} '
        f'stroke-linejoin="round" marker-end="url(#{prefix}-arr-{color_key})"/>'
    ]
    if label:
        if label_pos is None:
            mid = pts[len(pts) // 2 - 1]
            nxt = pts[len(pts) // 2]
            lx = (mid[0] + nxt[0]) / 2
            ly = (mid[1] + nxt[1]) / 2
        else:
            lx, ly = label_pos
        pw = max(34, len(label) * 7.2 + 12)
        out.append(
            f'<rect x="{lx - pw/2:.1f}" y="{ly - 10.5:.1f}" width="{pw:.1f}" height="21" '
            f'rx="7" fill="{label_bg}" stroke="{col}" stroke-width="1"/>'
        )
        out.append(
            f'<text x="{lx:.1f}" y="{ly + 3.8:.1f}" text-anchor="middle" '
            f'font-size="11.5" font-weight="700" fill="{col}">{escape(label)}</text>'
        )
    return "".join(out)


def svg_wrap(prefix: str, view_w: int, view_h: int, body: str) -> str:
    return (
        f'<svg class="flow-svg" viewBox="0 0 {view_w} {view_h}" '
        f'preserveAspectRatio="xMidYMid meet" xmlns="http://www.w3.org/2000/svg">'
        f"{unique_svg_defs(prefix)}{body}</svg>"
    )


def diagram_panel(title: str, svg_html: str, style_attr: str = "") -> str:
    st = f' style="{style_attr}"' if style_attr else ""
    return (
        f'<div class="diagram zoomable"{st}>'
        f'<div class="diagram-head"><span>{escape(title)}</span><b title="Phóng to">⤢</b></div>'
        f'<div class="diagram-canvas">{svg_html}</div>'
        f'</div>'
    )


def render_xychart_svg(
    title: str,
    labels: list[str],
    bars: list[float],
    y_min: float,
    y_max: float,
    y_label: str,
    lines: list[float] | None = None,
    bar_label: str = "",
    line_label: str = "",
    bar_colors: list[str] | None = None,
    ref_line: tuple[float, str, str] | None = None,
    width: int = 720,
    height: int = 360,
    decimals: int = 1,
    suffix: str = "",
) -> str:
    """Render an analytical SVG bar or combo bar+line chart with 2-row header and collision-safe labels."""
    pad_l = 66
    pad_r = 28
    pad_t = 68
    pad_b = 52
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    def y_px(val: float) -> float:
        return pad_t + (y_max - val) / (y_max - y_min) * plot_h

    def fmt_num(v: float) -> str:
        s = f"{v:.{decimals}f}".replace(".", ",")
        return f"{s}{suffix}" if suffix else s

    parts: list[str] = []
    parts.append(
        f'<text x="{pad_l}" y="20" font-size="14.5" font-weight="700" fill="#0F172A">{escape(title)}</text>'
    )
    if line_label or bar_label:
        cur_x = float(pad_l)
        legend_items = []
        if bar_label:
            legend_items.append(("bar", "#1D4ED8", bar_label))
        if line_label:
            legend_items.append(("line", "#D97706", line_label))
        for kind, col, txt in legend_items:
            if kind == "bar":
                parts.append(f'<rect x="{cur_x:.1f}" y="32" width="14" height="11" rx="3" fill="{col}"/>')
            else:
                parts.append(f'<line x1="{cur_x:.1f}" y1="38" x2="{cur_x+16:.1f}" y2="38" stroke="{col}" stroke-width="3"/>')
                parts.append(f'<circle cx="{cur_x+8:.1f}" cy="38" r="3.5" fill="{col}"/>')
            parts.append(
                f'<text x="{cur_x + 20:.1f}" y="42" font-size="12" font-weight="600" fill="#475569">{escape(txt)}</text>'
            )
            cur_x += 20 + len(txt) * 7.4 + 22

    parts.append(
        f'<text x="15" y="{pad_t + plot_h/2:.1f}" text-anchor="middle" '
        f'transform="rotate(-90 15 {pad_t + plot_h/2:.1f})" '
        f'font-size="12" font-weight="600" fill="#64748B">{escape(y_label)}</text>'
    )

    steps = 5
    for s in range(steps + 1):
        val = y_min + (y_max - y_min) * s / steps
        yp = y_px(val)
        is_zero = abs(val) < 1e-6
        stroke = "#64748B" if is_zero else "#E2E8F0"
        sw = "1.6" if is_zero else "1"
        parts.append(f'<line x1="{pad_l}" y1="{yp:.1f}" x2="{width - pad_r}" y2="{yp:.1f}" stroke="{stroke}" stroke-width="{sw}"/>')
        tick_txt = fmt_num(val) if abs(val) >= 0.01 or val == 0 else "0"
        if suffix == "%" and abs(val - round(val)) < 1e-6:
            tick_txt = f"{int(round(val))}%"
        elif suffix == "" and abs(val - round(val)) < 1e-6 and decimals == 0:
            tick_txt = f"{int(round(val))}"
        parts.append(
            f'<text x="{pad_l - 8}" y="{yp + 4:.1f}" text-anchor="end" '
            f'font-size="11.5" font-weight="600" fill="#64748B">{escape(tick_txt)}</text>'
        )

    zero_val = 0.0 if (y_min <= 0 <= y_max) else y_min
    zero_y = y_px(zero_val)
    if y_min < 0 < y_max:
        parts.append(f'<line x1="{pad_l}" y1="{zero_y:.1f}" x2="{width - pad_r}" y2="{zero_y:.1f}" stroke="#475569" stroke-width="1.6"/>')

    ref_label_parts: list[str] = []
    if ref_line is not None:
        rval, rtxt, rcol = ref_line
        ry = y_px(rval)
        parts.append(
            f'<line x1="{pad_l}" y1="{ry:.1f}" x2="{width - pad_r}" y2="{ry:.1f}" '
            f'stroke="{rcol}" stroke-width="1.8" stroke-dasharray="6 4"/>'
        )
        rw = len(rtxt) * 7.2 + 16
        rx_pos = pad_l + 10
        pill_y = ry - 56
        leader_x = rx_pos + rw * 0.72
        ref_label_parts.append(
            f'<line x1="{leader_x:.1f}" y1="{pill_y + 19:.1f}" x2="{leader_x:.1f}" y2="{ry:.1f}" '
            f'stroke="{rcol}" stroke-width="1.4" stroke-dasharray="3 3"/>'
        )
        ref_label_parts.append(f'<circle cx="{leader_x:.1f}" cy="{ry:.1f}" r="3" fill="{rcol}"/>')
        ref_label_parts.append(
            f'<rect x="{rx_pos:.1f}" y="{pill_y:.1f}" '
            f'width="{rw:.1f}" height="19" rx="5" fill="#FFFFFFF8" stroke="{rcol}" stroke-width="1.2"/>'
        )
        ref_label_parts.append(
            f'<text x="{rx_pos + 8:.1f}" y="{pill_y + 13.5:.1f}" text-anchor="start" '
            f'font-size="11.5" font-weight="700" fill="{rcol}">{escape(rtxt)}</text>'
        )

    n = len(labels)
    slot_w = plot_w / n
    bar_w = min(56.0, slot_w * 0.56)
    line_pts: list[tuple[float, float]] = []
    bar_lbl_coords: list[tuple[float, float, float, float, str, str]] = []

    for i, (lbl, val) in enumerate(zip(labels, bars)):
        cx = pad_l + slot_w * (i + 0.5)
        vy = y_px(val)
        bcol = bar_colors[i] if bar_colors and i < len(bar_colors) else ("#E11D48" if val < 0 else "#1D4ED8")
        if val >= zero_val:
            by = vy
            bh = max(2.0, zero_y - vy)
            lbl_y = by - 8
        else:
            by = zero_y
            bh = max(2.0, vy - zero_y)
            lbl_y = by + bh + 15
        parts.append(
            f'<rect x="{cx - bar_w/2:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="6" fill="{bcol}"/>'
        )
        vtxt = fmt_num(val)
        if y_min < 0 and val > 0:
            vtxt = "+" + vtxt
        bar_lbl_coords.append((cx, lbl_y, by, bh, bcol, vtxt))

        x_lbl_y = height - pad_b + 20
        parts.append(
            f'<text x="{cx:.1f}" y="{x_lbl_y:.1f}" text-anchor="middle" '
            f'font-size="12" font-weight="600" fill="#334155">{escape(lbl)}</text>'
        )
        if lines is not None:
            line_pts.append((cx, y_px(lines[i])))

    if lines is not None and line_pts:
        path_d = "M " + " L ".join(f"{px:.1f} {py:.1f}" for px, py in line_pts)
        parts.append(f'<path d="{path_d}" fill="none" stroke="#D97706" stroke-width="3" stroke-linejoin="round"/>')
        for px, py in line_pts:
            parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="#FFFFFF" stroke="#D97706" stroke-width="2.8"/>')

    for i, (cx, bl_y, by, bh, bcol, vtxt) in enumerate(bar_lbl_coords):
        if lines is None:
            parts.append(
                f'<text x="{cx:.1f}" y="{bl_y:.1f}" text-anchor="middle" '
                f'font-size="12.5" font-weight="700" fill="{bcol}">{escape(vtxt)}</text>'
            )
            continue

        lval = lines[i]
        px, py = line_pts[i]
        ltxt = fmt_num(lval)

        if py <= by:
            inside_bar = bh >= 28 and (py > by - 20)
            if inside_bar:
                parts.append(
                    f'<text x="{cx:.1f}" y="{by + 18:.1f}" text-anchor="middle" '
                    f'font-size="12" font-weight="700" fill="#FFFFFF">{escape(vtxt)}</text>'
                )
                ll_y = min(py - 10, zero_y - 12)
            else:
                parts.append(
                    f'<text x="{cx:.1f}" y="{bl_y:.1f}" text-anchor="middle" '
                    f'font-size="12" font-weight="700" fill="{bcol}">{escape(vtxt)}</text>'
                )
                ll_y = min(py - 10, bl_y - 17, zero_y - 12)
            ll_y = max(pad_t + 10, ll_y)
            pw = len(ltxt) * 7.2 + 10
            parts.append(f'<rect x="{px - pw/2:.1f}" y="{ll_y - 11:.1f}" width="{pw:.1f}" height="15" rx="4" fill="#FFFFFFF2"/>')
            parts.append(
                f'<text x="{px:.1f}" y="{ll_y:.1f}" text-anchor="middle" '
                f'font-size="12" font-weight="700" fill="#B45309">{escape(ltxt)}</text>'
            )
        else:
            parts.append(
                f'<text x="{cx:.1f}" y="{bl_y:.1f}" text-anchor="middle" '
                f'font-size="12.5" font-weight="700" fill="{bcol}">{escape(vtxt)}</text>'
            )
            ll_y = min(py + 18, zero_y - 10)
            if abs(ll_y - bl_y) < 18:
                ll_y = min(zero_y - 10, bl_y + 20)
            pw = len(ltxt) * 7.2 + 10
            parts.append(f'<rect x="{px - pw/2:.1f}" y="{ll_y - 11:.1f}" width="{pw:.1f}" height="15" rx="4" fill="#FFFFFFF2"/>')
            parts.append(
                f'<text x="{px:.1f}" y="{ll_y:.1f}" text-anchor="middle" '
                f'font-size="12" font-weight="700" fill="#B45309">{escape(ltxt)}</text>'
            )

    return (
        f'<svg class="chart-svg" viewBox="0 0 {width} {height}" '
        f'preserveAspectRatio="xMidYMid meet" xmlns="http://www.w3.org/2000/svg">'
        + "".join(parts)
        + "".join(ref_label_parts)
        + "</svg>"
    )


# ---------------------------------------------------------------------------
# All 15 Flowchart SVG Builders (Keyed by original MD flowcharts, clean & crisp)
# ---------------------------------------------------------------------------

def diagram_problem() -> str:
    p = "s3"
    b = "".join([
        svg_box(16, 112, 268, 122, ["Nguồn đa kênh, 5 ngôn ngữ", "(RSS, Web, Search,", "Cộng đồng công khai)"], "store", title_lines=1),
        svg_box(330, 112, 232, 122, ["Thủ công (AS-IS)", "Tìm & dịch rời rạc", "khi phát sinh nhu cầu"], "decision", title_lines=1),
        svg_box(610, 18, 308, 88, ["Sót xu hướng quốc tế", "Không có lịch định kỳ"], "stop", title_lines=1),
        svg_box(610, 129, 308, 88, ["Nhiễu: seeding, quảng cáo,", "kiêng cữ dân gian"], "stop", title_lines=1),
        svg_box(610, 240, 308, 88, ["Rủi ro AI: ảo giác, sai số,", "tư vấn ngoài thẩm quyền"], "stop", title_lines=1),
        svg_arrow(p, [(284, 173), (330, 173)], color_key="ink"),
        svg_arrow(p, [(562, 152), (586, 152), (586, 62), (610, 62)], color_key="stop"),
        svg_arrow(p, [(562, 173), (610, 173)], color_key="stop"),
        svg_arrow(p, [(562, 194), (586, 194), (586, 284), (610, 284)], color_key="stop"),
    ])
    return svg_wrap(p, 936, 348, b)


def diagram_solution() -> str:
    p = "s4"
    b = "".join([
        svg_box(16, 120, 260, 114, ["Nguồn công khai đa kênh", "4 luồng · 5 ngôn ngữ"], "store", title_lines=1, badge="Đầu vào"),
        svg_box(316, 112, 322, 130, ["Pipeline Tự động & Kiểm chứng", "Lọc · Gộp BGE-M3", "AI 2 lớp · Ranking"], "ai", title_lines=1, badge="AI + Quy tắc"),
        svg_box(678, 120, 234, 114, ["Publish Gate", "Kiểm độc lập từng Scope", "(4 điều kiện cứng)"], "decision", title_lines=1, badge="Cổng khóa"),
        svg_db(1012, 108, 266, 138, ["Snapshot Đã Xuất Bản", "(Single Source of Truth)", "Chỉ đọc qua con trỏ"], "pass"),
        svg_box(1322, 22, 264, 90, ["Dashboard Streamlit", "Theo dõi xu hướng & Số liệu"], "store", title_lines=1),
        svg_box(1322, 132, 264, 90, ["Excel & Email Tuần", "Báo cáo định kỳ 4 sheet"], "store", title_lines=1),
        svg_box(1322, 242, 264, 90, ["Trợ lý Hỏi đáp RAG", "Chỉ đọc + Trích dẫn nguồn"], "ai", title_lines=1),
        svg_arrow(p, [(276, 177), (316, 177)], color_key="ink"),
        svg_arrow(p, [(638, 177), (678, 177)], color_key="gold"),
        svg_arrow(p, [(912, 177), (1012, 177)], label="Đạt chuẩn", color_key="pass"),
        svg_arrow(p, [(1278, 154), (1300, 154), (1300, 67), (1322, 67)], color_key="teal"),
        svg_arrow(p, [(1278, 177), (1322, 177)], color_key="teal"),
        svg_arrow(p, [(1278, 200), (1300, 200), (1300, 287), (1322, 287)], color_key="blue"),
    ])
    return svg_wrap(p, 1604, 354, b)


def diagram_architecture() -> str:
    p = "s5"
    b = "".join([
        svg_box(20, 26, 298, 106, ["1. Thu thập", "Mỗi 2 giờ · Policy Gate"], "rule", title_lines=1, badge="Quy tắc"),
        svg_box(384, 26, 298, 106, ["2. Lọc & Gộp", "Từ khóa · BGE-M3 1024d"], "rule", title_lines=1, badge="Vector"),
        svg_box(748, 26, 298, 106, ["3. Xử lý AI", "Triage · Extract · Verify"], "ai", title_lines=1, badge="LLM"),
        svg_box(1112, 26, 342, 106, ["4. Xuất bản & Giao", "Thứ Hai 01:00 UTC+7"], "pass", title_lines=1, badge="Snapshot"),
        svg_db(390, 186, 286, 110, ["PostgreSQL 16 + pgvector", "Kho thô · Snapshot · Chỉ mục"], "store"),
        svg_box(748, 192, 298, 96, ["BGE-M3 Local", "TEI CPU (127.0.0.1:8080)"], "store", title_lines=1),
        svg_box(1112, 192, 342, 96, ["Đầu ra Phục vụ Người dùng", "Dashboard · Excel · Email · RAG"], "pass", title_lines=1),
        svg_arrow(p, [(318, 79), (384, 79)], color_key="teal"),
        svg_arrow(p, [(682, 79), (748, 79)], color_key="blue"),
        svg_arrow(p, [(1046, 79), (1112, 79)], color_key="pass"),
        svg_arrow(p, [(533, 132), (533, 186)], color_key="slate", dashed=True),
        svg_arrow(p, [(897, 132), (897, 192)], color_key="slate", dashed=True),
        svg_arrow(p, [(1283, 132), (1283, 192)], color_key="pass"),
    ])
    return svg_wrap(p, 1474, 316, b)


def diagram_crawl() -> str:
    p = "s6"
    b = "".join([
        svg_box(115, 16, 550, 76, ["Các Nguồn đang bật", "(4 luồng · Đa luồng song song)"], "store", title_lines=1),
        svg_box(36, 118, 708, 106, [
            "Cổng Chính sách An toàn (Policy Gate)",
            "Phòng chống SSRF 2 tầng (URL + DNS trước socket · Redirect ≤ 10)",
            "Tuân thủ robots.txt fail-closed · Giới hạn 1 req/2s/domain",
        ], "rule", title_lines=1, badge="0% AI"),
        svg_box(36, 250, 708, 104, [
            "Hàng đợi biên URL có trạng thái & Retry",
            "HTTP 403 dừng nguồn · 429 chờ Retry-After ≤ 3 lần",
            "URL Canonicalization (gỡ tham số theo dõi quảng cáo)",
        ], "decision", title_lines=1),
        svg_box(36, 380, 708, 104, [
            "Trích xuất Nội dung chính & Thời gian",
            "Boilerplate Removal theo ngôn ngữ (bỏ comment, ảnh/video)",
            "Phân tích thẻ Meta + JSON-LD lấy đúng ngày đăng",
        ], "rule", title_lines=1),
        svg_db(135, 510, 510, 96, ["Kho lưu trữ văn bản thô", "Văn bản thuần + Hash nội dung + Metadata"], "store"),
        svg_arrow(p, [(390, 92), (390, 118)], color_key="teal"),
        svg_arrow(p, [(390, 224), (390, 250)], color_key="gold"),
        svg_arrow(p, [(390, 354), (390, 380)], color_key="teal"),
        svg_arrow(p, [(390, 484), (390, 510)], color_key="slate"),
    ])
    return svg_wrap(p, 780, 620, b)


def diagram_seven_gates() -> str:
    p = "s10"
    gates = [
        ("Cổng 1 [Quy tắc] · Thu thập & An toàn", "SSRF 2 tầng · robots.txt fail-closed · URL Canonicalization", "rule", "0% AI"),
        ("Cổng 2 [Quy tắc] · Lọc Đồng đoạn Ngữ cảnh", "Same-Paragraph Co-occurrence · Gắn nhãn đảo ngược được", "rule", "0% AI"),
        ("Cổng 3 [BGE-M3 + Quy tắc] · Gộp cụm & Khử trùng", "Argmax cosine ≥ 0,88 (30d) + 5-gram Shingling (Jaccard ≥ 0,80)", "rule", "Embedding"),
        ("Cổng 4 [LLM] · Sàng lọc Triage (0–3) & Trích xuất", "Grade 0 dừng sớm · Dynamic Strict JSON Schema · Gắn cờ rủi ro", "ai", "LLM"),
        ("Cổng 5 [Quy tắc + LLM] · Kiểm toán 2 lớp", "Hậu kiểm tất định → AI Verifier độc lập → Tự sửa ≤ 1 lần", "ai", "Audit 2 lớp"),
        ("Cổng 6 [Vector + Quy tắc] · Chọn Top 10 & MMR", "Grade ≥ 2 · Tuổi ≤ 14d · MMR λ=0,7 · ≤ 3 tin/chiều", "pass", "0% LLM"),
        ("Cổng 7 [Quy tắc] · Publish Gate & Dịch Hậu kiểm", "≥ 1 tin · Lỗi < 10% · ≥ 3/4 luồng (42d) · 100% link", "pass", "Snapshot"),
    ]
    parts = []
    y = 16
    for idx, (t, sub, var, bdg) in enumerate(gates):
        parts.append(svg_box(20, y, 700, 74, [t, sub], var, title_lines=1, font_size=14.5, sub_size=13, line_gap=22, badge=bdg, align="left"))
        if idx < len(gates) - 1:
            parts.append(svg_arrow(p, [(370, y + 74), (370, y + 92)], color_key="ink"))
        y += 92
    return svg_wrap(p, 740, 658, "".join(parts))


def diagram_gates_2_3() -> str:
    p = "s11"
    b = "".join([
        svg_box(16, 142, 185, 96, ["Bài trong Kho", "lưu trữ thô"], "store", title_lines=2, line_gap=23),
        svg_box(240, 134, 286, 112, ["1. URL Pattern Filtering", "Host công khai & không phải", "trang tìm kiếm / thẻ?"], "decision", title_lines=1),
        svg_box(240, 302, 286, 74, ["Loại trừ", "(URL lỗi / trang danh mục)"], "stop", title_lines=1, font_size=14, sub_size=12.5),
        svg_box(588, 134, 276, 112, ["2. Kích thước & Độ mới", "Độ dài ≥ 200 ký tự &", "Tuổi ≤ 42 ngày?"], "decision", title_lines=1),
        svg_box(588, 302, 276, 74, ["Loại trừ", "(Quá ngắn / Quá cũ)"], "stop", title_lines=1, font_size=14, sub_size=12.5),
        svg_box(926, 134, 290, 112, ["3. Chuẩn hoá Unicode", "Ambiguous Phrase Masking", "Quét từ khóa theo từng đoạn"], "rule", title_lines=1),
        svg_box(926, 302, 290, 74, ["Loại trừ", "(Ngoài phạm vi)"], "stop", title_lines=1, font_size=14, sub_size=12.5),
        svg_box(1284, 20, 340, 92, ["4A. Thuộc Cộng đồng công khai?", "Nhu cầu trực tiếp → Ứng viên", "(Gắn nhãn đảo ngược + chữ ký)"], "pass", title_lines=1),
        svg_box(1284, 140, 340, 102, ["4B. Báo / Web / Search", "Same-Paragraph Co-occurrence", "Có Tín hiệu thị trường CÙNG ĐOẠN?"], "decision", title_lines=1),
        svg_box(1284, 302, 340, 74, ["Giữ lại rà soát (Thiếu tín hiệu)"], "stop", title_lines=1, font_size=14, sub_size=12.5),
        svg_box(588, 408, 1036, 78, [
            "Cổng 3 · Gộp Cụm Sự Kiện & Khử Trùng Đa Ngôn Ngữ",
            "Argmax Dense Clustering (BGE-M3 cosine ≥ 0,88, 30d) + Character 5-gram Shingling (Jaccard ≥ 0,80) + Loại seeding",
        ], "ai", title_lines=1, badge="Bước kế tiếp"),
        svg_arrow(p, [(201, 190), (240, 190)], color_key="ink"),
        svg_arrow(p, [(383, 246), (383, 302)], label="Không", color_key="stop"),
        svg_arrow(p, [(526, 190), (588, 190)], label="Có", color_key="pass"),
        svg_arrow(p, [(726, 246), (726, 302)], label="Không", color_key="stop"),
        svg_arrow(p, [(864, 190), (926, 190)], label="Có", color_key="pass"),
        svg_arrow(p, [(1071, 246), (1071, 302)], label="Không", color_key="stop"),
        svg_arrow(p, [(1216, 170), (1250, 170), (1250, 66), (1284, 66)], label="CĐ", color_key="pass", label_pos=(1250, 118)),
        svg_arrow(p, [(1216, 192), (1284, 192)], label="Tin", color_key="teal"),
        svg_arrow(p, [(1454, 242), (1454, 302)], label="Thiếu", color_key="stop"),
        svg_arrow(p, [(1624, 66), (1652, 66), (1652, 447), (1624, 447)], color_key="blue"),
        svg_arrow(p, [(1624, 191), (1652, 191), (1652, 447), (1624, 447)], label="Có", color_key="pass", label_pos=(1652, 275)),
    ])
    return svg_wrap(p, 1684, 500, b)


def diagram_raw_to_prompt() -> str:
    p = "s12"
    b = "".join([
        svg_box(16, 92, 210, 98, ["Cụm Ứng viên", "(đã gộp BGE-M3)"], "store", title_lines=1),
        svg_box(266, 86, 308, 110, ["1. Content-Addressed Caching", "Kiểm tra mã băm SHA-256", "(Nội dung + Rubric + Prompt)"], "decision", title_lines=1),
        svg_box(266, 250, 146, 68, ["Đã xuất bản", "Bỏ qua (0 USD)"], "stop", title_lines=1, font_size=13, sub_size=12),
        svg_box(428, 250, 146, 68, ["Đã xác minh", "Tái sử dụng (0 USD)"], "pass", title_lines=1, font_size=13, sub_size=12),
        svg_box(636, 86, 326, 110, ["2. Priority Queuing theo luồng", "Nhiều nguồn → Mới hơn · Giữ đủ luồng", "Trần ≤ 60 cụm/lĩnh vực"], "rule", title_lines=1),
        svg_box(704, 250, 190, 68, ["Hoãn sang kỳ sau", "(Vượt trần 60 cụm)"], "stop", title_lines=1, font_size=13, sub_size=12),
        svg_box(1024, 86, 294, 110, ["3. Context Packing", "Bài dài nhất làm gốc + ≤ 2 bài", "Chia đều quỹ 24.000 ký tự"], "rule", title_lines=1),
        svg_box(1366, 86, 314, 110, ["4. Indexed Chunking & Cách ly", "Đoạn 240 ký tự (s0.p0...)", "Escape · Tắt tool · Nhắc tiếng Việt"], "ai", title_lines=1, badge="Đầu vào LLM"),
        svg_arrow(p, [(226, 141), (266, 141)], color_key="ink"),
        svg_arrow(p, [(339, 196), (339, 250)], label="Cũ", color_key="stop"),
        svg_arrow(p, [(501, 196), (501, 250)], label="Cache", color_key="pass"),
        svg_arrow(p, [(574, 141), (636, 141)], label="Mới", color_key="teal"),
        svg_arrow(p, [(799, 196), (799, 250)], label=">60", color_key="stop"),
        svg_arrow(p, [(962, 141), (1024, 141)], label="≤60", color_key="teal"),
        svg_arrow(p, [(1318, 141), (1366, 141)], color_key="blue"),
    ])
    return svg_wrap(p, 1696, 336, b)


def diagram_decision_tree() -> str:
    p = "s13"
    b = "".join([
        svg_box(16, 118, 190, 96, ["1 Bản tin trong", "Kho lưu trữ thô"], "store", title_lines=2, line_gap=23),
        svg_box(248, 108, 318, 116, ["Nấc 1 · Lọc Đồng đoạn (0% AI)", "URL công khai · ≥ 200 ký tự · ≤ 42d", "Khớp lĩnh vực + Tín hiệu cùng đoạn"], "rule", title_lines=1, badge="Cổng 2"),
        svg_box(248, 286, 318, 70, ["Loại trừ / Giữ rà soát", "(Chưa vào AI · Không chấm điểm)"], "stop", title_lines=1, font_size=14, sub_size=12),
        svg_box(656, 108, 258, 116, ["Nấc 2 · AI Triage", "6.000 ký tự đầu", "Chấm nhanh Rubric 0–3"], "ai", title_lines=1, badge="Cổng 4A"),
        svg_box(656, 286, 258, 70, ["Grade = 0 · Dừng sớm", "(0 gọi Extract · 0 tính lỗi cổng)"], "stop", title_lines=1, font_size=14, sub_size=12),
        svg_box(1008, 108, 354, 116, ["Nấc 3 · Extract + Kiểm toán 2 lớp", "Qua Quy tắc + Verifier (sửa ≤ 1)", "VÀ điểm liên quan ≥ 1?"], "ai", title_lines=1, badge="Cổng 4B–5"),
        svg_box(1008, 286, 354, 70, ["Trượt Audit / Grade 0", "Giữ lại (Cộng vào tỷ lệ lỗi LLM)"], "stop", title_lines=1, font_size=14, sub_size=12),
        svg_box(1430, 114, 272, 104, ["ĐƯỢC CHẤM ĐIỂM D", "D = 0,70R + 0,15F + 0,15S − P", "(Grade ≥ 1 & Đạt Audit)"], "decision", title_lines=1, badge="Xếp hạng"),
        svg_box(1774, 30, 266, 98, ["LỌT TOP 10 BÁO CÁO", "Grade ≥ 2 · ≤ 14d · MMR", "(Dashboard & Email tuần)"], "pass", title_lines=1, badge="Nấc 4"),
        svg_box(1774, 206, 266, 98, ["Lưu kho Snapshot", "Grade = 1 hoặc > 14 ngày", "(Chatbot tra cứu được)"], "store", title_lines=1),
        svg_arrow(p, [(206, 166), (248, 166)], color_key="ink"),
        svg_arrow(p, [(407, 224), (407, 286)], label="Không", color_key="stop"),
        svg_arrow(p, [(566, 166), (656, 166)], label="Ứng viên", color_key="teal"),
        svg_arrow(p, [(785, 224), (785, 286)], label="Grade 0", color_key="stop"),
        svg_arrow(p, [(914, 166), (1008, 166)], label="Grade 1–3", color_key="blue"),
        svg_arrow(p, [(1185, 224), (1185, 286)], label="Trượt", color_key="stop"),
        svg_arrow(p, [(1362, 166), (1430, 166)], label="Đạt", color_key="pass"),
        svg_arrow(p, [(1702, 146), (1736, 146), (1736, 79), (1774, 79)], label="Grade ≥ 2", color_key="pass", label_pos=(1736, 42)),
        svg_arrow(p, [(1702, 186), (1736, 186), (1736, 255), (1774, 255)], label="Grade 1", color_key="slate", label_pos=(1736, 290)),
    ])
    return svg_wrap(p, 2056, 376, b)


def diagram_ai_pipeline() -> str:
    p = "s14"
    b = "".join([
        svg_box(16, 24, 232, 104, ["Cổng 4A · AI Triage", "Rubric 0–3 · Cache SHA-256", "Lỗi gọi → sang Extract"], "ai", title_lines=1, font_size=14, sub_size=12, badge="Bước AI 2"),
        svg_box(16, 168, 232, 66, ["Dừng sớm (Grade = 0)", "0 gọi Extract · 0 tính lỗi"], "stop", title_lines=1, font_size=13, sub_size=12),
        svg_box(296, 24, 206, 104, ["Chia đoạn 240 ký tự", "Mã định danh s0.p0...", "Cụm ≤ 3 bài"], "rule", title_lines=1, font_size=14, sub_size=12),
        svg_box(540, 24, 260, 104, ["Cổng 4B · AI Extract", "Dynamic Strict JSON Schema", "Cách ly web · Tắt toàn bộ tool"], "ai", title_lines=1, font_size=14, sub_size=12, badge="Bước AI 3"),
        svg_box(838, 24, 276, 104, ["Cổng 5A · Kiểm toán Lớp 1", "Quy đổi vạn/ức · Phủ 100% câu", "Khớp ID · Ngoại ngữ ≤ 20%"], "rule", title_lines=1, font_size=14, sub_size=12, badge="Quy tắc"),
        svg_box(1152, 24, 282, 104, ["Cổng 5B · AI Verifier Lớp 2", "Chấm từng nhận định (7 nhãn lỗi)", "Kiểm ngược chứng cứ Verifier"], "ai", title_lines=1, font_size=14, sub_size=12, badge="Bước AI 4"),
        svg_box(1486, 24, 246, 104, ["Bản đồ Truy vết SHA-256", "Đối chiếu từ điển thuật ngữ", "Sẵn sàng vào Cổng 6–7"], "pass", title_lines=1, font_size=14, sub_size=12, badge="Đạt"),
        svg_box(838, 168, 420, 66, ["Gom toàn bộ lỗi Lớp 1 + 2 → Tự sửa ≤ 1 lần", "Vẫn trượt → Giữ tin (Cộng vào tỷ lệ lỗi Cổng Xuất bản)"], "decision", title_lines=1, font_size=13, sub_size=12),
        svg_arrow(p, [(132, 128), (132, 168)], label="Grade 0", color_key="stop"),
        svg_arrow(p, [(248, 76), (296, 76)], label="1–3", color_key="pass"),
        svg_arrow(p, [(502, 76), (540, 76)], color_key="blue"),
        svg_arrow(p, [(800, 76), (838, 76)], color_key="teal"),
        svg_arrow(p, [(1114, 76), (1152, 76)], color_key="blue"),
        svg_arrow(p, [(1434, 76), (1486, 76)], label="Đạt", color_key="pass"),
        svg_arrow(p, [(976, 128), (976, 168)], label="Lỗi", color_key="stop"),
        svg_arrow(p, [(1293, 128), (1293, 201), (1258, 201)], label="Bác", color_key="stop", label_pos=(1293, 164)),
        svg_arrow(p, [(838, 201), (735, 201), (735, 128)], label="Thử lại", color_key="gold", label_pos=(735, 164)),
    ])
    return svg_wrap(p, 1748, 252, b)


def diagram_gates_6_7() -> str:
    p = "s15"
    b = "".join([
        svg_box(16, 68, 212, 106, ["Tin đã kiểm toán", "theo từng Lĩnh vực"], "store", title_lines=1),
        svg_box(268, 56, 270, 130, ["Cổng 6 · Chọn Top 10", "Grade ≥ 2 · Tuổi ≤ 14 ngày", "Thuật toán MMR λ = 0,7", "Tối đa 3 tin / chiều"], "rule", title_lines=1, badge="0% LLM"),
        svg_box(580, 56, 296, 130, ["Cổng 7 · Cổng Xuất bản", "1. ≥ 1 tin · 2. Lỗi LLM < 10%", "3. ≥ 3/4 luồng (42d) · 4. 100% link"], "decision", title_lines=1, badge="Khóa Scope"),
        svg_box(580, 232, 296, 76, ["KHÔNG ĐẠT: Giữ nguyên kỳ cũ", "Ghi rõ lý do · Chặn chạy bù ghi đè"], "stop", title_lines=1, font_size=14, sub_size=12),
        svg_box(942, 62, 268, 118, ["Dịch Hiển thị & Hậu kiểm", "Chỉ định cụm CJK sót", "Kiểm bảo toàn số / ngày / URL"], "ai", title_lines=1, badge="Gemini"),
        svg_box(1252, 62, 240, 118, ["Lập chỉ mục RAG", "BGE-M3 + Chunking", "Chỉ index Snapshot đạt Gate"], "rule", title_lines=1),
        svg_db(1536, 56, 240, 130, ["Con trỏ Snapshot", "Dashboard · Excel (4 sheet)", "Email (.eml/SMTP) · RAG"], "pass"),
        svg_arrow(p, [(228, 121), (268, 121)], color_key="teal"),
        svg_arrow(p, [(538, 121), (580, 121)], color_key="gold"),
        svg_arrow(p, [(728, 186), (728, 232)], label="Trượt", color_key="stop"),
        svg_arrow(p, [(876, 121), (942, 121)], label="ĐẠT", color_key="pass"),
        svg_arrow(p, [(1210, 121), (1252, 121)], color_key="teal"),
        svg_arrow(p, [(1492, 121), (1536, 121)], color_key="pass"),
    ])
    return svg_wrap(p, 1794, 326, b)


def diagram_rag_arch() -> str:
    p = "s17"
    b = "".join([
        svg_box(16, 88, 186, 98, ["Câu hỏi", "người dùng", "(≤ 1.000 ký tự)"], "store", title_lines=2, line_gap=22),
        svg_box(242, 74, 272, 124, ["1. Guardrails & Che PII", "Ẩn email / SĐT / CCCD", "Chặn ngoài phạm vi", "Tách phủ định & tường thuật"], "rule", title_lines=1, badge="0 LLM"),
        svg_box(588, 74, 256, 124, ["2. Lệnh xác định?", "(Theo dõi · Danh mục", "thực thể chuẩn)"], "decision", title_lines=1),
        svg_box(588, 246, 256, 82, ["Human-in-the-Loop (0 LLM)", "Chỉ ghi CSDL khi bấm nút"], "pass", title_lines=1, font_size=14, sub_size=12),
        svg_box(926, 70, 304, 132, ["3. Định tuyến & Truy xuất lai", "BGE-M3 + Okapi BM25 → RRF", "Rải đa quốc gia (40 tin đầu)", "Bổ sung số liệu tin hạng 9–20"], "ai", title_lines=1, badge="Lượt AI 1 + Code"),
        svg_box(1272, 70, 286, 132, ["4. Soạn & Kiểm toán 2 lớp", "Bù nguồn thiếu số → Quy tắc", "→ AI Verifier từng câu", "→ Sửa ≤ 1 / Cắt câu lỗi"], "ai", title_lines=1, badge="Lượt AI 2–4"),
        svg_box(1600, 70, 274, 132, ["5. Tổng hợp & Bố cục mục", "Điểm chủ thể · Nhận định", "Điều chưa xác minh được", "Mẫu dự phòng an toàn"], "pass", title_lines=1, badge="Đáp án"),
        svg_arrow(p, [(202, 137), (242, 137)], color_key="teal"),
        svg_arrow(p, [(514, 137), (588, 137)], label="Hợp lệ", color_key="pass"),
        svg_arrow(p, [(716, 198), (716, 246)], label="Có", color_key="pass"),
        svg_arrow(p, [(844, 137), (926, 137)], label="Hỏi đáp", color_key="blue"),
        svg_arrow(p, [(1230, 137), (1272, 137)], label="Hỏi đáp", color_key="blue"),
        svg_arrow(p, [(1558, 137), (1600, 137)], color_key="pass"),
    ])
    return svg_wrap(p, 1892, 344, b)


def diagram_publish_run() -> str:
    p = "s22"
    b = "".join([
        svg_box(16, 88, 272, 114, ["Lượt xử lý thật 4d749cac", "(24/11 · 4/4 luồng nguồn)", "100% liên kết gốc"], "store", title_lines=1, badge="Snapshot Gate"),
        svg_box(340, 16, 444, 58, ["Ở cữ: lỗi 0,0% → Xuất bản (26 tin)"], "pass", title_lines=1, align="left"),
        svg_box(340, 86, 444, 58, ["CSSS: lỗi 4,0% → Xuất bản (216 tin)"], "pass", title_lines=1, align="left"),
        svg_box(340, 156, 444, 58, ["Thai sản: lỗi 4,2% → Xuất bản (68 tin)"], "pass", title_lines=1, align="left"),
        svg_box(340, 226, 444, 58, ["IVF: lỗi 17,2% (≥10%) → Giữ kỳ cũ (96 tin)"], "stop", title_lines=1, align="left"),
        svg_box(828, 70, 366, 146, [
            "Langfuse Privacy Audit (20/11)",
            "44 / 44 trace hợp lệ",
            "0 / 384 payload rò rỉ nội dung",
            "1.550 / 1.550 Quote Match = 100%",
        ], "rule", title_lines=1, badge="Kiểm toán Bảo mật"),
        svg_arrow(p, [(288, 122), (314, 122), (314, 45), (340, 45)], color_key="pass"),
        svg_arrow(p, [(288, 134), (314, 134), (314, 115), (340, 115)], color_key="pass"),
        svg_arrow(p, [(288, 148), (314, 148), (314, 185), (340, 185)], color_key="pass"),
        svg_arrow(p, [(288, 160), (314, 160), (314, 255), (340, 255)], color_key="stop"),
    ])
    return svg_wrap(p, 1212, 300, b)


def diagram_ab_decision() -> str:
    p = "s24"
    b = "".join([
        svg_box(18, 18, 678, 78, [
            "Kiểm chứng Tổng hợp 26–27/11/2026",
            "1.149/1.151 Pytest · E0–E8 Golden & Kho thật · Đấu A/B Terminal",
        ], "store", title_lines=1),
        svg_box(18, 146, 678, 200, [
            "ĐÃ BẬT & DEPLOY (27/11: chat-v23 + facts-v1 + sections-v2)",
            "• Composer: giữ số & link 32/32 · lỗi ngày ISO 19 → 0",
            "• Guard 8/8 (0,013 ms) · Lệnh 0 LLM Unseen 20/20 (15 ms)",
            "• story_facts 90,9% (0 USD) · facts-v1 đẩy U01: 7 → 19 nguồn",
            "• Bố cục sections-v2 + Rải đều đa quốc gia trong 40 tin đầu",
        ], "pass", title_lines=1, align="left", line_gap=28, badge="Triển khai thật", badge_x_offset=545),
        svg_box(18, 380, 678, 218, [
            "KIÊN QUYẾT GIỮ TẮT (Trượt ngưỡng A/B 26–27/11)",
            "• behavior_enabled: Fact Coverage tụt 12/27 · chi +26% · p95 chậm",
            "• focused_retrieval: Câu S03 tụt 7 → 2–4 nguồn",
            "• gpt-5.5 Writer: Đắt gấp 4–10× ($0,04–0,12/câu) · lỗi U01",
            "• reasoning=low: 37–453 tok · làm câu khác mỏng & lộ ID",
            "• Read-Only Agent (5.4*) / Adaptive Planner / Visuals",
        ], "stop", title_lines=1, align="left", line_gap=27, badge="Chờ chuẩn E8", badge_x_offset=545),
        svg_arrow(p, [(210, 96), (210, 146)], label="Đạt", color_key="pass"),
        svg_arrow(p, [(520, 96), (520, 118), (722, 118), (722, 488), (696, 488)], label="Trượt", color_key="stop", label_pos=(722, 260)),
    ])
    return svg_wrap(p, 754, 616, b)


def diagram_functional_map() -> str:
    p = "s26"
    b = "".join([
        svg_box(495, 18, 600, 82, ["HỆ THỐNG BC02 MARKET TRENDS", "(4 Phân hệ Khép kín từ Dữ liệu sạch đến Hành động)"], "ai", title_lines=1, font_size=18, sub_size=13.5, line_gap=26),
        svg_box(18, 154, 366, 386, [
            "1. Đọc & Theo dõi Thị trường",
            "• Tổng quan nhanh & Insight tuần",
            "• Xu hướng 8 tuần (% tỷ trọng)",
            "• Hồ sơ Chủ đề chi tiết",
            "• Số liệu chuẩn (Thực thể, E0–E4)",
            "• Tin & nguồn (lọc 4 chiều,",
            "  ngăn chi tiết, đối chiếu gốc)",
        ], "store", title_lines=1, align="left", font_size=15.5, sub_size=14, line_gap=34, badge="Đọc hàng ngày"),
        svg_box(406, 154, 366, 386, [
            "2. Trợ lý Hỏi đáp & Cá nhân hóa",
            "• Hỏi đáp RAG có trích dẫn ID",
            "  & tách mâu thuẫn liên nguồn",
            "• Lệnh theo dõi / tra thực thể",
            "  chạy 0 LLM (bấm xác nhận)",
            "• Tôi: Đa hồ sơ & Cập nhật vắng",
            "• Câu hỏi chờ tự kiểm sau publish",
        ], "ai", title_lines=1, align="left", font_size=15.5, sub_size=14, line_gap=34, badge="Hỏi đáp AI"),
        svg_box(794, 154, 366, 386, [
            "3. Báo cáo & Tổng hợp",
            "• Xem trước Kỳ báo cáo & Email",
            "  (.eml chuẩn hóa từ Snapshot)",
            "• Xuất Excel đa sheet",
            "  (cùng Snapshot đã qua gate)",
            "• Bản tổng hợp & Chuẩn bị họp",
            "• Tóm tắt thị trường tuần",
        ], "pass", title_lines=1, align="left", font_size=15.5, sub_size=14, line_gap=34, badge="Giao định kỳ"),
        svg_box(1182, 154, 366, 386, [
            "4. Quản trị & Vận hành",
            "• Chạy Pipeline E2E có khóa DB",
            "• Kho bài đã cào (chỉ metadata,",
            "  tuyệt đối 0 lộ toàn văn)",
            "• Kiểm tra Publish Gate & lỗi LLM",
            "• Sức khỏe luồng thông tin",
            "• Gợi ý thực thể mới chờ duyệt",
        ], "rule", title_lines=1, align="left", font_size=15.5, sub_size=14, line_gap=34, badge="Vận hành / QC"),
        svg_arrow(p, [(620, 100), (201, 154)], color_key="slate"),
        svg_arrow(p, [(715, 100), (589, 154)], color_key="blue"),
        svg_arrow(p, [(875, 100), (977, 154)], color_key="pass"),
        svg_arrow(p, [(970, 100), (1365, 154)], color_key="teal"),
    ])
    return svg_wrap(p, 1568, 560, b)


def diagram_roadmap() -> str:
    p = "s28"
    b = "".join([
        svg_box(16, 36, 312, 392, [
            "Nền tảng Chứng thực (27/11)",
            "• 70 nguồn · 18.584 bản thô",
            "• 100% Link & Quote Integrity",
            "• 96,97% Dịch VI · 100% RAG",
            "• Deploy facts-v1+sections-v2",
            "• Tối ưu cache: 7–8s → 0s",
            "• 1.149/1.151 Pytest đạt",
            "• 0 / 384 trace rò rỉ Langfuse",
        ], "pass", title_lines=1, align="left", font_size=15, sub_size=13.5, line_gap=34, badge="Đã hoàn thành"),
        svg_box(362, 36, 294, 392, [
            "1. Rà UI Mới & Sửa Dữ liệu",
            "• Kiểm trực quan giao diện",
            "  dashboard deploy 27/11",
            "• Sửa tin lịch sử Jinju",
            "  (20만/160만 lệch 100×)",
            "• Cài lại editable .venv",
            "  xanh 100% test cục bộ",
        ], "ai", title_lines=1, align="left", font_size=15, sub_size=13.5, line_gap=34, badge="Ngay lập tức"),
        svg_box(690, 36, 294, 392, [
            "2. Tối ưu Latency & E1–E4",
            "• Giảm vòng gọi model hạ p95",
            "  (hiện 5,7–14,8s)",
            "• Đo Fact Coverage mẫu mù",
            "• Mở rộng nguồn VI/ZH/TW",
            "  & sản phẩm công nghệ",
        ], "decision", title_lines=1, align="left", font_size=15, sub_size=13.5, line_gap=34, badge="Hiệu năng"),
        svg_box(1018, 36, 294, 392, [
            "3. Gán Nhãn Người Độc lập",
            "• E4 Recall bộ lọc ngoại tuyến",
            "• E5 Ranking sau MMR",
            "  (thay llm_proxy α=0,64)",
            "• I8 200 cặp đa ngữ JA–KO",
            "• I7 30 câu chấm Khối KD",
        ], "rule", title_lines=1, align="left", font_size=15, sub_size=13.5, line_gap=34, badge="Khối KD phối hợp"),
        svg_box(1346, 36, 294, 392, [
            "4. Pilot & Chốt BO / DPO",
            "• Ổn định 2 kỳ tuần liên tiếp",
            "  đạt Publish Gate",
            "• BO duyệt D2 (Excel)",
            "  & D3 (trọng số ranking)",
            "• DPO chốt D4 & D5 (SMTP)",
        ], "store", title_lines=1, align="left", font_size=15, sub_size=13.5, line_gap=34, badge="Go-Live"),
        svg_arrow(p, [(328, 232), (362, 232)], color_key="pass"),
        svg_arrow(p, [(656, 232), (690, 232)], color_key="blue"),
        svg_arrow(p, [(984, 232), (1018, 232)], color_key="gold"),
        svg_arrow(p, [(1312, 232), (1346, 232)], color_key="teal"),
    ])
    return svg_wrap(p, 1658, 452, b)


# ---------------------------------------------------------------------------
# Condensed HTML Rendering for All 28 Slides (Clean, Scannable Prose)
# ---------------------------------------------------------------------------

def render_slide_1(brand_svg: str) -> str:
    return f"""
    <div class="cover-grid">
      <div class="cover-left">
        <div class="cover-brand">
          <div class="cover-logo">{inline_brand_mark(brand_svg, "cover-logo")}</div>
          <span>HỆ THỐNG TRÍ TUỆ THỊ TRƯỜNG · VMEC · 27/11/2026</span>
        </div>
        <h1 class="cover-title">BC02<br/><em>MARKET TRENDS</em></h1>
        <p class="cover-desc">Hệ thống AI tự động thu thập, xác thực 2 lớp và hỏi đáp xu hướng thị trường mẹ &amp; bé đa ngôn ngữ.</p>
        <div class="cover-pills">
          <span>Ở cữ</span>
          <span>Chăm sóc sau sinh</span>
          <span>Dịch vụ thai sản</span>
          <span>Hỗ trợ sinh sản (IVF)</span>
        </div>
        <div class="cover-arc">
          <b>7 Chặng · 22 Bước (Bước 0 → Bước 21):</b>
          Bài toán → Thu thập &amp; EDA → Phễu Lọc → Lõi AI → Trợ lý RAG → Kiểm chứng &amp; A/B → Go-Live
        </div>
      </div>
      <div class="cover-right">
        <div class="glass-card">
          <small>4 Phạm vi (Scope)</small>
          <strong>Ở cữ · Chăm sóc sau sinh · Thai sản · IVF</strong>
        </div>
        <div class="glass-card">
          <small>Đầu vào → Đầu ra</small>
          <strong>5 Ngôn ngữ (VI/EN/ZH/KO/JA) → Tiếng Việt có nguồn</strong>
        </div>
        <div class="glass-card">
          <small>3 Kênh đầu ra</small>
          <strong>Dashboard nội bộ · Excel/Email tuần · RAG chỉ đọc</strong>
        </div>
        <div class="glass-card accent">
          <small>Mốc cập nhật 27/11/2026</small>
          <strong>BRD v1.1 + Pilot MVP · 1.149/1.151 kiểm thử đạt</strong>
        </div>
      </div>
    </div>
    """


def render_slide_2_toc(changs: list[dict[str, str]], journey_rows: list[dict[str, str]]) -> str:
    rows: list[str] = []
    concise_desc = [
        ("Bài toán thủ công 5 ngôn ngữ · Giải pháp Single Source of Truth · Kiến trúc Docker + pgvector", "Bước 0–2"),
        ("Thu thập 4 luồng an toàn (chống SSRF 2 tầng, robots.txt) · Khám phá dữ liệu thật (EDA)", "Bước 3–4"),
        ("Phễu 7 Cổng phân vai · Lọc đồng đoạn & gộp cụm BGE-M3 · Đóng gói bảng đoạn 240 ký tự", "Bước 5–7"),
        ("Cây chấm điểm Rubric 0–3 · Hợp đồng AI 4 bước & Kiểm toán 2 lớp · Cổng Xuất bản", "Bước 8–10B"),
        ("Kiến trúc RAG chỉ đọc Snapshot · Hợp đồng Chatbot 4 chặng · Thông số Runtime & 12 công cụ", "Bước 11–12B"),
        ("Công thức Ranking & E5 (0,855) · Chứng thực 27/11 · Chatbot Eval & A/B · Tối ưu Cache 0s", "Bước 13–18"),
        ("Bản đồ 4 Phân hệ người dùng · Demo Desktop thực tế 26/11 · Lộ trình 4 bước Go-Live", "Bước 19–21"),
    ]
    short_titles = [
        "Chặng 1 · Khởi điểm",
        "Chặng 2 · Nền móng Dữ liệu",
        "Chặng 3 · Phễu Lọc Sơ cấp",
        "Chặng 4 · Lõi Trí tuệ AI",
        "Chặng 5 · Trợ lý RAG",
        "Chặng 6 · Kiểm chứng & A/B",
        "Chặng 7 · Sản phẩm & Go-Live",
    ]
    for idx, ch in enumerate(changs):
        first_idx = int(ch["first_slide"]) - 1
        desc, buocs = concise_desc[idx]
        rows.append(
            f'<button class="toc-row" onclick="goto({first_idx})">'
            f'<span class="toc-num">{idx + 1:02d}</span>'
            f'<strong class="toc-title">{escape(short_titles[idx])}</strong>'
            f'<span class="toc-desc">{escape(desc)}</span>'
            f'<span class="toc-tags"><b>{buocs}</b><i>Slide {escape(ch["slides"])}</i></span>'
            f'</button>'
        )
    return f'<div class="toc-list">{"".join(rows)}</div>'


def render_slide_3_problem() -> str:
    return f"""
    <div class="split-55">
      {diagram_panel("AS-IS & Nút thắt", diagram_problem())}
      <div class="col-stack">
        <div class="panel challenge-card">
          <div class="panel-heading"><h3>1. Phân mảnh &amp; đa ngôn ngữ</h3><span class="tag low">Chậm trễ</span></div>
          <p>Tìm, dịch thủ công rời rạc theo kinh nghiệm cá nhân; dễ sót xu hướng Nhật, Hàn, Trung, Đài Loan.</p>
        </div>
        <div class="panel challenge-card">
          <div class="panel-heading"><h3>2. Nhiễu &amp; sai lệch đơn vị</h3><span class="tag medium">Lệch 100×</span></div>
          <p>Quảng cáo trá hình lẫn tin thật; nhầm đơn vị <em>vạn / ức</em> (<code>만/万/억</code>) làm lệch giá gấp 100 lần.</p>
        </div>
        <div class="panel challenge-card">
          <div class="panel-heading"><h3>3. Tuân thủ &amp; ảo giác AI</h3><span class="tag low">Ranh giới cứng</span></div>
          <p>Cấm suy diễn số liệu, cấm tư vấn y khoa/chiến lược; bắt buộc tuân thủ <code>robots.txt</code> và chặn SSRF.</p>
        </div>
      </div>
    </div>
    """


def render_slide_4_solution() -> str:
    return f"""
    <div class="col-layout">
      {diagram_panel("Single Source of Truth", diagram_solution(), "flex: 1.42")}
      <div class="kpis four" style="flex: 0.65">
        <div class="rule-card">
          <span class="tag high">Nguyên tắc 1</span>
          <h4>Chỉ thu văn bản công khai</h4>
          <p>Không ảnh/video, không đăng nhập, không vượt CAPTCHA hay xoay proxy.</p>
        </div>
        <div class="rule-card">
          <span class="tag high">Nguyên tắc 2</span>
          <h4>100% bám nguồn trích</h4>
          <p>Mọi nhận định gắn mã đoạn; thiếu dữ kiện ghi <code>[Chưa có thông tin]</code>.</p>
        </div>
        <div class="rule-card">
          <span class="tag medium">Nguyên tắc 3</span>
          <h4>Giữ &amp; gắn cờ, không xóa mù</h4>
          <p>Quảng cáo trá hình / kiêng cữ bị trừ điểm và gắn cờ <code>Cần kiểm tra</code>.</p>
        </div>
        <div class="rule-card">
          <span class="tag low">Nguyên tắc 4</span>
          <h4>Không tư vấn y khoa/chiến lược</h4>
          <p>Chỉ thuật lại dữ kiện, chỉ ra mâu thuẫn liên nguồn và khoảng trống dữ liệu.</p>
        </div>
      </div>
    </div>
    """


def render_slide_5_arch() -> str:
    return f"""
    <div class="col-layout">
      {diagram_panel("E2E 4 Pha · Offline Local Stack", diagram_architecture(), "flex: 1.15")}
      <div class="kpis five" style="flex: 0.80">
        <div class="stack-card">
          <span class="tag">Hạ tầng</span>
          <h4>Docker &amp; PostgreSQL 16</h4>
          <p>Python 3.12 · PostgreSQL 16 + <code>pgvector</code> tách container.</p>
        </div>
        <div class="stack-card">
          <span class="tag">Thu thập</span>
          <h4>Parser chuẩn đa tầng</h4>
          <p><code>httpx</code> · <code>feedparser</code> · <code>Trafilatura</code> · <code>Readability</code> (+<code>Playwright</code> JS).</p>
        </div>
        <div class="stack-card">
          <span class="tag high">Embedding Local</span>
          <h4>BAAI/bge-m3 (1.024d)</h4>
          <p>Self-host CPU qua TEI (<code>127.0.0.1:8080</code>), không gửi kho thô ra ngoài.</p>
        </div>
        <div class="stack-card">
          <span class="tag blue">LLM Adapter</span>
          <h4>Tách vai mô hình</h4>
          <p><code>gpt-5.4-mini</code> (trích, kiểm toán, RAG) · <code>Gemini</code> (dịch hiển thị).</p>
        </div>
        <div class="stack-card">
          <span class="tag">UI &amp; Trace</span>
          <h4>Workspace &amp; Langfuse v4</h4>
          <p>Streamlit chuẩn <code>DESIGN.md</code> (localhost) · Trace chỉ ghi metadata.</p>
        </div>
      </div>
    </div>
    """


def render_slide_6_crawl() -> str:
    return f"""
    <div class="split-52">
      {diagram_panel("Cổng 1 · Chính sách & An toàn", diagram_crawl())}
      <div class="panel">
        <div class="panel-heading"><h3>4 Luồng nguồn &amp; Giới hạn An toàn</h3><span class="tag high">0% AI</span></div>
        <div class="panel-body">
          <table class="compact-table">
            <thead>
              <tr><th>Luồng nguồn</th><th>Phương pháp</th><th>Giới hạn &amp; An toàn</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>RSS / Atom</strong></td>
                <td>Đọc feed định kỳ, chuẩn hoá URL vào hàng đợi biên.</td>
                <td>URL công khai; gỡ tham số theo dõi quảng cáo.</td>
              </tr>
              <tr>
                <td><strong>Web / Sitemap</strong></td>
                <td>Tải bất đồng bộ <code>httpx</code> (+<code>Playwright</code> khi dùng JS động).</td>
                <td>Không đăng nhập, CAPTCHA hay xoay proxy.</td>
              </tr>
              <tr>
                <td><strong>Search API</strong></td>
                <td>Adapter tìm kiếm tin tức công khai theo từ khóa.</td>
                <td>Trần <code>1 req/2s/domain</code>; chống tải trùng URL.</td>
              </tr>
              <tr>
                <td><strong>Cộng đồng</strong></td>
                <td>Mamari QA, Hello Bacsi, MarryBaby (đã xác nhận).</td>
                <td>Chỉ lấy bài/câu hỏi chính; <strong>0</strong> bình luận hay ID người dùng.</td>
              </tr>
            </tbody>
          </table>
          <div class="inside-note">
            <strong>Kiểm soát cốt lõi:</strong> SSRF 2 tầng (URL + DNS trước socket) · <code>robots.txt</code> fail-closed · bóc ngày từ Meta/<code>JSON-LD</code>.
          </div>
        </div>
      </div>
    </div>
    """


def render_eda_slide(img1: str, cap1: str, img2: str, cap2: str, card1_title: str, card1_tag: str, card1_body: str, card2_title: str, card2_tag: str, card2_body: str) -> str:
    return f"""
    <div class="col-layout">
      <div class="eda-charts-row">
        <figure class="img-card zoomable" data-zoom-img="{img1}" data-zoom-caption="{escape(cap1)}">
          <img src="{img1}" alt="{escape(cap1)}"/>
          <figcaption><span>{escape(cap1)}</span><b title="Phóng to">⤢</b></figcaption>
        </figure>
        <figure class="img-card zoomable" data-zoom-img="{img2}" data-zoom-caption="{escape(cap2)}">
          <img src="{img2}" alt="{escape(cap2)}"/>
          <figcaption><span>{escape(cap2)}</span><b title="Phóng to">⤢</b></figcaption>
        </figure>
      </div>
      <div class="split-50 eda-bottom-row">
        <div class="panel compact-panel">
          <div class="panel-heading"><h3>{escape(card1_title)}</h3><span class="tag">{escape(card1_tag)}</span></div>
          <p>{card1_body}</p>
        </div>
        <div class="panel compact-panel">
          <div class="panel-heading"><h3>{escape(card2_title)}</h3><span class="tag medium">{escape(card2_tag)}</span></div>
          <p>{card2_body}</p>
        </div>
      </div>
    </div>
    """


def render_slide_10_seven_gates() -> str:
    return f"""
    <div class="split-48">
      {diagram_panel("7 Cổng · Quy tắc vs AI", diagram_seven_gates())}
      <div class="panel">
        <div class="panel-heading"><h3>Phân vai Phương pháp theo Giai đoạn</h3><span class="tag">Rẻ trước – Đắt sau</span></div>
        <div class="panel-body">
          <table class="compact-table">
            <thead>
              <tr><th>Giai đoạn</th><th>Tỷ trọng</th><th>Quy tắc Tất định</th><th>AI đảm nhiệm</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Cổng 1–2</strong></td>
                <td><span class="tag high">0% AI</span></td>
                <td>SSRF 2 tầng, <code>robots.txt</code>, lọc đồng đoạn lưu chữ ký.</td>
                <td><em>Không dùng</em> (chặn rác 0 USD).</td>
              </tr>
              <tr>
                <td><strong>Cổng 3</strong></td>
                <td><span class="tag">Embedding</span></td>
                <td><code>5-gram Shingling</code> (<code>Jaccard ≥ 0,80</code>) khử đăng lại, bỏ seeding.</td>
                <td><code>BGE-M3</code> (1.024d) gộp sự kiện (<code>cosine ≥ 0,88</code>).</td>
              </tr>
              <tr>
                <td><strong>Cổng 4</strong></td>
                <td><span class="tag blue">LLM</span></td>
                <td>Cách ly ngữ cảnh, chia ngân sách, tắt toàn bộ tool.</td>
                <td><strong>AI Triage</strong> (0–3) + <strong>AI Extract</strong> &amp; gắn cờ.</td>
              </tr>
              <tr>
                <td><strong>Cổng 5</strong></td>
                <td><span class="tag blue">Quy tắc+AI</span></td>
                <td>Lớp 1: phủ 100%, quy đổi <code>만/억</code>, map <code>SHA-256</code>.</td>
                <td><strong>Verifier độc lập</strong> chấm 7 nhãn lỗi.</td>
              </tr>
              <tr>
                <td><strong>Cổng 6–7</strong></td>
                <td><span class="tag high">0% LLM</span></td>
                <td><strong>MMR</strong> trên vector sẵn có + Publish Gate theo scope.</td>
                <td><em>Không gọi LLM</em> (tái sử dụng vector).</td>
              </tr>
              <tr>
                <td><strong>Hậu xuất bản</strong></td>
                <td><span class="tag">Dịch+Audit</span></td>
                <td>Kiểm số quy đổi, ngày, tiền tệ, URL, phủ định, CJK.</td>
                <td>Dịch lớp hiển thị (giữ nguyên Snapshot gốc).</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
    """


def render_slide_11_gates_2_3() -> str:
    return f"""
    <div class="col-layout">
      {diagram_panel("Lọc Đảo Ngược Được + Gộp Sự Kiện", diagram_gates_2_3(), "flex: 1.55")}
      <div class="kpis four" style="flex: 0.50">
        <div class="signal-card">
          <span class="tag high">1. Dịch vụ / Sản phẩm mới</span>
          <p><code>ra mắt · khai trương · launches · 개원 · 출시 · 開業</code></p>
        </div>
        <div class="signal-card">
          <span class="tag medium">2. Đầu tư / Mở rộng</span>
          <p><code>gọi vốn · mua lại · funding · 투자 · 인수 · 融资 · 買収</code></p>
        </div>
        <div class="signal-card">
          <span class="tag blue">3. Nhu cầu / Giá cả</span>
          <p><code>khảo sát · bảng giá · pricing · 이용료 · 市场规模 · 料金</code></p>
        </div>
        <div class="signal-card">
          <span class="tag">4. Chính sách / Xử phạt</span>
          <p><code>chính sách · bảo hiểm · xử phạt · policy · 과태료 · 行政処分</code></p>
        </div>
      </div>
    </div>
    """


def render_slide_12_raw_prompt() -> str:
    return f"""
    <div class="col-layout">
      {diagram_panel("Raw → Prompt (Chạy lại an toàn & Công bằng luồng)", diagram_raw_to_prompt(), "flex: 0.96")}
      <div class="panel" style="flex: 1.00">
        <div class="panel-heading"><h3>4 Phương pháp Tiền xử lý Trước LLM</h3><span class="tag">Raw → Prompt</span></div>
        <div class="panel-body">
          <table class="compact-table">
            <thead>
              <tr><th style="width:32%">Phương pháp</th><th>Cơ chế xử lý chính</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>1. Content-Addressed Caching</strong></td>
                <td>Băm <code>SHA-256</code> (cụm bài + lĩnh vực + Rubric + model/prompt) để tái sử dụng an toàn; bài trượt kiểm toán luôn chạy lại.</td>
              </tr>
              <tr>
                <td><strong>2. Stream-Stratified Priority Queuing</strong></td>
                <td>Ưu tiên nhiều nguồn độc lập → mới hơn; nhấc đại diện từng luồng trước khi cắt trần <code>60 cụm/lĩnh vực</code> (giữ <code>≥ 3/4</code> luồng).</td>
              </tr>
              <tr>
                <td><strong>3. Multi-Document Context Packing</strong></td>
                <td>Chọn bài dài nhất làm gốc (<code>s0</code>) + tối đa <code>2</code> bài liên quan; trừ <code>3.000</code> ký tự hướng dẫn rồi chia đều quỹ trong <code>24.000</code> ký tự.</td>
              </tr>
              <tr>
                <td><strong>4. Indexed Chunking &amp; Cách ly</strong></td>
                <td>Cắt đoạn <code>240</code> ký tự (<code>s0.p0</code>...), escape thẻ đánh dấu, bọc dữ liệu cách ly, tắt tool và nhắc tiếng Việt cuối khối.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
    """


def render_slide_13_decision() -> str:
    return f"""
    <div class="col-layout">
      {diagram_panel("Cây Quyết định 4 Nấc cho 1 Bản tin", diagram_decision_tree(), "flex: 1.05")}
      <div class="panel" style="flex: 0.92">
        <div class="panel-heading"><h3>Thang Chấm Rubric (0–3) &amp; Đầu ra Từng Mức</h3><span class="tag blue">Chấm độc lập theo Scope</span></div>
        <div class="panel-body">
          <table class="compact-table">
            <thead>
              <tr><th style="width:15%">Điểm (Trị R)</th><th>Tiêu chí nội dung</th><th style="width:12%">Nấc 2</th><th style="width:16%">Chấm D (Nấc 3)</th><th style="width:16%">Top 10 (Nấc 4)</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><span class="tag high">3 (1,00)</span></td>
                <td>Trực tiếp thị trường: dịch vụ/công nghệ mới, giá cả, đầu tư, số liệu, chính sách, biến đổi nhu cầu.</td>
                <td><strong>Qua</strong></td>
                <td><strong>Có</strong> (đạt audit)</td>
                <td><strong>Có</strong> (≤ 14d &amp; MMR)</td>
              </tr>
              <tr>
                <td><span class="tag high">2 (0,67)</span></td>
                <td>Liên quan, có chi tiết cụ thể nhưng phạm vi hẹp hoặc không phải tin mới nổi bật.</td>
                <td><strong>Qua</strong></td>
                <td><strong>Có</strong> (đạt audit)</td>
                <td><strong>Có</strong> (≤ 14d &amp; MMR)</td>
              </tr>
              <tr>
                <td><span class="tag medium">1 (0,33)</span></td>
                <td>Chạm chủ đề: nhắc thoáng qua, chuyện cá nhân, lời khuyên chung không có dữ kiện thị trường.</td>
                <td><strong>Qua</strong> (kể cả 0/1)</td>
                <td><strong>Có</strong> (đạt audit)</td>
                <td><strong>Không</strong> (lưu Snapshot)</td>
              </tr>
              <tr>
                <td><span class="tag low">0 (0,00)</span></td>
                <td>Lạc đề, tin rác, từ khóa đồng âm hoặc rơi vào danh mục loại trừ chéo của lĩnh vực khác.</td>
                <td><strong>Dừng sớm</strong></td>
                <td><strong>Không</strong></td>
                <td><strong>Không</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
    """


def render_slide_14_ai_spec() -> str:
    return f"""
    <div class="col-layout">
      {diagram_panel("Vòng lặp Cổng 4–5 & Kiểm toán 2 lớp", diagram_ai_pipeline(), "flex: 0.74")}
      <div class="panel dense-table-panel" style="flex: 1.22">
        <div class="panel-heading"><h3>Đặc tả Hợp đồng AI 4 Bước</h3><span class="tag blue">Tools = rỗng · Strict Schema</span></div>
        <div class="panel-body">
          <table class="compact-table dense-table">
            <thead>
              <tr><th style="width:16%">Bước AI</th><th style="width:23%">Đầu vào</th><th style="width:35%">Hành vi &amp; Quy tắc</th><th style="width:26%">Output Schema &amp; Cổng</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>AI 1 · Nhúng</strong><br/><code>BAAI/bge-m3</code></td>
                <td><code>≤ 8.000</code> ký tự ứng viên (<code>0%</code> AI).</td>
                <td>Vector hóa <code>5</code> ngôn ngữ · gộp sự kiện (<code>cos ≥ 0,88</code>, <code>30d</code>) &amp; tính MMR.</td>
                <td><code>1.024d</code> kiểm cứng chiều · local CPU · <code>0</code> gửi kho thô ra ngoài.</td>
              </tr>
              <tr>
                <td><strong>AI 2 · Triage</strong><br/><code>gpt-5.4-mini</code></td>
                <td><code>6.000</code> ký tự đầu + Rubric <code>0–3</code> (cách ly).</td>
                <td>Chặn sớm lạc đề · chỉ chấm <code>0</code> khi chắc chắn · phân vân <code>0/1</code> → <code>1</code>.</td>
                <td><code>&#123;điểm 0–3, lý do&#125;</code> (<code>≤300</code> tok) · <code>0</code> dừng sớm · lỗi đẩy sang Extract.</td>
              </tr>
              <tr>
                <td><strong>AI 3 · Extract</strong><br/><code>gpt-5.4-mini</code></td>
                <td><code>≤ 3</code> bài / <code>24k</code> ký tự (đoạn <code>240</code> ký tự <code>sX.pY</code>).</td>
                <td>Tóm tắt <code>≤ 3</code> câu · <code>1</code> chiều, <code>0–3</code> chủ đề · <code>7</code> loại số liệu · mâu thuẫn <code>≥ 2</code> URL · mỗi câu gắn <code>1</code> mã <code>sX.pY</code>.</td>
                <td>Schema <code>enum</code> (chiều, chủ đề, cờ, URL) + regex (<code>≤2.500</code> tok) · thiếu ghi <code>[Chưa có thông tin]</code>.</td>
              </tr>
              <tr>
                <td><strong>AI 4 · Verifier</strong><br/>+ <code>Gemini</code></td>
                <td>Bảng đoạn gốc + nháp; Gemini lô <code>≤ 20</code> cụm sót.</td>
                <td><strong>Verifier</strong> chấm theo <strong>7 nhãn lỗi</strong> · <strong>Dịch</strong> chạy sau Gate, giữ Snapshot gốc.</td>
                <td>Bảng kiểm + kiểm ngược chứng cứ · <strong>sửa ≤ 1</strong>, trượt <strong>giữ tin</strong>.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
    """


def render_slide_15_gates_6_7() -> str:
    return f"""
    <div class="col-layout">
      {diagram_panel("Cổng 6 → Cổng 7 → Dịch Hậu kiểm → Snapshot", diagram_gates_6_7(), "flex: 0.96")}
      <div class="kpis four" style="flex: 0.95">
        <div class="panel compact-panel">
          <div class="panel-heading"><h3>Cổng xuất bản cô lập</h3><span class="tag high">Scoped Gate</span></div>
          <p>Xét từng lĩnh vực độc lập dưới khóa đồng bộ; chặn kỳ chạy bù cũ ghi đè kỳ mới.</p>
        </div>
        <div class="panel compact-panel">
          <div class="panel-heading"><h3>Dịch hậu kiểm định lượng</h3><span class="tag blue">Post-Audit</span></div>
          <p>Khớp số sau quy đổi bậc <code>만/억</code>, ngày, tiền tệ, URL, phủ định và CJK còn sót.</p>
        </div>
        <div class="panel compact-panel">
          <div class="panel-heading"><h3>Snapshot bất biến</h3><span class="tag">Snapshot Integrity</span></div>
          <p>Dịch giao diện không sửa văn bản gốc và bằng chứng trích dẫn trong Snapshot.</p>
        </div>
        <div class="panel compact-panel">
          <div class="panel-heading"><h3>Sổ cái gửi chống trùng</h3><span class="tag medium">Idempotent Ledger</span></div>
          <p>Tối đa 1 email/tuần; danh sách người nhận chỉ đọc từ biến môi trường.</p>
        </div>
      </div>
    </div>
    """


def render_slide_16_pipeline_spec() -> str:
    return """
    <div class="split-62">
      <div class="panel">
        <div class="panel-heading"><h3>Tham số &amp; Ngân sách Pipeline</h3><span class="tag">Config-driven</span></div>
        <div class="panel-body">
          <table class="compact-table">
            <thead>
              <tr><th style="width:24%">Thành phần</th><th>Ngưỡng kỹ thuật cấu hình</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Thu thập</strong></td>
                <td><code>120p</code>/lượt · <code>16</code> luồng · <code>≤ 200</code> bài/nguồn · <code>1 req/2s</code> · <code>403</code> dừng · <code>429×3</code> · AI Thứ Hai <code>01:00</code>.</td>
              </tr>
              <tr>
                <td><strong>Lọc &amp; Gộp</strong></td>
                <td><code>≥ 200</code> ký tự · <code>≤ 42d</code> · <code>129</code> từ khóa (<code>4</code> nhóm) · <code>BGE-M3</code> (<code>8k</code> ký tự), <code>cos ≥ 0,88</code> (<code>30d</code>), <code>Jaccard ≥ 0,80</code>.</td>
              </tr>
              <tr>
                <td><strong>Đóng gói</strong></td>
                <td><code>60</code> cụm/scope · <code>≤ 3</code> bài trong <code>24k</code> ký tự · đoạn <code>240</code> · trần <code>810</code> req / <code>10 USD</code> / <code>60s</code>.</td>
              </tr>
              <tr>
                <td><strong>AI &amp; Dịch</strong></td>
                <td>Triage (<code>6k</code>, <code>300t</code>) · Extract <code>5.4-mini</code> (<code>2,5k t</code>, <code>7</code> số liệu, <code>5</code> lý do, ngoại <code>≤ 20%</code>) · Verifier <code>7</code> nhãn (<code>≤1</code> sửa) · Gemini lô <code>20</code>.</td>
              </tr>
              <tr>
                <td><strong>Rank &amp; Gate</strong></td>
                <td><code>0,70R+0,15F+0,15S−P</code> · Top 10 (<code>R≥2</code>, <code>≤14d</code>, MMR <code>0,7</code>) · Gate (<code>≥1</code>, lỗi <code>&lt;10%</code>, <code>≥3/4</code> luồng, <code>100%</code> link) · 4 sheet.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
      <div class="col-stack">
        <div class="panel">
          <div class="panel-heading"><h3>Gói Lĩnh vực (Domain Pack)</h3><span class="tag high">0 rẽ nhánh code</span></div>
          <p><strong>4 lĩnh vực</strong> cấu hình độc lập:</p>
          <ul class="clean-list">
            <li><strong>4 chiều</strong> &amp; <strong>7 chủ đề</strong> chuẩn.</li>
            <li>Từ khóa <strong>5 ngôn ngữ</strong> &amp; cụm loại trừ.</li>
            <li>Từ điển thuật ngữ chuẩn (<em>glossary</em>).</li>
            <li>Thang <strong>Rubric 0–3</strong> &amp; loại trừ chéo.</li>
          </ul>
        </div>
        <div class="panel">
          <div class="panel-heading"><h3>Adapter &amp; Pre-flight Reserve</h3><span class="tag blue">Đa provider</span></div>
          <p>Model AI, dịch và embedding chọn qua môi trường; dự trữ chi phí trước gọi mạng.</p>
        </div>
      </div>
    </div>
    """


def render_slide_17_rag_arch() -> str:
    return f"""
    <div class="col-layout">
      {diagram_panel("RAG Chỉ đọc trên Snapshot + Rào chắn 0 LLM", diagram_rag_arch(), "flex: 1.02")}
      <div class="kpis four" style="flex: 0.90">
        <div class="panel compact-panel">
          <div class="panel-heading"><h3>Rào chắn &amp; Che PII</h3><span class="tag high">0 LLM</span></div>
          <p>Chỉ đọc Snapshot đạt Gate; ẩn email/SĐT/CCCD trước LLM, không lưu nguyên văn hội thoại.</p>
        </div>
        <div class="panel compact-panel">
          <div class="panel-heading"><h3>Truy xuất lai đa ngữ</h3><span class="tag blue">Rải đa quốc gia</span></div>
          <p><code>BGE-M3</code> + <strong>BM25</strong> (CJK 2-gram) qua <strong>RRF</strong>; rải đều <code>40</code> tin đầu &amp; bù <code>≤ 12</code> số liệu hạng <code>9–20</code>.</p>
        </div>
        <div class="panel compact-panel">
          <div class="panel-heading"><h3>Kiểm toán 2 lớp</h3><span class="tag blue">Chống ảo giác</span></div>
          <p>Bù nguồn thiếu số → quy tắc (<code>만/억</code>, ngoại ngữ, từ cấm) → <strong>AI Verifier</strong> → cắt riêng câu lỗi.</p>
        </div>
        <div class="panel compact-panel">
          <div class="panel-heading"><h3>Bố cục &amp; Lệnh 0 LLM</h3><span class="tag high">Human-in-Loop</span></div>
          <p>Tách mục chủ thể · <em>Nhận định</em> · <em>Chưa xác minh</em>; lệnh theo dõi/danh mục chỉ ghi khi bấm nút.</p>
        </div>
      </div>
    </div>
    """


def render_slide_18_chatbot_spec() -> str:
    return """
    <div class="col-layout">
      <div class="panel dense-table-panel" style="flex: 1">
        <div class="panel-heading"><h3>Đặc tả Hợp đồng AI Chatbot (4 Chặng)</h3><span class="tag blue">Tools = rỗng · Cách ly web</span></div>
        <div class="panel-body">
          <table class="compact-table dense-table">
            <thead>
              <tr><th style="width:17%">Chặng AI</th><th style="width:23%">Đầu vào</th><th style="width:34%">Hành vi &amp; Luật bắt buộc</th><th style="width:26%">Output Schema &amp; Hậu kiểm</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Lượt AI 1</strong><br/><em>Router</em> (<code>5.4-mini</code>)</td>
                <td>Câu hỏi che PII (<code>≤ 1k</code>) + <code>6</code> lượt phiên + hồ sơ.</td>
                <td>Phân loại <strong>8 ý định</strong> · rút bộ lọc · viết lại truy vấn độc lập · rút sở thích (cấm y tế/PII).</td>
                <td>JSON (<code>≤ 400</code> tok) · Nhánh đếm/xu hướng/báo cáo chạy công thức <code>0 LLM</code>.</td>
              </tr>
              <tr>
                <td><strong>Chặng 0 LLM</strong><br/>Truy xuất &amp; Gói</td>
                <td>Bộ lọc + truy vấn trên Snapshot đã Gate.</td>
                <td><strong>BGE-M3 + BM25 → RRF</strong> (Top <code>20→8</code>, rải <code>40</code> tin đa nước) · đoạn <code>≤ 240</code> + bù <code>≤ 12</code> số liệu hạng <code>9–20</code>.</td>
                <td>Ngữ cảnh gán mã (<code>s1, c1, f1...</code>) trong <code>16k + 3k</code> ký tự làm <code>enum</code> khóa Lượt 2.</td>
              </tr>
              <tr>
                <td><strong>Lượt AI 2</strong><br/><em>Writer</em> (<code>5.4-mini</code>)</td>
                <td>Hỏi + ngữ cảnh gán mã + từ điển (khối cách ly).</td>
                <td>Gắn <code>≥ 1</code> mã/câu · tách <strong>giờ đặt/phục vụ, ngày đăng/ra mắt, giá gốc/phụ phí</strong> · <strong>5 vai trò</strong>.</td>
                <td>JSON Schema khóa cứng <code>enum</code> mã cho từng câu + cờ (<code>≤ 1.500</code> tok).</td>
              </tr>
              <tr>
                <td><strong>Lượt AI 3–4</strong><br/><em>Verifier</em> + Rule</td>
                <td>Nháp từng câu kèm mục trích dẫn.</td>
                <td><strong>Quy tắc:</strong> bù nguồn (<code>≤ 2</code>), kiểm số/<code>만/억</code>, ngoại <code>≤ 20%</code> · <strong>Verifier</strong> chấm <strong>5 nhãn lỗi</strong>.</td>
                <td>Bảng kiểm từng câu · <strong>sửa ≤ 1</strong> · trượt cắt riêng câu lỗi · rỗng dùng dự phòng (<code>≤ 3</code> tin).</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
    """


def render_slide_19_chatbot_runtime() -> str:
    return """
    <div class="split-54">
      <div class="panel">
        <div class="panel-heading"><h3>Thông số Runtime &amp; Hạn mức</h3><span class="tag">CPU Local RAG</span></div>
        <div class="panel-body">
          <table class="compact-table">
            <thead>
              <tr><th style="width:26%">Thông số</th><th>Cấu hình (27/11/2026)</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Model</strong></td>
                <td><code>gpt-5.4-mini</code> (<code>t=0</code>, tắt lưu API &amp; suy luận) · Schema <code>400t</code> (<code>8</code> ý định) / <code>1.500t</code> (<code>5</code> vai trò).</td>
              </tr>
              <tr>
                <td><strong>Chunk</strong></td>
                <td><code>1.000</code> VI/EN · <code>500</code> KO · <code>400</code> ZH/JA · <code>BAAI/bge-m3 1.024d</code> CPU local.</td>
              </tr>
              <tr>
                <td><strong>Truy xuất</strong></td>
                <td><strong>BM25</strong> (<code>1,2/0,75</code>) + Cosine → <strong>RRF (60)</strong> · Top <code>20→8</code> (<code>≤240</code>, <code>≤3</code>/bài) · <code>16k+3k</code> · rải <code>40</code> tin.</td>
              </tr>
              <tr>
                <td><strong>Dự phòng</strong></td>
                <td>Đơn tin bù <code>≤ 2</code> câu + <code>≤ 2</code> số liệu · mẫu dự phòng <code>≤ 3</code> tin · ngoại ngữ <code>≤ 20%</code>.</td>
              </tr>
              <tr>
                <td><strong>Hạn mức</strong></td>
                <td>Hỏi <code>≤ 1k</code> · <code>6</code> lượt · log <code>30d</code> · <strong>8 lượt · 0,10$/câu · 3$/ngày · 300/ngày · sửa ≤ 1</strong>.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
      <div class="col-stack">
        <div class="panel" style="border-color: #BBF7D0; background: #F6FEF9">
          <div class="panel-heading"><h3>Đang BẬT mặc định</h3><span class="tag high">Active 27/11</span></div>
          <ul class="clean-list">
            <li>Guardrails &amp; che PII (<code>0 LLM</code>); Lệnh theo dõi/tra thực thể (<code>≤ 10</code> câu chờ, <code>60d</code>).</li>
            <li>Rải đa quốc gia + Bổ sung số liệu hạng <code>9–20</code> &amp; biến động tuần.</li>
            <li>Bố cục mục (<em>Nhận định</em> · <em>Chưa xác minh</em>), ngày <code>dd/mm/yyyy</code>, truy vết đơn tin.</li>
          </ul>
        </div>
        <div class="panel" style="border-color: #FECDD3; background: #FFF8F9">
          <div class="panel-heading"><h3>Đang TẮT (Chờ chuẩn)</h3><span class="tag low">12 công cụ sẵn</span></div>
          <ul class="clean-list">
            <li><strong>Read-Only Agent:</strong> <code>12</code> công cụ đọc trên Snapshot (tìm/chi tiết, báo cáo, kiểm chứng, số liệu, biến động, so sánh, dòng thời gian, luồng, đếm, câu mở), trần <code>6</code> lượt / <code>6k</code>.</li>
            <li>Lập kế hoạch câu ghép (<code>≤ 4</code> phần), trả lời thích ứng, sinh biểu đồ, lọc tập trung &amp; suy luận viết.</li>
          </ul>
        </div>
      </div>
    </div>
    """


def render_slide_20_ranking() -> str:
    chart_svg = render_xychart_svg(
        title="Biên độ tác động cực đại lên điểm xếp hạng D",
        labels=["+1 bậc R", "Nguồn 1→5", "Mới 14→0d", "Phạt Tầng C", "Phạt Cờ Xấu"],
        bars=[0.233, 0.092, 0.075, -0.07, -0.21],
        y_min=-0.25,
        y_max=0.28,
        y_label="Chênh lệch điểm D",
        bar_label="Biên độ ΔD",
        bar_colors=["#1D4ED8", "#0D9488", "#0284C7", "#D97706", "#E11D48"],
        width=690,
        height=440,
        decimals=3,
    )
    return f"""
    <div class="split-52">
      <div class="col-stack">
        <div class="panel math-panel">
          <div class="panel-heading"><h3>Công thức Xếp hạng &amp; MMR</h3><span class="tag blue">Duyệt MVP 10/11</span></div>
          <div class="formula-hero">
            D(i, s, t) = <b>0,70 · R</b> + <b>0,15 · F</b> + <b>0,15 · S</b> − P
          </div>
          <div class="formula-grid">
            <div class="formula-box">
              <small>Liên quan (R)</small>
              <div class="math-expr">R = <span class="frac"><span>điểm_rubric</span><span>3</span></span></div>
              <span>+1 bậc tăng <b>+0,233 điểm D</b></span>
            </div>
            <div class="formula-box">
              <small>Độ mới (F · bán rã 14d)</small>
              <div class="math-expr">F = 2<sup>−tuổi_ngày / 14</sup></div>
              <span>Thiếu ngày gắn <code>F = 0</code> (giữ cờ)</span>
            </div>
            <div class="formula-box">
              <small>Nguồn độc lập (S · bão hòa 5)</small>
              <div class="math-expr">S = min(1, <span class="frac"><span>ln(1 + n)</span><span>ln 6</span></span>)</div>
              <span>Đã loại nguồn seeding/đăng lại</span>
            </div>
            <div class="formula-box">
              <small>Phạt (P · giữ nguyên tin)</small>
              <div class="math-expr">P = 0,07·I(C) + 0,21·I(Cờ xấu)</div>
              <span>Hạ ~1 bậc R nếu nghi quảng cáo/kiêng cữ</span>
            </div>
          </div>
          <div class="mmr-box">
            <strong>Đa dạng Top 10:</strong>
            <span>MMR(i) = 0,70 · D(i) − 0,30 · max<sub>j ∈ Đã chọn</sub> cos(i, j)</span>
          </div>
          <div class="inside-note">
            <strong>Ngưỡng Top 10 (≤ 10 tin/scope, ≤ 3/chiều):</strong> <code>Grade ≥ 2</code>, có tiêu đề, tuổi <code>≤ 14 ngày</code>.
          </div>
        </div>
      </div>
      {diagram_panel("So sánh biên độ ΔD", chart_svg)}
    </div>
    """


def render_slide_21_eval_e5() -> str:
    chart_left = render_xychart_svg(
        title="Chất lượng xếp hạng: NDCG@10 (cột) & P@5 (đường)",
        labels=["Runtime 0.7", "0.6/0.2/0.2", "Chỉ R", "Baseline 0.4", "BRD V1"],
        bars=[0.855, 0.854, 0.853, 0.842, 0.723],
        lines=[0.750, 0.750, 0.760, 0.738, 0.584],
        y_min=0.50,
        y_max=0.92,
        y_label="Điểm số (0–1)",
        bar_label="NDCG@10",
        line_label="P@5",
        bar_colors=["#1D4ED8", "#0284C7", "#0D9488", "#64748B", "#94A3B8"],
        width=710,
        height=395,
        decimals=3,
    )
    chart_right = render_xychart_svg(
        title="Độ hối tiếc tối đa — Max Regret (SE, càng thấp càng tốt)",
        labels=["0.6/0.2/0.2", "Runtime 0.7", "Chỉ R", "Baseline 0.4", "BRD V1"],
        bars=[0.01, 0.98, 4.76, 6.23, 23.29],
        y_min=0.0,
        y_max=26.5,
        y_label="Sai số chuẩn (SE)",
        bar_label="Max Regret (SE)",
        bar_colors=["#15803D", "#0D9488", "#D97706", "#D97706", "#E11D48"],
        ref_line=(1.0, "Ngưỡng ổn định ≤ 1,0 SE", "#15803D"),
        width=710,
        height=395,
        decimals=2,
    )
    return f"""
    <div class="col-layout">
      <div class="context-strip">
        <strong>Tập đánh giá E5 (12/11):</strong> 843 mục tin–scope · 43 danh sách tuần × scope (11 tuần, 4 scope), trước MMR, nhãn <code>llm_proxy</code> listwise.
      </div>
      <div class="split-50" style="flex: 1.25">
        {diagram_panel("Biểu đồ NDCG@10 & P@5", chart_left)}
        {diagram_panel("Biểu đồ Max Regret (SE)", chart_right)}
      </div>
      <div class="kpis four" style="flex: 0.46">
        <div class="stat">
          <div class="stat-name">ERR@10</div>
          <div class="stat-value">0,657</div>
          <div class="stat-bottom"><span>Base 0,644 · BRD V1 0,563</span></div>
        </div>
        <div class="stat">
          <div class="stat-name">Pairwise Agreement</div>
          <div class="stat-value">84,3%</div>
          <div class="stat-bottom"><span>364/432 cặp (Chỉ R 78,9%)</span></div>
        </div>
        <div class="stat">
          <div class="stat-name">95% Bootstrap CI</div>
          <div class="stat-value" style="font-size:25px">+0,004..+0,023</div>
          <div class="stat-bottom"><span>ΔNDCG@10 dương hoàn toàn</span></div>
        </div>
        <div class="stat">
          <div class="stat-name">Zero@5 &amp; α</div>
          <div class="stat-value" style="font-size:28px">4,03 · α=0,64</div>
          <div class="stat-bottom"><span class="tag medium">Chờ nhãn người chốt D3</span></div>
        </div>
      </div>
    </div>
    """


def render_slide_22_pipeline_metrics() -> str:
    chart_top = render_xychart_svg(
        title="Các chỉ số chứng thực vận hành & độ phủ hệ thống (%, cập nhật 27/11/2026)",
        labels=["Link Cov", "Date Cov", "URL Integ", "Quote Match", "RAG Index", "Pytest", "Dịch VI", "Full Supp*", "Gate Lịch sử"],
        bars=[100, 97.5, 100, 100, 100, 99.8, 96.97, 50.0, 33.7],
        y_min=0,
        y_max=114,
        y_label="Tỷ lệ đạt (%)",
        bar_label="Tỷ lệ (%)",
        bar_colors=["#15803D", "#0D9488", "#15803D", "#15803D", "#15803D", "#15803D", "#0284C7", "#D97706", "#1D4ED8"],
        width=1440,
        height=315,
        decimals=1,
        suffix="%",
    )
    return f"""
    <div class="col-layout">
      {diagram_panel("Chỉ số Chứng thực (%) · 27/11/2026", chart_top, "flex: 1.02")}
      <div class="split-62" style="flex: 0.94">
        {diagram_panel("Publish Gate thực tế 4d749cac & Langfuse Audit", diagram_publish_run())}
        <div class="panel">
          <div class="panel-heading"><h3>Giảm Lỗi AI &amp; Kiểm toán</h3><span class="tag high">1.149/1.151 Pytest</span></div>
          <ul class="clean-list">
            <li><strong>Lỗi LLM v9 → v16:</strong> <code>47,6%/52%</code> → <code>4,3%/12%</code> (v11 Schema) → <code>0,0%–4,2%</code> ở 3 scope đạt (v16).</li>
            <li><strong>Lượt <code>4d749cac</code>:</strong> Loại sớm <code>26</code> Triage, sửa đạt <code>27</code>, giữ <code>22/163</code> lượt (chặn IVF <code>17,2%</code>).</li>
            <li><strong>Kiểm thử 27/11:</strong> <code>1.149/1.151</code> đạt · <code>mypy 119</code> tệp · RAG phủ <code>3.811/3.811</code> (<code>4.202</code> chunks).</li>
          </ul>
        </div>
      </div>
    </div>
    """


def render_slide_23_chatbot_eval() -> str:
    chart_left = render_xychart_svg(
        title="Golden 32 câu (chat-v23, GPT-5.4 mini — %)",
        labels=["Faithful", "Correct", "URL Cov", "Instruct", "Complete", "Relevancy", "Cite P", "Concise"],
        bars=[100, 100, 100, 100, 98.44, 97.14, 95.69, 87.62],
        y_min=75,
        y_max=107,
        y_label="Tỷ lệ (%)",
        bar_label="Golden v23 (%)",
        bar_colors=["#15803D", "#15803D", "#15803D", "#15803D", "#0D9488", "#0284C7", "#1D4ED8", "#D97706"],
        width=710,
        height=375,
        decimals=1,
        suffix="%",
    )
    chart_right = render_xychart_svg(
        title="30 câu Kho thật: Độ đủ ý (cột) & Correctness (đường, %)",
        labels=["V12 (4o)", "V15 (4o L2)", "V15 (5.4 Rt)", "V15 (5.4 Ag*)"],
        bars=[66.67, 85.0, 83.33, 83.33],
        lines=[93.55, 100.0, 97.92, 92.45],
        y_min=50,
        y_max=108,
        y_label="Tỷ lệ (%)",
        bar_label="Completeness (%)",
        line_label="Correctness (%)",
        bar_colors=["#64748B", "#0D9488", "#1D4ED8", "#0284C7"],
        width=710,
        height=375,
        decimals=1,
        suffix="%",
    )
    return f"""
    <div class="col-layout">
      <div class="split-50" style="flex: 1.25">
        {diagram_panel("Đánh giá Golden 32 câu (chat-v23)", chart_left)}
        {diagram_panel("Tiến hóa 30 câu Kho thật", chart_right)}
      </div>
      <div class="split-50 eda-bottom-row">
        <div class="panel compact-panel">
          <div class="panel-heading"><h3>Golden v23 (vs v22)</h3><span class="tag high">UCR = 0%</span></div>
          <p><code>Groundedness 100%</code> · <code>Cite Recall 100%</code> · <code>Focused 90,63%</code> · Tách mâu thuẫn <code>4/4</code> · <code>2,09</code> req/câu · <code>137,9</code> token TB.</p>
        </div>
        <div class="panel compact-panel">
          <div class="panel-heading"><h3>Kho thật &amp; Nâng cấp 27/11</h3><span class="tag blue">facts-v1 + sections-v2</span></div>
          <p><strong>Fact Coverage:</strong> <code>66,7% → 90,9%</code> (<code>30/33</code>) · <strong>U01:</strong> <strong><code>7 → 19</code> nguồn</strong> (<code>12</code> số liệu) · <strong>Retrieval (49 câu):</strong> Intent <code>98%</code>, Hit@20 <code>91,3%</code>.</p>
        </div>
      </div>
    </div>
    """


def render_slide_24_ab() -> str:
    chart_left = render_xychart_svg(
        title="Trước (đường) → Sau (cột) nâng cấp Trợ lý 26–27/11 (%)",
        labels=["Unseen Int", "Unseen Tgt", "Neg Safe", "Guard Acc", "Fact Code", "A/B Prompt"],
        bars=[100, 100, 100, 100, 90.5, 44.4],
        lines=[70.0, 55.6, 12.5, 75.0, 66.7, 66.7],
        y_min=0,
        y_max=114,
        y_label="Độ chính xác / Độ phủ (%)",
        bar_label="Sau nâng cấp (%)",
        line_label="Trước đó (%)",
        bar_colors=["#15803D", "#15803D", "#15803D", "#15803D", "#0284C7", "#E11D48"],
        width=710,
        height=495,
        decimals=1,
        suffix="%",
    )
    return f"""
    <div class="split-50">
      {diagram_panel("Đo lường Trước → Sau 26–27/11", chart_left)}
      {diagram_panel("Quyết định Bật / Tắt bằng A/B", diagram_ab_decision())}
    </div>
    """


def render_slide_25_latency_cost() -> str:
    chart_left = render_xychart_svg(
        title="Độ trễ trước tối ưu cache 26/11: p50 (cột) vs p95 (đường, giây)",
        labels=["Health", "BGE-M3", "Snap PG", "Excel", "Gold v23", "Live 5.4*", "Live 4o*"],
        bars=[0.044, 0.085, 0.19, 3.98, 3.61, 19.37, 23.90],
        lines=[0.045, 0.354, 0.461, 3.98, 11.26, 28.09, 30.80],
        y_min=0,
        y_max=36,
        y_label="Thời gian (giây)",
        bar_label="p50 (giây)",
        line_label="p95 (giây)",
        bar_colors=["#0D9488", "#0D9488", "#0D9488", "#0284C7", "#1D4ED8", "#E11D48", "#E11D48"],
        width=710,
        height=375,
        decimals=2,
    )
    chart_right = render_xychart_svg(
        title="Bộ nhớ RAM thực tế 4 Container Docker (26/11/2026 — MiB)",
        labels=["BGE-M3 (idle)", "Dashboard", "Pipeline", "PostgreSQL"],
        bars=[1022, 782, 361, 232],
        y_min=0,
        y_max=1200,
        y_label="RAM (MiB)",
        bar_label="RAM thực tế (MiB)",
        bar_colors=["#1D4ED8", "#0284C7", "#0D9488", "#64748B"],
        width=710,
        height=375,
        decimals=0,
    )
    return f"""
    <div class="col-layout">
      <div class="split-50" style="flex: 1.25">
        {diagram_panel("Độ trễ p50 vs p95 các công đoạn", chart_left)}
        {diagram_panel("Tiêu thụ RAM 4 Container Docker", chart_right)}
      </div>
      <div class="split-50 eda-bottom-row">
        <div class="panel compact-panel" style="border-color: #BBF7D0; background: #F6FEF9">
          <div class="panel-heading"><h3>Tối ưu Chatbot Dashboard (26–27/11)</h3><span class="tag high">7–8s → 0s</span></div>
          <p>Cache key chung: <strong><code>2,2s → 0,25s</code></strong> · Đọc lại <code>3.811</code> dòng: <strong><code>7–8s → 0s</code></strong> · Còn lại: gọi LLM <code>5,7–14,8s</code> (crawl 70 nguồn <code>7,7p</code>).</p>
        </div>
        <div class="panel compact-panel">
          <div class="panel-heading"><h3>Chi phí AI DB (26/11) &amp; Đơn giá</h3><span class="tag blue">60,21 USD</span></div>
          <p><strong>60,21 USD</strong> <em>(Pipeline 59,22 · Dịch 0,67 · Chat 0,30)</em> + A/B <code>~2,72 USD</code> · <strong>Giá/1M tok:</strong> <code>5.4-mini</code> <code>$0,75/$4,50</code> · <code>5.5</code> <code>$5/$30</code>.</p>
        </div>
      </div>
    </div>
    """


def render_slide_26_func() -> str:
    return diagram_panel("4 Phân hệ Chức năng Khép kín", diagram_functional_map(), "height: 100%")


def render_slide_27_demo() -> str:
    shots = [
        ("screenshots/01_tong_quan.png", "1. Tổng quan nhanh", "406 tin · 4 scope · 14 nước · Insight +17 điểm"),
        ("screenshots/02_thi_truong.png", "2. Thị trường", "Lọc 4 chiều · Thẻ số liệu badge E2 · 2 nguồn"),
        ("screenshots/03_tin_nguon.png", "3. Tin & nguồn", "Chi tiết tin #1 · Tóm tắt Việt & bảng số liệu"),
        ("screenshots/04_tro_ly.png", "4. Trợ lý (Hỏi đáp)", "3.811 tin đã xuất bản · 4 gợi ý & miễn trừ AI"),
        ("screenshots/05_bao_cao.png", "5. Báo cáo", "Gate giữ kỳ cũ IVF · Tải Excel & .eml xem trước"),
        ("screenshots/06_van_hanh.png", "6. Vận hành hệ thống", "6 bước E2E (70 nguồn bật · 3/4 scope đạt gate)"),
    ]
    cards = []
    for src, title, desc in shots:
        cap = f"{title} — {desc}"
        cards.append(
            f'<figure class="shot-card zoomable" data-zoom-img="{src}" data-zoom-caption="{escape(cap)}">'
            f'<div class="shot-img-wrap"><img src="{src}" alt="{escape(title)}"/></div>'
            f'<figcaption><strong>{escape(title)}</strong><span>{escape(desc)}</span></figcaption>'
            f'</figure>'
        )
    return f'<div class="shots-grid">{"".join(cards)}</div>'


def render_slide_28_roadmap() -> str:
    return diagram_panel("Nền tảng 27/11 → 4 Chặng Go-Live", diagram_roadmap(), "height: 100%")


def render_slide_body(num: int, brand_svg: str, changs: list[dict[str, str]], journey_rows: list[dict[str, str]]) -> str:
    if num == 1:
        return render_slide_1(brand_svg)
    if num == 2:
        return render_slide_2_toc(changs, journey_rows)
    if num == 7:
        return render_eda_slide(
            "eda_charts/01_eda_data_funnel.png",
            "Phễu dữ liệu 104.521 URL → 18.584 bản thô → 406 snapshot",
            "eda_charts/06_eda_source_efficiency_top_sources.png",
            "Hiệu suất Yield (%) theo nguồn (66 nguồn có bài)",
            "Chất lượng Metadata (18.580 hiện hành)",
            "Sạch sau 03/11",
            "Thiếu tiêu đề <code>0,38%</code> (<code>70</code>), thiếu ngôn ngữ <code>0%</code>, trùng hash <code>47</code>; thiếu ngày tập thô <code>36,58%</code> (chủ yếu ở nhánh loại).",
            "Hiệu suất 4 Luồng nguồn",
            "Top sản lượng",
            "<code>Baby News KR</code> dẫn đầu số lượng (<code>934</code>, Yield <code>13,7%</code>); <code>Mamari QA</code> (<code>64%</code>) &amp; <code>Bing News</code> (<code>67–73%</code>) trúng cao nhất.",
        )
    if num == 8:
        return render_eda_slide(
            "eda_charts/02_eda_text_length_languages.png",
            "Độ dài văn bản 5 ngôn ngữ trên 2.438 bài (p25 / p50 / p75)",
            "eda_charts/03_eda_market_scope_dimension.png",
            "Phân bố Thị trường (14 nước), Scope & Chiều thông tin",
            "Chênh lệch độ dài (2.438 bài)",
            "Chia chunk riêng",
            "Trung vị <code>p50</code>: EN <code>6.263</code> · VI <code>4.536</code> vs ZH <code>1.320</code> · KO <code>1.050</code> · JA <code>319</code> → cấu hình chunk <code>ja/zh=400, ko=500, default=1.000</code>.",
            "Lệch thị trường & Ngưỡng lọc",
            "Nhật–Hàn 79,3%",
            "<code>43,9%</code> bài Nhật dài <code>200–300</code> ký tự (sát ngưỡng <code>200</code>); Nhật (<code>199</code>) + Hàn (<code>123</code>) chiếm <code>79,3%</code> của <code>406</code> dòng snapshot.",
        )
    if num == 9:
        return render_eda_slide(
            "eda_charts/04_eda_evidence_quality_relevance.png",
            "Mức bằng chứng E0–E4, số nguồn độc lập & Relevance",
            "eda_charts/05_eda_weekly_timeseries.png",
            "Diễn biến sản lượng 9 tuần (28/09–23/11)",
            "Nguồn độc lập & Bằng chứng",
            "94,8% chỉ 1 nguồn",
            "<code>385/406 (94,8%)</code> có <code>1</code> nguồn · <code>E1=56,2%</code>, <code>E0=40,6%</code>, <code>E2=3,2%</code> · <code>42,6%</code> Grade 1 bị loại Top 10 · <code>48%</code> gắn <code>Cần kiểm tra</code>.",
            "Biến động 9 Tuần",
            "Đổi sang tỷ trọng %",
            "Tin tuần nhảy <code>22 → 167</code> (09/11) do mở nguồn &amp; backfill <code>7.805</code> bài → đổi thước đo xu hướng sang <strong>tỷ trọng (%) trong scope</strong>.",
        )

    builders = {
        3: render_slide_3_problem,
        4: render_slide_4_solution,
        5: render_slide_5_arch,
        6: render_slide_6_crawl,
        10: render_slide_10_seven_gates,
        11: render_slide_11_gates_2_3,
        12: render_slide_12_raw_prompt,
        13: render_slide_13_decision,
        14: render_slide_14_ai_spec,
        15: render_slide_15_gates_6_7,
        16: render_slide_16_pipeline_spec,
        17: render_slide_17_rag_arch,
        18: render_slide_18_chatbot_spec,
        19: render_slide_19_chatbot_runtime,
        20: render_slide_20_ranking,
        21: render_slide_21_eval_e5,
        22: render_slide_22_pipeline_metrics,
        23: render_slide_23_chatbot_eval,
        24: render_slide_24_ab,
        25: render_slide_25_latency_cost,
        26: render_slide_26_func,
        27: render_slide_27_demo,
        28: render_slide_28_roadmap,
    }
    return builders[num]()


# ---------------------------------------------------------------------------
# CSS & Interactive Shell (Blue Cobalt / Navy / Sky Palette, 28 Slides + TOC)
# ---------------------------------------------------------------------------

CSS_TEXT = """
@font-face {
  font-family: 'Inter';
  font-style: normal;
  font-weight: 100 900;
  font-display: swap;
  src: url(../design-system/fonts/inter-vietnamese.woff2) format('woff2');
  unicode-range: U+0102-0103, U+0110-0111, U+0128-0129, U+0168-0169, U+01A0-01A1, U+01AF-01B0, U+0300-0301, U+0303-0304, U+0308-0309, U+0323, U+0329, U+1EA0-1EF9, U+20AB;
}
@font-face {
  font-family: 'Inter';
  font-style: normal;
  font-weight: 100 900;
  font-display: swap;
  src: url(../design-system/fonts/inter-latin-ext.woff2) format('woff2');
  unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF;
}
@font-face {
  font-family: 'Inter';
  font-style: normal;
  font-weight: 100 900;
  font-display: swap;
  src: url(../design-system/fonts/inter-latin.woff2) format('woff2');
  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD;
}

:root {
  --blue: #1D4ED8;
  --blue-2: #2563EB;
  --navy: #0F2A56;
  --sky: #0284C7;
  --ice: #F4F7FB;
  --paper: #FFFFFF;
  --pale: #EFF6FF;
  --ink: #0F172A;
  --muted: #475569;
  --gold: #D97706;
  --gold-light: #FFFBEB;
  --teal: #0D9488;
  --line: #DCE6F2;
  --success: #15803D;
  --danger: #BE123C;
}

* { box-sizing: border-box; }
html, body {
  margin: 0;
  width: 100%;
  height: 100%;
  font-family: 'Inter', ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Arial, sans-serif;
  color: var(--ink);
  background: #0B1220;
  overflow: hidden;
  font-variant-numeric: tabular-nums;
}
button { font: inherit; cursor: pointer; }
button:focus-visible { outline: 2px solid #38BDF8; outline-offset: 2px; }
code {
  font-family: 'Cascadia Code', Consolas, ui-monospace, monospace;
  font-size: 0.90em;
  background: #EAF2FF;
  color: #1E40AF;
  padding: 1px 5px;
  border-radius: 5px;
}

#deck { position: fixed; inset: 0; overflow: hidden; }

.slide {
  display: none;
  position: absolute;
  top: 0; left: 0;
  width: 1600px;
  height: 900px;
  background: var(--ice);
  overflow: hidden;
  box-shadow: 0 28px 100px rgba(2, 6, 23, 0.65);
  transform-origin: 0 0;
}
.slide.active { display: block; }
.slide .texture {
  pointer-events: none;
  position: absolute;
  inset: 0;
  background-image: radial-gradient(#1E3A8A1C 0.7px, transparent 0.7px);
  background-size: 12px 12px;
  opacity: 0.25;
}
.slide::before {
  content: "";
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 4px;
  background: linear-gradient(90deg, var(--navy) 0%, var(--blue-2) 55%, #0EA5E9 100%);
  z-index: 4;
}

.slide-header {
  position: relative;
  z-index: 1;
  height: 136px;
  padding: 20px 56px 6px;
}
.eyebrow {
  color: var(--blue);
  font-size: 13px;
  font-weight: 800;
  letter-spacing: 1.4px;
  text-transform: uppercase;
  display: flex;
  align-items: center;
  gap: 8px;
}
.eyebrow .sep { color: #94A3B8; font-weight: 600; }
.eyebrow .buoc-pill {
  background: var(--pale);
  border: 1px solid #BFDBFE;
  color: #1E40AF;
  border-radius: 99px;
  padding: 2px 10px;
  font-size: 12px;
  letter-spacing: 0.4px;
}
.slide-header h1 {
  font-weight: 800;
  letter-spacing: -0.5px;
  font-size: 29px;
  line-height: 1.18;
  margin: 8px 0 6px;
  color: var(--ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.takeaway {
  font-size: 16.5px;
  line-height: 1.35;
  color: var(--muted);
  margin: 0;
}

.slide-body {
  position: relative;
  z-index: 1;
  padding: 6px 56px 12px;
  height: 714px;
  display: flex;
  flex-direction: column;
  gap: 14px;
  overflow: hidden;
}

.slide-footer {
  position: absolute;
  bottom: 0; left: 56px; right: 56px;
  height: 50px;
  border-top: 1px solid var(--line);
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: #475569;
  font-size: 13px;
  z-index: 3;
}
.foot-brand { display: flex; align-items: center; gap: 9px; font-weight: 600; }
.foot-logo { width: 20px; height: 20px; display: inline-flex; }
.foot-logo svg { width: 100%; height: 100%; }
.foot-changs { display: flex; align-items: center; gap: 5px; }
.chang-chip {
  border: 1px solid #CBD5E1;
  background: #FFFFFF;
  color: #475569;
  border-radius: 99px;
  padding: 3px 10px;
  font-size: 12px;
  font-weight: 700;
}
.chang-chip:hover { border-color: var(--blue-2); color: var(--blue); }
.chang-chip.active { background: var(--blue); border-color: var(--blue); color: #FFFFFF; }
.foot-right { display: flex; align-items: center; gap: 10px; font-weight: 700; color: var(--ink); }
.foot-sep { color: #94A3B8; }
.slide-tot { color: #64748B; font-weight: 600; }

/* Cover Slide */
.slide.cover {
  background: radial-gradient(circle at 78% 32%, #2563EB 0%, #16336B 48%, #0B1936 100%);
  color: #FFFFFF;
}
.slide.cover::before { display: none; }
.slide.cover .slide-body { height: 850px; padding: 48px 66px 24px; }
.slide.cover .slide-footer { border-top-color: #FFFFFF2A; color: #E2E8F0; }
.slide.cover .chang-chip { background: #FFFFFF14; border-color: #FFFFFF35; color: #E2E8F0; }
.slide.cover .chang-chip.active { background: #38BDF8; border-color: #38BDF8; color: #0B1936; }
.slide.cover .foot-right { color: #FFFFFF; }
.slide.cover .slide-tot { color: #CBD5E1; }

.cover-grid {
  display: grid;
  grid-template-columns: 1.28fr 0.92fr;
  gap: 38px;
  height: 100%;
  align-items: center;
}
.cover-brand {
  display: flex;
  align-items: center;
  gap: 14px;
  color: #7DD3FC;
  font-size: 14px;
  font-weight: 800;
  letter-spacing: 2px;
}
.cover-logo {
  width: 48px; height: 48px;
  background: #FFFFFF;
  border-radius: 13px;
  padding: 6px;
  display: flex; align-items: center; justify-content: center;
  box-shadow: 0 10px 26px rgba(2, 6, 23, 0.35);
}
.cover-logo svg { width: 100%; height: 100%; }
.cover-title {
  font-size: 86px;
  line-height: 0.98;
  font-weight: 900;
  letter-spacing: -3.2px;
  margin: 26px 0 22px;
  color: #FFFFFF;
}
.cover-title em { font-style: normal; font-weight: 400; color: #7DD3FC; font-size: 72px; }
.cover-desc {
  font-size: 24px;
  line-height: 1.38;
  color: #EFF6FF;
  margin: 0 0 26px;
  max-width: 720px;
}
.cover-pills { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 30px; }
.cover-pills span {
  border: 1px solid #93C5FD66;
  background: #FFFFFF18;
  color: #FFFFFF;
  border-radius: 99px;
  padding: 9px 18px;
  font-size: 15px;
  font-weight: 700;
}
.cover-arc {
  background: #07122866;
  border: 1px solid #93C5FD40;
  border-left: 4px solid #38BDF8;
  border-radius: 12px;
  padding: 15px 18px;
  font-size: 15px;
  line-height: 1.48;
  color: #DBEAFE;
}
.cover-arc b { display: block; color: #7DD3FC; margin-bottom: 4px; }

.cover-right { display: flex; flex-direction: column; gap: 14px; }
.glass-card {
  background: #FFFFFF16;
  border: 1px solid #FFFFFF2E;
  border-radius: 16px;
  padding: 20px 24px;
  backdrop-filter: blur(8px);
}
.glass-card.accent { border-color: #38BDF877; background: #38BDF81C; }
.glass-card small {
  display: block;
  text-transform: uppercase;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 1.2px;
  color: #7DD3FC;
  margin-bottom: 6px;
}
.glass-card strong { display: block; font-size: 20px; line-height: 1.3; color: #FFFFFF; }

/* Interactive Slide 2 Table of Contents (7 Clean Rows) */
.toc-list {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 11px;
  height: 100%;
  min-height: 0;
}
.toc-row {
  flex: 1;
  min-height: 0;
  width: 100%;
  background: #FFFFFF;
  border: 1px solid #DCE6F2;
  border-left: 5px solid var(--blue-2);
  border-radius: 14px;
  padding: 12px 22px;
  text-align: left;
  display: grid;
  grid-template-columns: 56px 265px 1fr 225px;
  align-items: center;
  gap: 18px;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
  transition: transform 0.14s ease, border-color 0.14s ease, box-shadow 0.14s ease;
}
.toc-row:hover {
  transform: translateX(4px);
  border-color: var(--blue);
  box-shadow: 0 8px 22px rgba(37, 99, 235, 0.12);
}
.toc-num {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: var(--pale);
  border: 1px solid #BFDBFE;
  color: var(--blue);
  font-size: 18px;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
}
.toc-title { font-size: 18px; font-weight: 800; color: var(--navy); line-height: 1.25; }
.toc-desc { font-size: 15px; color: #334155; line-height: 1.38; }
.toc-tags { display: flex; align-items: center; justify-content: flex-end; gap: 8px; }
.toc-tags b {
  background: #EFF6FF;
  border: 1px solid #BFDBFE;
  color: var(--blue);
  border-radius: 99px;
  padding: 4px 11px;
  font-size: 12.5px;
  font-weight: 700;
  white-space: nowrap;
}
.toc-tags i {
  font-style: normal;
  background: #F1F5F9;
  border: 1px solid #CBD5E1;
  color: #334155;
  border-radius: 99px;
  padding: 4px 11px;
  font-size: 12.5px;
  font-weight: 700;
  white-space: nowrap;
}

/* Layout Helpers */
.col-layout { display: flex; flex-direction: column; gap: 14px; height: 100%; min-height: 0; }
.col-stack { display: flex; flex-direction: column; gap: 12px; height: 100%; min-height: 0; }
.split-50, .split-52, .split-54, .split-55, .split-48, .split-62 {
  display: grid;
  gap: 16px;
  min-height: 0;
  flex: 1;
}
.eda-bottom-row { flex: 0 0 auto; height: auto; }
.split-50 { grid-template-columns: 1fr 1fr; }
.split-52 { grid-template-columns: 1.05fr 0.95fr; }
.split-54 { grid-template-columns: 1.16fr 0.94fr; }
.split-55 { grid-template-columns: 1.18fr 0.92fr; }
.split-48 { grid-template-columns: 0.94fr 1.06fr; }
.split-62 { grid-template-columns: 1.48fr 0.92fr; }
.split-50 > *, .split-52 > *, .split-54 > *, .split-55 > *, .split-48 > *, .split-62 > * { min-height: 0; min-width: 0; }

.panel {
  min-height: 0;
  border-radius: 18px;
  background: var(--paper);
  border: 1px solid #DCE6F2;
  box-shadow: 0 4px 18px rgba(15, 23, 42, 0.045);
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  overflow: hidden;
}
.compact-panel { justify-content: center; gap: 6px; padding: 14px 18px; }
.panel-heading { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.panel h3 { margin: 0; font-size: 18px; font-weight: 800; color: var(--ink); letter-spacing: -0.2px; }
.panel p { margin: 0; font-size: 15px; line-height: 1.5; color: #334155; }
.panel-body { flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 10px; justify-content: space-between; }

.challenge-card { flex: 1; justify-content: center; gap: 8px; border-left: 4px solid var(--blue-2); }
.inside-note {
  color: #475569;
  border-top: 1px dashed #CBD5E1;
  padding-top: 8px;
  font-size: 14px;
  line-height: 1.45;
}

/* Diagrams & Charts with Dedicated Non-Overlapping Header */
.diagram {
  min-height: 0;
  min-width: 0;
  background: #FFFFFF;
  box-shadow: 0 5px 22px rgba(15, 23, 42, 0.05);
  border-radius: 18px;
  border: 1px solid #DCE6F2;
  display: flex;
  flex-direction: column;
  padding: 10px 14px 12px;
  gap: 6px;
  overflow: hidden;
  flex: 1;
}
.diagram-head {
  flex: 0 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 0 4px;
  height: 22px;
}
.diagram-head span { font-size: 12px; font-weight: 700; color: var(--blue); letter-spacing: 0.3px; }
.diagram-head b {
  font-size: 11.5px;
  font-weight: 700;
  color: #1E40AF;
  background: #EFF6FF;
  border: 1px solid #BFDBFE;
  border-radius: 6px;
  padding: 1px 8px;
}
.diagram-canvas {
  flex: 1;
  min-height: 0;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}
.zoomable { cursor: zoom-in; transition: border-color .15s, box-shadow .15s; }
.zoomable:hover { border-color: var(--blue-2); box-shadow: 0 8px 28px rgba(37, 99, 235, 0.14); }
.flow-svg, .chart-svg { display: block; width: 100%; height: 100%; max-height: 100%; }
.diagram svg text { font-family: 'Inter', ui-sans-serif, system-ui, 'Segoe UI', Arial, sans-serif; }

/* Cards & Tags */
.kpis { display: grid; gap: 12px; min-height: 0; }
.kpis.four { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.kpis.five { grid-template-columns: repeat(5, minmax(0, 1fr)); }

.rule-card, .stack-card, .signal-card, .stat {
  min-width: 0; min-height: 0;
  background: #FFFFFF;
  border: 1px solid #DCE6F2;
  border-radius: 16px;
  padding: 15px 17px;
  display: flex;
  flex-direction: column;
  gap: 7px;
}
.rule-card h4, .stack-card h4 { margin: 2px 0 0; font-size: 16px; font-weight: 800; color: var(--ink); }
.rule-card p, .stack-card p, .signal-card p { margin: 0; font-size: 14.5px; line-height: 1.46; color: #334155; }
.signal-card p code { display: inline-block; margin-top: 2px; font-size: 13px; line-height: 1.5; white-space: normal; }

.stat { justify-content: space-between; padding: 12px 16px; }
.stat-name { font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.9px; font-weight: 800; color: #64748B; }
.stat-value { font-size: 32px; line-height: 1.1; color: var(--blue); font-weight: 800; letter-spacing: -0.8px; }
.stat-bottom { font-size: 13px; line-height: 1.3; color: #475569; }

.tag {
  border: 1px solid #CBD5E1;
  background: #F1F5F9;
  color: #334155;
  white-space: nowrap;
  border-radius: 99px;
  padding: 2px 9px;
  font-size: 11.5px;
  font-weight: 700;
  align-self: flex-start;
}
.tag.high { background: #ECFDF5; color: #166534; border-color: #BBF7D0; }
.tag.medium { background: #FFFBEB; color: #92400E; border-color: #FDE68A; }
.tag.low { background: #FFF1F2; color: #9F1239; border-color: #FECDD3; }
.tag.blue { background: #EFF6FF; color: #1D4ED8; border-color: #BFDBFE; }

/* Tables (larger readable font sizes enabled by tighter copy) */
.compact-table { width: 100%; border-collapse: collapse; font-size: 14.5px; line-height: 1.45; }
.compact-table thead { background: var(--pale); }
.compact-table th {
  text-align: left;
  color: var(--navy);
  padding: 10px 12px;
  font-weight: 800;
  border-bottom: 1.5px solid #BFDBFE;
  font-size: 14px;
}
.compact-table td {
  padding: 10px 12px;
  border-bottom: 1px solid #E2E8F0;
  vertical-align: top;
  color: #1E293B;
}
.compact-table tr:last-child td { border-bottom: none; }
.dense-table-panel { padding: 14px 20px; gap: 10px; }
.dense-table { font-size: 14px; line-height: 1.42; }
.dense-table th { padding: 9px 11px; font-size: 13.5px; }
.dense-table td { padding: 9px 11px; }

.clean-list { margin: 2px 0; padding-left: 18px; display: flex; flex-direction: column; gap: 8px; }
.clean-list li { font-size: 14.5px; line-height: 1.46; color: #334155; }

/* EDA & Screenshots */
.eda-charts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  flex: 1;
  min-height: 0;
}
.img-card {
  margin: 0;
  background: #FFFFFF;
  border: 1px solid #DCE6F2;
  border-radius: 18px;
  padding: 10px 12px 8px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-height: 0;
  overflow: hidden;
  box-shadow: 0 5px 20px rgba(15, 23, 42, 0.04);
}
.img-card img {
  flex: 1;
  min-height: 0;
  width: 100%;
  height: 100%;
  object-fit: contain;
  border-radius: 10px;
  background: #FFFFFF;
}
.img-card figcaption {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  font-weight: 600;
  color: var(--muted);
  padding: 2px 4px;
}
.img-card figcaption b { color: var(--blue); font-size: 12px; white-space: nowrap; }

.shots-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  grid-template-rows: repeat(2, minmax(0, 1fr));
  gap: 14px;
  height: 100%;
  min-height: 0;
}
.shot-card {
  margin: 0;
  background: #FFFFFF;
  border: 1px solid #DCE6F2;
  border-radius: 16px;
  padding: 8px 10px 9px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-height: 0;
  overflow: hidden;
  box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
}
.shot-img-wrap {
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #F8FAFC;
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid #E2E8F0;
}
.shot-img-wrap img { width: 100%; height: 100%; object-fit: contain; }
.shot-card figcaption { display: flex; flex-direction: column; gap: 2px; }
.shot-card strong { font-size: 14px; color: var(--blue); }
.shot-card span { font-size: 12.5px; color: #475569; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* Math Formatting on Slide 20 */
.math-panel { justify-content: space-between; }
.formula-hero {
  background: linear-gradient(135deg, #0F2A56 0%, #1D4ED8 100%);
  color: #FFFFFF;
  border-radius: 14px;
  padding: 16px 20px;
  font-size: 27px;
  font-weight: 700;
  text-align: center;
  letter-spacing: -0.3px;
}
.formula-hero b { color: #7DD3FC; }
.formula-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.formula-box {
  background: #F8FAFC;
  border: 1px solid #DCE6F2;
  border-radius: 12px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.formula-box small { font-size: 12px; font-weight: 700; color: var(--muted); text-transform: uppercase; }
.math-expr { font-size: 19px; font-weight: 800; color: var(--ink); display: flex; align-items: center; gap: 6px; min-height: 44px; }
.formula-box > span { font-size: 13.5px; color: #475569; }
.frac { display: inline-flex; flex-direction: column; align-items: center; vertical-align: middle; font-size: 15px; line-height: 1.1; margin: 0 3px; }
.frac > span:first-child { border-bottom: 1.8px solid var(--ink); padding: 0 5px 2px; }
.frac > span:last-child { padding: 2px 5px 0; }
.mmr-box {
  background: #EFF6FF;
  border: 1px solid #BFDBFE;
  border-radius: 12px;
  padding: 12px 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-size: 15px;
}
.mmr-box strong { color: #1E40AF; }
.mmr-box span { font-weight: 800; color: var(--ink); font-size: 16px; }
.context-strip {
  background: #FFFFFF;
  border: 1px solid #DCE6F2;
  border-left: 4px solid var(--teal);
  border-radius: 12px;
  padding: 9px 16px;
  font-size: 14.5px;
  color: #334155;
}

/* Floating Navigation & Overlays */
#progress {
  position: fixed;
  top: 0; left: 0;
  height: 4px;
  width: 0;
  background: linear-gradient(90deg, var(--blue-2), #38BDF8);
  z-index: 60;
  transition: width 0.18s ease;
}
#toolbar {
  position: fixed;
  right: 16px;
  bottom: 14px;
  z-index: 50;
  display: flex;
  gap: 6px;
  align-items: center;
  padding: 5px 8px;
  background: #0F172AE8;
  border: 1px solid #93C5FD38;
  border-radius: 14px;
  backdrop-filter: blur(12px);
  box-shadow: 0 6px 26px rgba(2, 6, 23, 0.55);
}
#toolbar button {
  background: #FFFFFF14;
  color: #E2E8F0;
  border: 0;
  border-radius: 9px;
  padding: 6px 11px;
  font-size: 12.5px;
  font-weight: 700;
}
#toolbar button:hover { background: #3B82F644; color: #FFFFFF; }
#slideCounter {
  font-size: 13px;
  color: #7DD3FC;
  font-weight: 800;
  padding: 0 6px;
  min-width: 58px;
  text-align: center;
}

.overlay {
  display: none;
  position: fixed;
  inset: 0;
  background: #0B1220ED;
  z-index: 80;
  backdrop-filter: blur(8px);
  padding: 32px;
  overflow: auto;
}
.overlay.open { display: block; }
.overlay-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: #FFFFFF;
  max-width: 1420px;
  margin: 0 auto 20px;
}
.overlay-header h2 { margin: 0; font-size: 25px; }
.overlay-header button {
  background: #FFFFFF22;
  border: 1px solid #93C5FD50;
  border-radius: 10px;
  color: #FFFFFF;
  font-size: 15px;
  font-weight: 700;
  padding: 8px 16px;
}
.overlay-box {
  background: #FFFFFF;
  border-radius: 18px;
  max-width: 1360px;
  margin: auto;
  padding: 28px 34px;
  color: var(--ink);
}
.journey-table { width: 100%; border-collapse: collapse; font-size: 15px; line-height: 1.45; }
.journey-table th { background: var(--pale); color: var(--navy); padding: 12px 14px; text-align: left; font-weight: 800; }
.journey-table td { padding: 12px 14px; border-bottom: 1px solid #E2E8F0; vertical-align: middle; }
.journey-table tr:hover td { background: #F8FAFC; }
.journey-jump {
  background: var(--blue);
  color: #FFFFFF;
  border: 0;
  border-radius: 8px;
  padding: 6px 12px;
  font-size: 13px;
  font-weight: 700;
  white-space: nowrap;
}

.overview-group { max-width: 1420px; margin: 0 auto 22px; }
.overview-group-title {
  color: #7DD3FC;
  font-size: 14px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 1px;
  margin: 0 0 10px;
}
.overview-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
.overview-card {
  border: 1px solid #FFFFFF25;
  border-radius: 14px;
  padding: 15px 17px;
  text-align: left;
  background: #FFFFFF;
  color: var(--ink);
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.overview-card b { color: var(--blue); font-size: 12px; letter-spacing: 0.7px; }
.overview-card strong { font-size: 15.5px; line-height: 1.28; }
.overview-card span { font-size: 12.5px; color: var(--muted); }
.overview-card.current { box-shadow: 0 0 0 3px #38BDF8; }

.notes-modal-card {
  background: #FFFFFF;
  border-radius: 18px;
  max-width: 1020px;
  margin: auto;
  padding: 28px 36px;
  line-height: 1.58;
  font-size: 16px;
}
.notes-modal-card h3 { margin: 0 0 14px; color: var(--navy); font-size: 20px; }
.notes-modal-card ul, .notes-modal-card ol { margin: 8px 0; padding-left: 22px; }
.notes-modal-card li { margin: 7px 0; }
.notes-takeaway {
  background: #EFF6FF;
  border-left: 4px solid var(--blue-2);
  border-radius: 10px;
  padding: 12px 16px;
  margin-bottom: 18px;
  color: #1E3A8A;
  font-weight: 600;
}

#zoomContainer {
  max-width: 1500px;
  height: calc(100vh - 130px);
  margin: auto;
  background: #FFFFFF;
  border-radius: 18px;
  padding: 22px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
}
#zoomContainer svg { width: 100%; height: 100%; max-height: 100%; }
#zoomContainer img { max-width: 100%; max-height: calc(100% - 44px); object-fit: contain; border-radius: 10px; }
.zoom-caption { font-size: 15px; font-weight: 700; color: var(--ink); text-align: center; }

.help-grid {
  max-width: 820px;
  margin: 24px auto;
  background: #FFFFFF;
  border-radius: 18px;
  padding: 30px 36px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px 28px;
  font-size: 16px;
}
.help-grid div { display: flex; align-items: center; gap: 12px; }
.help-grid b {
  display: inline-flex;
  justify-content: center;
  min-width: 82px;
  padding: 5px 10px;
  border-radius: 8px;
  background: var(--pale);
  color: var(--blue);
  font-size: 13px;
}

@media print {
  @page { size: 1600px 900px; margin: 0; }
  html, body { width: auto; height: auto; overflow: visible; background: #FFFFFF; }
  #deck { position: static; overflow: visible; }
  .slide {
    display: block !important;
    position: relative !important;
    left: 0 !important; top: 0 !important;
    transform: none !important;
    box-shadow: none !important;
    page-break-after: always;
    break-after: page;
  }
  #toolbar, #progress, .overlay, .diagram-head b { display: none !important; }
}
"""

JS_TEXT = """
const TOTAL = ORDER.length;
let idx = 0;
let zoomGallery = [];
let zoomGalleryIdx = -1;

const $ = (id) => document.getElementById(id);
const slides = ORDER.map((id) => $(id));

function scaleStage() {
  const s = Math.max(0.2, Math.min((window.innerWidth - 36) / 1600, (window.innerHeight - 54) / 900));
  const left = Math.max(0, (window.innerWidth - 1600 * s) / 2);
  const top = Math.max(0, (window.innerHeight - 900 * s) / 2 - 14);
  for (const el of slides) {
    el.style.transform = `scale(${s})`;
    el.style.left = `${left}px`;
    el.style.top = `${top}px`;
  }
}

function goto(newIdx) {
  idx = Math.max(0, Math.min(TOTAL - 1, newIdx));
  slides.forEach((el, i) => el.classList.toggle('active', i === idx));
  $('slideCounter').textContent = `${idx + 1} / ${TOTAL}`;
  $('progress').style.width = `${((idx + 1) / TOTAL) * 100}%`;
  const cur = SLIDE_META[idx];
  document.title = `Slide ${cur.num}/${TOTAL} (${cur.buoc}) — BC02 Market Trends`;
  const targetHash = '#' + ORDER[idx];
  if (location.hash !== targetHash) history.replaceState(null, '', targetHash);
}

function move(delta) {
  if (isOverlayOpen()) return;
  goto(idx + delta);
}

function isOverlayOpen() {
  return !!document.querySelector('.overlay.open');
}

function hideOverlays() {
  document.querySelectorAll('.overlay.open').forEach((el) => el.classList.remove('open'));
}

function showJourney() {
  hideOverlays();
  $('journeyOverlay').classList.add('open');
}

function showOverview() {
  hideOverlays();
  const renderCards = (items) => items.map(({ s, sIdx }) => `
    <button class="overview-card ${sIdx === idx ? 'current' : ''}" onclick="hideOverlays();goto(${sIdx})">
      <b>SLIDE ${String(s.num).padStart(2, '0')} · ${s.buoc}</b>
      <strong>${s.title}</strong>
    </button>
  `).join('');

  const introItems = SLIDE_META.map((s, sIdx) => ({ s, sIdx })).filter(({ s }) => s.num <= 2);
  let html = `<div class="overview-group"><div class="overview-group-title">Mở đầu &amp; Mục lục (Slide 1–2)</div><div class="overview-grid">${renderCards(introItems)}</div></div>`;

  html += CHANGS.map((ch) => {
    const items = SLIDE_META.map((s, sIdx) => ({ s, sIdx })).filter(({ s }) => String(s.chang_num) === String(ch.num) && s.num >= 3);
    return `<div class="overview-group"><div class="overview-group-title">Chặng ${ch.num} · ${ch.title} (Slide ${ch.slides})</div><div class="overview-grid">${renderCards(items)}</div></div>`;
  }).join('');

  $('overviewContainer').innerHTML = html;
  $('overviewOverlay').classList.add('open');
}

function showNotes() {
  hideOverlays();
  const s = SLIDE_META[idx];
  $('notesTitle').textContent = `Ghi chú diễn giả · Slide ${s.num} (${s.buoc}) — ${s.title}`;
  const take = s.takeaway ? `<div class="notes-takeaway">Thông điệp chính: ${s.takeaway}</div>` : '';
  $('notesBody').innerHTML = take + (s.notes_html || '<p>Không có ghi chú riêng cho slide này.</p>');
  $('notesOverlay').classList.add('open');
}

function renderZoomImage(entry) {
  $('zoomNav').style.display = zoomGallery.length > 1 ? 'flex' : 'none';
  $('zoomContainer').innerHTML = `
    <img src="${entry.src}" alt="${entry.caption}"/>
    <div class="zoom-caption">${entry.caption} (${zoomGalleryIdx + 1}/${zoomGallery.length})</div>
  `;
}

function stepZoom(delta) {
  if (zoomGallery.length <= 1) return;
  zoomGalleryIdx = (zoomGalleryIdx + delta + zoomGallery.length) % zoomGallery.length;
  renderZoomImage(zoomGallery[zoomGalleryIdx]);
}

function openZoomForElement(elem) {
  hideOverlays();
  zoomGallery = [];
  zoomGalleryIdx = -1;
  if (elem.dataset.zoomImg) {
    const allImgs = [...slides[idx].querySelectorAll('[data-zoom-img]')];
    zoomGallery = allImgs.map((el) => ({ src: el.dataset.zoomImg, caption: el.dataset.zoomCaption || '' }));
    zoomGalleryIdx = Math.max(0, allImgs.indexOf(elem));
    renderZoomImage(zoomGallery[zoomGalleryIdx]);
    $('graphicOverlay').classList.add('open');
    return;
  }
  const svg = elem.querySelector('svg');
  if (!svg) return;
  $('zoomNav').style.display = 'none';
  $('zoomContainer').innerHTML = svg.outerHTML;
  $('graphicOverlay').classList.add('open');
}

function zoomActiveGraphic() {
  const curSlide = slides[idx];
  const imgEl = curSlide.querySelector('[data-zoom-img]');
  if (imgEl) { openZoomForElement(imgEl); return; }
  const diag = curSlide.querySelector('.diagram');
  if (diag) { openZoomForElement(diag); }
}

function showHelp() {
  hideOverlays();
  $('helpOverlay').classList.add('open');
}

function toggleFullscreen() {
  if (document.fullscreenElement) document.exitFullscreen();
  else document.documentElement.requestFullscreen?.();
}

document.addEventListener('click', (e) => {
  const z = e.target.closest('.zoomable');
  if (z && slides[idx].contains(z)) {
    openZoomForElement(z);
  }
});

document.addEventListener('keydown', (e) => {
  if (e.target.matches('input,textarea,[contenteditable="true"]')) return;
  const key = e.key;
  if (key === 'Escape') { hideOverlays(); return; }
  if ($('graphicOverlay').classList.contains('open') && zoomGallery.length > 1) {
    if (key === 'ArrowRight' || key === ' ') { e.preventDefault(); stepZoom(1); return; }
    if (key === 'ArrowLeft') { e.preventDefault(); stepZoom(-1); return; }
  }
  if (isOverlayOpen()) return;
  if (['ArrowRight', 'ArrowDown', 'PageDown', ' '].includes(key)) { e.preventDefault(); move(1); }
  else if (['ArrowLeft', 'ArrowUp', 'PageUp', 'Backspace'].includes(key)) { e.preventDefault(); move(-1); }
  else if (key === 'Home') { e.preventDefault(); goto(0); }
  else if (key === 'End') { e.preventDefault(); goto(TOTAL - 1); }
  else if (key.toLowerCase() === 'm') showJourney();
  else if (key.toLowerCase() === 'o') showOverview();
  else if (key.toLowerCase() === 'n') showNotes();
  else if (key.toLowerCase() === 'g') zoomActiveGraphic();
  else if (key.toLowerCase() === 'f') toggleFullscreen();
  else if (key === '?') showHelp();
});

window.addEventListener('resize', scaleStage);
window.addEventListener('hashchange', () => {
  const pos = ORDER.indexOf(location.hash.slice(1));
  if (pos >= 0 && pos !== idx) goto(pos);
});

scaleStage();
const initIdx = ORDER.indexOf(location.hash.slice(1));
goto(initIdx >= 0 ? initIdx : 0);
"""


def build_html() -> None:
    md_text = MD_PATH.read_text(encoding="utf-8")
    brand_svg = BRAND_MARK_PATH.read_text(encoding="utf-8").strip()
    journey_rows, changs, slides_meta = parse_markdown_deck(md_text)

    if len(slides_meta) != 28:
        raise RuntimeError(f"Expected 28 slides after injecting TOC, found {len(slides_meta)}")
    if len(changs) != 7:
        raise RuntimeError(f"Expected 7 Changs in markdown, found {len(changs)}")

    total_slides = len(slides_meta)
    slide_articles: list[str] = []

    for s in slides_meta:
        is_cover = s.num == 1
        cls = "slide cover" if is_cover else "slide standard"
        short_take = SHORT_TAKEAWAYS.get(s.num, s.takeaway)
        header_html = ""
        if not is_cover:
            eyebrow_prefix = "MỤC LỤC" if s.num == 2 else f"CHẶNG {s.chang_num} · {escape(s.chang_title)}"
            header_html = (
                f'<header class="slide-header">'
                f'<div class="eyebrow">{eyebrow_prefix} '
                f'<span class="sep">|</span> <span class="buoc-pill">{escape(s.buoc)}</span></div>'
                f'<h1>{escape(s.title)}</h1>'
                f'<p class="takeaway">{md_inline_to_html(short_take)}</p>'
                f'</header>'
            )

        chips = [
            f'<button class="chang-chip{" active" if s.num == 2 else ""}" title="Trang Mục lục (Slide 2)" onclick="goto(1)">ML</button>'
        ]
        for ch in changs:
            c_num = int(ch["num"])
            first_idx = int(ch["first_slide"]) - 1
            act = " active" if (s.num != 2 and c_num == s.chang_num) else ""
            chips.append(
                f'<button class="chang-chip{act}" title="Chặng {c_num}: {escape(ch["title"])}" '
                f'onclick="goto({first_idx})">C{c_num}</button>'
            )

        foot_logo = inline_brand_mark(brand_svg, f"foot-{s.num}")
        footer_html = (
            f'<footer class="slide-footer">'
            f'<div class="foot-brand"><span class="foot-logo">{foot_logo}</span>'
            f'<span>BC02 Market Trends · Cập nhật 27/11/2026</span></div>'
            f'<div class="foot-changs">{"".join(chips)}</div>'
            f'<div class="foot-right"><span>{escape(s.buoc)}</span>'
            f'<span class="foot-sep">·</span><span>Slide {s.num} <span class="slide-tot">/ {total_slides}</span></span></div>'
            f'</footer>'
        )

        body_inner = render_slide_body(s.num, brand_svg, changs, journey_rows)
        slide_articles.append(
            f'<article id="slide-{s.num}" class="{cls}" data-chang="{s.chang_num}" '
            f'data-buoc="{escape(s.buoc)}" data-title="{escape(s.title)}">'
            f'<div class="texture"></div>'
            f'{header_html}'
            f'<main class="slide-body">{body_inner}</main>'
            f'{footer_html}'
            f'</article>'
        )

    journey_tr = []
    for ch, row in zip(changs, journey_rows):
        first_idx = int(ch["first_slide"]) - 1
        journey_tr.append(
            f'<tr>'
            f'<td>{md_inline_to_html(row["chang"])}</td>'
            f'<td><strong>{escape(row["buoc"])}</strong></td>'
            f'<td><code>Slide {escape(row["slides"])}</code></td>'
            f'<td>{md_inline_to_html(row["handoff"])}</td>'
            f'<td><button class="journey-jump" onclick="hideOverlays();goto({first_idx})">Mở Chặng {ch["num"]}</button></td>'
            f'</tr>'
        )

    order_json = json.dumps([f"slide-{s.num}" for s in slides_meta], ensure_ascii=False)
    changs_json = json.dumps(changs, ensure_ascii=False)
    meta_json = json.dumps(
        [
            {
                "num": s.num,
                "chang_num": s.chang_num,
                "chang_title": s.chang_title,
                "buoc": s.buoc,
                "title": s.title,
                "takeaway": md_inline_to_html(s.takeaway),
                "notes_html": s.notes_html,
            }
            for s in slides_meta
        ],
        ensure_ascii=False,
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <meta name="color-scheme" content="light"/>
  <title>BC02 Market Trends · Trình bày 7 Chặng · {total_slides} Slide (27/11/2026)</title>
  <style>{CSS_TEXT}</style>
</head>
<body>
  <div id="progress"></div>
  <main id="deck">
    {"".join(slide_articles)}
  </main>

  <nav id="toolbar" aria-label="Điều khiển trình chiếu">
    <button onclick="move(-1)" title="Slide trước (Phím mũi tên trái)">Trước</button>
    <span id="slideCounter">1 / {total_slides}</span>
    <button onclick="move(1)" title="Slide sau (Phím mũi tên phải / Space)">Sau</button>
    <button onclick="goto(1)" title="Mở trang Mục lục (Slide 2)">Mục lục</button>
    <button onclick="showJourney()" title="Bản đồ Hành trình 7 Chặng (Phím M)">Hành trình [M]</button>
    <button onclick="showNotes()" title="Ghi chú diễn giả (Phím N)">Ghi chú [N]</button>
    <button onclick="showOverview()" title="Tổng quan {total_slides} Slide (Phím O)">Tổng quan [O]</button>
    <button onclick="zoomActiveGraphic()" title="Phóng to sơ đồ/biểu đồ/ảnh (Phím G)">Phóng to [G]</button>
    <button onclick="toggleFullscreen()" title="Toàn màn hình (Phím F)">Toàn màn [F]</button>
    <button onclick="showHelp()" title="Hướng dẫn phím tắt (Phím ?)">[?]</button>
  </nav>

  <div id="journeyOverlay" class="overlay" role="dialog" aria-modal="true" aria-label="Bản đồ Hành trình 7 Chặng">
    <div class="overlay-header">
      <h2>Bản đồ Hành trình Xây dựng Sản phẩm (7 Chặng · Bước 0 → Bước 21)</h2>
      <button onclick="hideOverlays()">Đóng [Esc]</button>
    </div>
    <div class="overlay-box">
      <table class="journey-table">
        <thead>
          <tr><th style="width:24%">Chặng &amp; Câu hỏi cốt lõi</th><th style="width:15%">Bước</th><th style="width:11%">Slide</th><th>Nội dung chuyển giao sang chặng tiếp theo</th><th style="width:11%">Điều hướng</th></tr>
        </thead>
        <tbody>{"".join(journey_tr)}</tbody>
      </table>
    </div>
  </div>

  <div id="overviewOverlay" class="overlay" role="dialog" aria-modal="true" aria-label="Tổng quan {total_slides} Slide">
    <div class="overlay-header">
      <h2>Tổng quan {total_slides} Slide theo 7 Chặng</h2>
      <button onclick="hideOverlays()">Đóng [Esc]</button>
    </div>
    <div id="overviewContainer"></div>
  </div>

  <div id="notesOverlay" class="overlay" role="dialog" aria-modal="true" aria-label="Ghi chú diễn giả">
    <div class="overlay-header">
      <h2>Ghi chú diễn giả (Speaker Notes)</h2>
      <button onclick="hideOverlays()">Đóng [Esc]</button>
    </div>
    <div class="notes-modal-card">
      <h3 id="notesTitle"></h3>
      <div id="notesBody"></div>
    </div>
  </div>

  <div id="graphicOverlay" class="overlay" role="dialog" aria-modal="true" aria-label="Phóng to trực quan">
    <div class="overlay-header">
      <h2>Chế độ Phóng to Trực quan</h2>
      <div style="display:flex;gap:10px;align-items:center">
        <div id="zoomNav" style="display:none;gap:8px">
          <button onclick="stepZoom(-1)">Ảnh trước [←]</button>
          <button onclick="stepZoom(1)">Ảnh sau [→]</button>
        </div>
        <button onclick="hideOverlays()">Đóng [Esc]</button>
      </div>
    </div>
    <div id="zoomContainer"></div>
  </div>

  <div id="helpOverlay" class="overlay" role="dialog" aria-modal="true" aria-label="Phím tắt trình chiếu">
    <div class="overlay-header">
      <h2>Phím tắt Trình chiếu &amp; Thao tác Nhanh</h2>
      <button onclick="hideOverlays()">Đóng [Esc]</button>
    </div>
    <div class="help-grid">
      <div><b>→ / Space</b><span>Chuyển sang slide tiếp theo</span></div>
      <div><b>← / Back</b><span>Quay lại slide trước đó</span></div>
      <div><b>Home / End</b><span>Nhảy tới slide đầu / slide cuối</span></div>
      <div><b>M</b><span>Mở Bản đồ Hành trình 7 Chặng</span></div>
      <div><b>N</b><span>Mở Ghi chú diễn giả của slide</span></div>
      <div><b>O</b><span>Mở Tổng quan {total_slides} slide theo 7 Chặng</span></div>
      <div><b>G / Click</b><span>Phóng to sơ đồ, biểu đồ hoặc ảnh</span></div>
      <div><b>F / Esc</b><span>Bật toàn màn hình / Đóng cửa sổ</span></div>
    </div>
  </div>

  <script>
    const ORDER = {order_json};
    const CHANGS = {changs_json};
    const SLIDE_META = {meta_json};
    {JS_TEXT}
  </script>
</body>
</html>
"""
    OUT_PATH.write_text(html_doc, encoding="utf-8")
    print(f"Generated {OUT_PATH} ({len(html_doc):,} bytes, {len(slides_meta)} slides)")


if __name__ == "__main__":
    build_html()
