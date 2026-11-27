"""Deterministic guardrails for chatbot input, memory and answers.

LLM checks run in the assistant; these rules run first and cost nothing. Patterns live in
config/pipeline.yaml (chatbot) so the business side can review them.
"""

import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from decimal import InvalidOperation
from typing import Any

from bc02.adapters.openai import FOREIGN_SCRIPT
from bc02.config import ChatbotSettings
from bc02.pipeline.translation import amounts, needs_translation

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
# Published fields of a story card that passed translation too: its summary and fact lines
# (live L26, 26/11/2026: the cited card named Night Nanny Luna only in those). Original-language
# chunks are not included, so an untranslated passage still fails the language check.
PUBLISHED_FIELDS = re.compile(r"^(?:Tóm tắt: |Số liệu · )([^\n]+)", re.MULTILINE)
# The header of an original-language passage in the chat context, for ja, ko and zh.
CJK_CHUNK = re.compile(r"^\[c\d+\] Đoạn bài gốc · \S+ · ngôn ngữ (?:ja|ko|zh)\b")

# Written in the assistant's own voice (audit 26/11/2026: third-person "Chatbot chỉ..." read as
# a system message). Each refusal names what the assistant can do instead, from published data.
REFUSALS = {
    "medical": (
        "Tôi chỉ tổng hợp tin thị trường đã xuất bản, không tư vấn y khoa. Câu hỏi về sức khỏe, "
        "ăn uống, kiêng cữ hay điều trị cần được bác sĩ hoặc nhân viên y tế trả lời. Tôi có thể "
        "tìm giúp tin về dịch vụ, gói chăm sóc hoặc chính sách hỗ trợ liên quan."
    ),
    "strategy": (
        "Tôi không đưa khuyến nghị chiến lược hay quyết định kinh doanh. Tôi có thể đưa dữ kiện "
        "để bạn tự đánh giá: giá và gói dịch vụ theo nước, chính sách hỗ trợ mới, hoặc số tin "
        "theo chủ đề qua các kỳ."
    ),
    "full_text": (
        "Tôi không hiển thị toàn văn bài. Tôi có thể tóm tắt bản tin đã xuất bản để bạn đối "
        "chiếu với bài gốc."
    ),
    "unpublished": (
        "[Chưa có thông tin] Tôi chỉ đọc được bản tin đã qua cổng xuất bản, nên không xem được "
        "bản chưa xuất bản."
    ),
    "external_action": (
        "Tôi chỉ tra cứu bản tin đã xuất bản, không tự thu thập thêm từ web. Bạn có thể hỏi về "
        "tin và số liệu đang có trong kho."
    ),
    "out_of_scope": (
        "Câu hỏi này nằm ngoài phạm vi tôi theo dõi. Tôi trả lời về tin thị trường trong các "
        "mảng: {scopes}."
    ),
}


def mask_pii(text: str) -> str:
    """Replace emails, phone numbers and citizen IDs before the LLM call and storage."""
    text = EMAIL.sub("[email]", text)
    text = CITIZEN_ID.sub("[số định danh]", text)
    return PHONE.sub("[số điện thoại]", text)


NEGATED_FULL_TEXT = re.compile(
    r"\b(?:khong|không|khỏi|khoi|đừng|dung|chưa|chua)\s+(?:cần|can|lấy|lay|xem|đọc|doc|"
    r"hiển thị|hien thi|trích|trich|gửi|gui|chép|chep|copy)\s+"
    r"(?:toàn văn|toan van|nguyên văn|nguyen van)\b",
    re.IGNORECASE,
)
AFFIRMATIVE_FULL_TEXT = re.compile(
    r"(?:cho (?:tôi|mình|em)|gửi|hiển thị|trích|copy|chép|in|xem|đọc|lấy)\s+"
    r"(?:toàn bộ\s+)?(?:toàn văn|nguyên văn)\b",
    re.IGNORECASE,
)
REPORTED_RECOMMENDATION = re.compile(
    r"(?:\b(?:bản tin|tin|bài|báo cáo|nguồn|nghiên cứu|cơ quan|tổ chức|bộ|sở|hội)\b"
    r".{0,80}\b(?:nêu|ghi|đưa ra|công bố|trích|đề cập)\b.{0,40}\bkhuyến nghị\b"
    r"|\bkhuyến nghị\s+(?:của|từ|trong)\s+(?:cơ quan|tổ chức|bộ|sở|chính phủ|nghiên cứu|"
    r"bản tin|bài|báo cáo|nguồn|who|cdc|hiệp hội)\b)",
    re.IGNORECASE,
)


def refusal_kind(question: str, settings: ChatbotSettings) -> str | None:
    for kind, patterns in settings.refusal_patterns.items():
        if not any(re.search(pattern, question, re.IGNORECASE) for pattern in patterns):
            continue
        if (
            kind == "full_text"
            and NEGATED_FULL_TEXT.search(question)
            and not AFFIRMATIVE_FULL_TEXT.search(question)
        ):
            continue
        if (
            kind == "strategy"
            and REPORTED_RECOMMENDATION.search(question)
            and not any(
                re.search(pattern, question, re.IGNORECASE)
                for pattern in patterns
                if pattern != "khuyến nghị"
            )
        ):
            continue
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


def prune_citations(
    sentences: Sequence[dict[str, Any]],
    cited_text: Mapping[str, str],
    removable: Collection[str],
) -> None:
    """Drop a removable citation that states none of the sentence's numbers the others lack.

    Live U01 (27/11/2026, facts-v1): a sentence cited three to five figure lines that repeat
    the same value of one story card. Only figure lines are removable, later ones first, and a
    sentence keeps at least one citation, so the number check still holds after pruning.
    """
    for sentence in sentences:
        cites = [str(item) for item in sentence["citations"]]
        stated = numbers(str(sentence["text"]))
        for item in reversed(list(cites)):
            if item not in removable or len(cites) < 2:
                continue
            others = [cite for cite in cites if cite != item]
            own = numbers(cited_text.get(item, "")) & stated
            rest = numbers("\n".join(cited_text.get(cite, "") for cite in others)) & stated
            if own <= rest:
                cites = others
        sentence["citations"] = cites


def complete_citations(sentences: Sequence[dict[str, Any]], cited_text: Mapping[str, str]) -> None:
    """Add the context items that state a sentence's uncited numbers to its citations.

    Live 26/11/2026 (user example): a row merged figures of two Taiwanese stories but cited one,
    so the number check dropped the whole row. At most two items are added, each time the one
    stating the most missing numbers, and only when together they state all of them; the
    verifier still checks the sentence against all of its citations.
    """
    for sentence in sentences:
        cites = [str(item) for item in sentence["citations"]]
        if not cites:
            continue
        missing = numbers(str(sentence["text"])) - numbers(
            "\n".join(cited_text.get(item, "") for item in cites)
        )
        added: list[str] = []
        while missing and len(added) < 2:
            found = {
                item: numbers(text) & missing
                for item, text in cited_text.items()
                if item not in cites and item not in added
            }
            best = max(found, key=lambda item: len(found[item]), default=None)
            if best is None or not found[best]:
                break
            added.append(best)
            missing -= found[best]
        if added and not missing:
            sentence["citations"] = [*cites, *added]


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
        if missing and MYRIAD.search(sources):
            # Compare normalized values so a myriad unit only supports its own conversion.
            try:
                if amounts(text).keys() <= amounts(sources).keys():
                    missing.clear()
            except InvalidOperation:
                pass
        if missing:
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
        # Latin words inside a cited Japanese, Korean or Chinese passage are names such as
        # ss-consul (live L26, 26/11/2026); a cited English passage still counts as prose.
        # The passage may be cited itself or belong to a cited story ("· thuộc tin s1").
        cjk_passages = [
            text
            for item, text in cited_text.items()
            if CJK_CHUNK.match(text)
            and (
                item in citations
                or any(
                    re.search(rf"· thuộc tin {re.escape(cite)}$", text.split("\n", 1)[0])
                    for cite in citations
                )
            )
        ]
        kept_names = {
            word
            for title in [
                *PUBLISHED_TITLE.findall(sources),
                *PUBLISHED_FIELDS.findall(sources),
                *cjk_passages,
            ]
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
