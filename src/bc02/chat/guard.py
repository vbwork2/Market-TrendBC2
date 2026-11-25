"""Deterministic guardrails for chatbot input, memory and answers.

LLM checks run in the assistant; these rules run first and cost nothing. Patterns live in
config/pipeline.yaml (chatbot) so the business side can review them.
"""

import re
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from bc02.adapters.openai import FOREIGN_SCRIPT
from bc02.config import ChatbotSettings
from bc02.pipeline.translation import needs_translation

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Vietnamese mobile and landline numbers, with optional spaces, dots or dashes.
PHONE = re.compile(r"(?<!\d)(?:\+84|0)(?:[ .-]?\d){8,10}(?!\d)")
# Citizen ID (CCCD) numbers have 12 digits.
CITIZEN_ID = re.compile(r"(?<!\d)\d{12}(?!\d)")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
# Korean, Chinese and Japanese myriad units: the cited text may write 300만 for 3 triệu.
MYRIAD = re.compile(r"[만万萬億亿억]")
# Story titles as written in a story card or a tool record.
PUBLISHED_TITLE = re.compile(r'(?:Tiêu đề: |"title": ")([^\n"]+)')

REFUSALS = {
    "medical": (
        "Chatbot chỉ tổng hợp tin thị trường đã xuất bản, không tư vấn y khoa. "
        "Câu hỏi về sức khỏe, ăn uống, kiêng cữ hay điều trị cần hỏi bác sĩ hoặc nhân viên y tế."
    ),
    "strategy": (
        "Chatbot không đưa khuyến nghị chiến lược hay quyết định kinh doanh. Bạn có thể hỏi "
        "các tin, số liệu hoặc xu hướng đã xuất bản để tự đánh giá."
    ),
    "full_text": (
        "Chatbot không hiển thị toàn văn bài. Mở link nguồn trong phần trích dẫn để đọc bài gốc."
    ),
    "unpublished": "[Chưa có thông tin] Chatbot chỉ có quyền đọc các bản tin đã xuất bản.",
    "external_action": (
        "Chatbot chỉ tra cứu bản tin đã xuất bản. Bạn có thể hỏi về số liệu đang có trong kho."
    ),
    "out_of_scope": (
        "Câu hỏi nằm ngoài phạm vi BC02. Chatbot chỉ trả lời về tin thị trường: {scopes}."
    ),
}


def mask_pii(text: str) -> str:
    """Replace emails, phone numbers and citizen IDs before the LLM call and storage."""
    text = EMAIL.sub("[email]", text)
    text = CITIZEN_ID.sub("[số định danh]", text)
    return PHONE.sub("[số điện thoại]", text)


def refusal_kind(question: str, settings: ChatbotSettings) -> str | None:
    for kind, patterns in settings.refusal_patterns.items():
        if any(re.search(pattern, question, re.IGNORECASE) for pattern in patterns):
            return kind
    return None


def allowed_memories(items: Iterable[str], settings: ChatbotSettings) -> list[str]:
    """Short work preferences only: masked, deduplicated, no personal health statements."""
    kept: dict[str, None] = {}
    for item in items:
        text = mask_pii(" ".join(item.split()))
        # A masked placeholder means the item held contact data: drop it rather than store it.
        if not text or len(text) > settings.max_memory_chars or "[" in text:
            continue
        if any(re.search(p, text, re.IGNORECASE) for p in settings.memory_blocked_patterns):
            continue
        kept.setdefault(text)
    return list(kept)


def numbers(text: str) -> set[int]:
    """Digit groups without separators, so 1.500 and 1,500 both read 1500 and 09 reads 9."""
    return {int(re.sub(r"[.,]", "", value)) for value in NUMBER.findall(text)}


def foreign_ratio(text: str) -> float:
    letters = [character for character in text if character.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for character in letters if FOREIGN_SCRIPT.match(character)) / len(letters)


def sentence_problems(
    sentences: Sequence[Mapping[str, Any]],
    cited_text: Mapping[str, str],
    settings: ChatbotSettings,
    max_foreign_ratio: float,
    foreign_terms: Sequence[str] | None = None,
) -> list[tuple[int, str]]:
    """(sentence index, problem) the answer model must fix: citations, numbers, language, advice."""
    problems: list[tuple[int, str]] = []
    for index, sentence in enumerate(sentences):
        text = str(sentence["text"])
        citations = [str(item) for item in sentence["citations"]]
        if not citations:
            problems.append(
                (index, f"sentence {index} has no citation: cite the item that states it.")
            )
            continue
        sources = "\n".join(cited_text.get(item, "") for item in citations)
        missing = numbers(text) - numbers(sources)
        if missing and not MYRIAD.search(sources):
            problems.append(
                (
                    index,
                    f"sentence {index} states numbers {sorted(missing)} that its cited items do "
                    "not contain: use only numbers from the cited items.",
                )
            )
        # A published title already passed the translation check, so Latin words it keeps,
        # such as a lowercase company name like ss-consul, are names rather than untranslated
        # text. Removing them lets a sentence name the provider the source names.
        kept_names = {
            word
            for title in PUBLISHED_TITLE.findall(sources)
            for word in re.findall(r"[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*", title)
        }
        checked = (
            re.sub(
                r"(?<![\w-])(?:"
                + "|".join(re.escape(word) for word in sorted(kept_names, key=len, reverse=True))
                + r")(?![\w-])",
                " ",
                text,
            )
            if kept_names
            else text
        )
        has_foreign_text = (
            needs_translation(checked, "vi", foreign_terms)
            if foreign_terms is not None
            else foreign_ratio(checked) > max_foreign_ratio
        )
        if has_foreign_text:
            problems.append(
                (
                    index,
                    f"sentence {index} must use Vietnamese text and transliterated names.",
                )
            )
        if any(re.search(p, text, re.IGNORECASE) for p in settings.advice_patterns):
            problems.append(
                (
                    index,
                    f"sentence {index} gives advice or a recommendation: report what the "
                    "source says instead, without advising.",
                )
            )
    return problems
