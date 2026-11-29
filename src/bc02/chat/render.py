"""Shared evidence-grounded answer composer and presentation helpers.

Nothing here invents claims or alters verified numbers, dates, units, conditions or citations.
This module handles safe sentence deduplication (only when citations and figures are already
covered), coherent paragraph grouping, Vietnamese dd/mm/yyyy date display, human-readable
source records, and shared natural-language formatting across chatbot, entity discovery,
tracking commands, and monitoring updates.
"""

import json
import re
from collections.abc import Sequence
from typing import Any

from bc02.pipeline.insights import MISSING, fact_date_label, plain

# A date that is not part of a URL, file name or longer number.
ISO_DATE = re.compile(r"(?<![\w/.=-])(\d{4})-(\d{2})-(\d{2})(?![\w/=-]|\.\d)")
URL = re.compile(r"https?://\S+")
# Lines that carry their own Markdown structure never join a paragraph.
BLOCK_START = re.compile(r"^\s*(?:\||[-*+]\s|#|>|\d+\.\s)")
# A longer group keeps its first sentence apart so the direct answer stays visible.
LEAD_GROUP = 4
DIGIT_TOKEN = re.compile(r"\d+(?:[.,]\d+)*")
WORD_TOKEN = re.compile(r"[a-z0-9]+")
PRESERVE_MARKERS = ("cần kiểm tra", "chưa có thông tin", "chưa đủ căn cứ", "cộng dồn")

# Labels for the fields a stored tool record can show to a reader. Fields without a label
# are internal identifiers and stay hidden.
RECORD_LABELS = {
    "entity": "Thực thể",
    "title": "Tin",
    "summary": "Tóm tắt",
    "country": "Quốc gia",
    "kind_label": "Loại số liệu",
    "value": "Giá trị",
    "unit": "Đơn vị",
    "as_of": "Thời điểm áp dụng",
    "before": "Giá trị trước",
    "after": "Giá trị sau",
    "before_week": "Kỳ trước",
    "after_week": "Kỳ sau",
    "before_as_of": "Mốc của giá trị trước",
    "after_as_of": "Mốc của giá trị sau",
    "direction": "Chiều thay đổi",
    "absolute_change": "Mức chênh",
    "week": "Tuần",
    "report_weeks": "Kỳ được tra",
    "weeks": "Kỳ",
    "countries": "Quốc gia",
    "domains": "Phạm vi",
    "countries_without_published_rows": "Quốc gia chưa có tin đã xuất bản",
    "filters": "Bộ lọc",
    "matched_rows": "Số tin khớp",
    "topic": "Chủ đề",
    "counts": "Số tin theo tuần",
    "total": "Tổng",
    "note": "Ghi chú",
    "evidence": "Mức bằng chứng",
    "headline": "Điểm đáng chú ý",
    "gap": "Khoảng trống",
    "review_status": "Trạng thái",
    "empty_reason": "Lý do chưa có kết quả",
    "comparison_date": "Mốc đối chiếu",
    "claims": "Nhận định trong nguồn",
    "facts": "Số liệu",
    "contradictions": "Giá trị mâu thuẫn",
    "field": "Trường",
    "values": "Các giá trị",
    "text": "Nội dung",
}


def local_dates(text: str) -> str:
    """Show ISO dates as dd/mm/yyyy, leaving links untouched."""
    parts: list[str] = []
    end = 0
    for match in URL.finditer(text):
        parts.append(ISO_DATE.sub(r"\3/\2/\1", text[end : match.start()]))
        parts.append(match[0])
        end = match.end()
    parts.append(ISO_DATE.sub(r"\3/\2/\1", text[end:]))
    return "".join(parts)


def _normalized_digits(text: str) -> set[str]:
    return {re.sub(r"[.,]", "", item) for item in DIGIT_TOKEN.findall(local_dates(text))}


def _content_words(text: str) -> set[str]:
    return {word for word in WORD_TOKEN.findall(plain(local_dates(text))) if len(word) >= 2}


def deduplicate_sentences(
    sentences: Sequence[dict[str, Any]],
    *,
    model_sentences: int = 0,
) -> tuple[list[dict[str, Any]], int]:
    """Drop redundant sentences only when citations, figures and caveats are already covered.

    Preserves exact order and returns (kept_sentences, adjusted_model_sentences). Never drops a
    sentence that introduces a new citation, number, date, review flag or substantive detail.
    """
    kept: list[dict[str, Any]] = []
    kept_meta: list[tuple[frozenset[str], set[str], set[str], str, str]] = []
    kept_model = 0
    for index, sentence in enumerate(sentences):
        text = str(sentence.get("text", "")).strip()
        cites = frozenset(str(item) for item in sentence.get("citations", ()))
        digits = _normalized_digits(text)
        words = _content_words(text)
        norm = plain(local_dates(text))
        # Rows of a brief table about different subjects are never duplicates (brief-v1).
        label = plain(str(sentence.get("label", "")))
        duplicate = False
        for prev_cites, prev_digits, prev_words, prev_norm, prev_label in kept_meta:
            if not cites or not cites <= prev_cites or label != prev_label:
                continue
            if norm == prev_norm:
                duplicate = True
                break
            if digits - prev_digits:
                continue
            # Preserve any sentence carrying a review flag or caveat not yet stated.
            if any(
                marker in norm and marker not in prev_norm
                for marker in (plain(m) for m in PRESERVE_MARKERS)
            ):
                continue
            if words and len(words & prev_words) / len(words) >= 0.85:
                duplicate = True
                break
        if duplicate:
            continue
        kept.append(sentence)
        kept_meta.append((cites, digits, words, norm, label))
        if index < model_sentences:
            kept_model += 1
    return kept, kept_model


def paragraphs(lines: Sequence[str], subjects: Sequence[frozenset[str]]) -> str:
    """Join consecutive lines about the same published story into one paragraph.

    subjects[i] holds the story or item IDs cited by lines[i]. A line joins the open
    paragraph only when it cites exactly the subjects of the line that opened it, so an
    opening comparison cannot pull the lines about each country into one block. Order never
    changes.
    """
    groups: list[list[str]] = []
    anchor: frozenset[str] = frozenset()
    for line, keys in zip(lines, subjects, strict=True):
        plain_line = "\n" not in line and not BLOCK_START.match(line)
        if groups and plain_line and keys and keys == anchor:
            groups[-1].append(line)
            continue
        groups.append([line])
        anchor = keys if plain_line else frozenset()
    result: list[str] = []
    for group in groups:
        if len(group) >= LEAD_GROUP:
            result.extend([group[0], " ".join(group[1:])])
        else:
            result.append(" ".join(group))
    return "\n\n".join(result)


def join_natural_vi(items: Sequence[str]) -> str:
    """Join Vietnamese list items naturally (a, b và c)."""
    cleaned = [item.strip() for item in items if item and item.strip()]
    if not cleaned:
        return ""
    if len(cleaned) == 1:
        return cleaned[0]
    if len(cleaned) == 2:
        return f"{cleaned[0]} và {cleaned[1]}"
    return ", ".join(cleaned[:-1]) + f" và {cleaned[-1]}"


def format_fact_phrase(fact: dict[str, Any]) -> str:
    """Format one verified fact record cleanly in Vietnamese without internal field names."""
    entity = str(fact.get("entity", "")).strip()
    value = str(fact.get("value", "")).strip()
    unit = str(fact.get("unit", "")).strip()
    as_of = str(fact.get("as_of", "")).strip()
    amount = value
    if unit and unit != MISSING and unit.casefold() not in value.casefold():
        amount = f"{value} {unit}"
    phrase = f"{entity}: {amount}" if entity else amount
    if as_of and as_of != MISSING:
        phrase += f" ({fact_date_label(str(fact.get('kind', '')))} {local_dates(as_of)})"
    return phrase


def _value(value: Any, names: dict[str, str]) -> str:
    if isinstance(value, dict):
        # Unlabelled keys are internal, except weeks used as keys of a count table.
        items = [
            f"{RECORD_LABELS.get(key) or local_dates(key)}: {_value(item, names)}"
            for key, item in value.items()
            if (key in RECORD_LABELS or ISO_DATE.fullmatch(key)) and item not in (None, "", [], {})
        ]
        return "; ".join(items)
    if isinstance(value, list):
        return ", ".join(_value(item, names) for item in value)
    text = str(value)
    return local_dates(names.get(text, text))


def readable_record(text: str, names: dict[str, str] | None = None) -> str:
    """Turn a stored JSON record into a Vietnamese line; other text is returned as is.

    names maps stored codes such as scope IDs to their display names.
    """
    try:
        data = json.loads(text)
    except ValueError:
        return text
    if not isinstance(data, dict):
        return text
    shown = [
        f"{RECORD_LABELS[key]}: {_value(value, names or {})}"
        for key, value in data.items()
        if key in RECORD_LABELS and value not in (None, "", [], {})
    ]
    return " · ".join(shown) if shown else text
