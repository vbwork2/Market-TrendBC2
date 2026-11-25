"""Cache validated Vietnamese text over published story versions."""

import logging
import re
import unicodedata
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from hashlib import sha256
from typing import Any

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.adapters.clients import MISSING, Translator
from bc02.adapters.openai import ProviderConfigError
from bc02.config import Configuration
from bc02.db.locks import ensure_lock, job_lock
from bc02.db.models import Translation, utcnow

logger = logging.getLogger(__name__)

FOREIGN_SCRIPT = re.compile(
    r"[\u1100-\u11ff\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff"
    r"\uac00-\ud7ff\uf900-\ufaff\U00020000-\U000323af]"
)
VIETNAMESE_LETTER = re.compile(
    r"[ăâđêôơưàáạảãầấậẩẫằắặẳẵèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ]", re.IGNORECASE
)
URL = re.compile(r"https?://[^\s<>()]+")
CODE_TOKEN = re.compile(r"\b[a-zA-Z][a-zA-Z0-9]*(?:_[a-zA-Z0-9]+)+\b")
WORD = re.compile(r"[^\W\d_]+")
# This catches obvious Latin-script remnants without guessing the meaning of short homographs.
VIETNAMESE_SYLLABLE = re.compile(
    r"(?:ngh?|ch|gh|kh|nh|ph|th|tr|[bcdghklmnpqrstvx])?[aeiouy]{1,3}(?:ch|ng|nh|[cmnpt])?$"
)
UNIT_WORDS = frozenset(("won", "euro", "kg", "mg", "ml", "cm", "mm", "km", "ha"))
# Loanwords written this way in Vietnamese; the model keeps them, so rejecting them only left
# the text untranslated (audit 24/11/2026).
LOANWORDS = frozenset(
    (
        "massage", "voucher", "email", "fax", "web", "website", "online", "internet", "video",
        "hormone", "aspirin", "axit", "folic", "vitamin", "spa", "combo", "legging", "laser",
        "yoga", "lab", "link", "mini", "plasma", "canxi", "caffeine", "suite", "bikini",
        "lanolin",
    )
)  # fmt: skip
# Later parts of a romanized personal or place name, such as Mi-suk or Mapo-gu.
NAME_PART = re.compile(r"(?<=[A-Z])([a-z]+)(?:-[a-z]+)+\b")
PHRASE_GAP = re.compile(r"[\s-]+")
NUMBER = r"(?:(?<!\d)[+-])?\d+(?:[.,]\d+)*"
SCALES = {
    "만": 10**4,
    "万": 10**4,
    "萬": 10**4,
    "vạn": 10**4,
    "억": 10**8,
    "亿": 10**8,
    "億": 10**8,
    "triệu": 10**6,
    "million": 10**6,
    "tỷ": 10**9,
    "billion": 10**9,
    "nghìn": 1000,
    "ngàn": 1000,
    "thousand": 1000,
    "천": 1000,
    "千": 1000,
}
EAST_ASIAN_SCALES = frozenset("만万萬억亿億천千")
CURRENCY_NEXT = re.compile(r"\s*[원円元]")
AMOUNT = re.compile(rf"({NUMBER})(?:\s*({'|'.join(SCALES)})(?![a-zA-Z]))?", re.IGNORECASE)
UNIT_GROUPS = (
    r"krw|won|원|₩",
    r"jpy|yen|yên|円",
    r"vnd|vnđ|đồng|₫",
    # A bare 元 can be Taiwan or China yuan, so both currencies share one group.
    # Gemini writes a bare "tệ" for 元 (audit 24/11/2026); it counts only after an amount.
    r"twd|nt\$|đài tệ|台幣|新台幣|cny|rmb|nhân dân tệ|人民币|人民幣|yuan|元|tệ",
    r"usd|us\$|đô la mỹ|美元",
    r"%|percent|phần trăm",
)
UNITS = tuple(
    re.compile(rf"(?<![a-zA-Z])(?:{group})(?![a-zA-Z])", re.IGNORECASE) for group in UNIT_GROUPS
)
# These count as currency only after an amount: 원 also ends words such as 산후조리원.
AMBIGUOUS_UNIT = {"won", "yên", "đồng", "원", "円", "元", "tệ"}
UNIT_AFTER_AMOUNT = re.compile(
    r"\d(?:\s*(?:nghìn|ngàn|triệu|tỷ|vạn|thousand|million|billion|[만万萬억亿億천千]))?$",
    re.IGNORECASE,
)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)")
LOCAL_DATE = re.compile(r"(?<!\d)(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})(?!\d)")
EAST_ASIAN_DATE = re.compile(r"(\d{4})\s*[年년]\s*(\d{1,2})\s*[月월]\s*(\d{1,2})\s*[日일]")
VIETNAMESE_DATE = re.compile(r"(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})", re.IGNORECASE)
EXCLUSION = re.compile(
    r"\b(?:not included|excluding|không bao gồm|chưa bao gồm|không gồm|chưa gồm)\b"
    r"|미포함|不含|含まない",
    re.IGNORECASE,
)
PENDING = "[Đang chờ bản dịch tiếng Việt]"
SPEC_FIELDS = ("product", "attribute", "value")
LOOKUP_CHUNK = 500


def translation_key(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


@lru_cache(maxsize=8)
def term_pattern(terms: tuple[str, ...]) -> re.Pattern[str] | None:
    escaped = [re.escape(term.strip()) for term in terms if term.strip()]
    return re.compile(rf"\b(?:{'|'.join(escaped)})\b", re.IGNORECASE) if escaped else None


def latin_word(word: str) -> bool:
    return (
        word.isascii()
        and word.islower()
        and len(word) >= 3
        and word not in UNIT_WORDS
        and word not in LOANWORDS
        and not VIETNAMESE_SYLLABLE.fullmatch(word)
    )


def needs_translation(
    text: str, language: str, terms: Sequence[str], *, phrases_only: bool = False
) -> bool:
    """Detect foreign script and configured terms even in otherwise Vietnamese text.

    With phrases_only, a lone Latin word counts as a kept loanword and only two adjacent
    ones (an English phrase such as "birth plan") count as foreign.
    """
    content = URL.sub("", unicodedata.normalize("NFKC", text)).replace(MISSING, "")
    content = CODE_TOKEN.sub("", content)
    if FOREIGN_SCRIPT.search(content):
        return True
    mixed = term_pattern(tuple(terms))
    if mixed and mixed.search(content):
        return True
    named = NAME_PART.sub(r"\1", content)
    tokens = list(WORD.finditer(named))
    words = [token[0] for token in tokens]
    if not phrases_only and any(latin_word(word) for word in words):
        return True
    if any(
        latin_word(first[0])
        and latin_word(second[0])
        and PHRASE_GAP.fullmatch(named[first.end() : second.start()])
        for first, second in zip(tokens, tokens[1:], strict=False)
    ):
        return True
    if language.lower().split("-", 1)[0] == "vi" or VIETNAMESE_LETTER.search(content):
        return False
    return len(words) > 1 and any(word.islower() for word in words)


def decimal_value(value: str) -> Decimal:
    grouped = re.sub(r"[.,](?=\d{3}(?:[.,]\d{3})*(?!\d))", "", value)
    return Decimal(grouped.replace(",", "."))


def amounts(text: str) -> Counter[Decimal]:
    """Amounts after scales; 1억 8000만, 1만 6천 and 4만8981 each count as one amount."""
    result: Counter[Decimal] = Counter()
    total: Decimal | None = None
    previous_scale, end = 0, 0
    for match in AMOUNT.finditer(text):
        scale = (match.group(2) or "").lower()
        factor = SCALES.get(scale, 1)
        number = decimal_value(match.group(1)) * factor
        gap = text[end : match.start()]
        # "367만 9000원" is one amount: a spaced plain number joins only before a currency.
        spaced = bool(scale) or bool(CURRENCY_NEXT.match(text, match.end()))
        joined = gap == "" or (gap.isspace() and spaced)
        if total is not None and factor < previous_scale and joined:
            total += number
        else:
            if total is not None:
                result[total] += 1
            total = number
        previous_scale = factor if scale in EAST_ASIAN_SCALES else 0
        end = match.end()
    if total is not None:
        result[total] += 1
    return result


def date_values(text: str) -> Counter[tuple[int, int, int]]:
    dates = [
        (int(y), int(m), int(d)) for p in (ISO_DATE, EAST_ASIAN_DATE) for y, m, d in p.findall(text)
    ]
    dates += [
        (int(y), int(m), int(d))
        for p in (LOCAL_DATE, VIETNAMESE_DATE)
        for d, m, y in p.findall(text)
    ]
    return Counter(dates)


def unit_groups(text: str) -> set[int]:
    # Sets, not counts: a source may repeat 원 where the translation names the currency once.
    return {
        index
        for index, unit in enumerate(UNITS)
        for match in unit.finditer(text)
        if match[0].lower() not in AMBIGUOUS_UNIT
        or match[0] == text.strip()
        or UNIT_AFTER_AMOUNT.search(text[: match.start()].rstrip())
    }


def translation_problem(source: str, translated: str, terms: Sequence[str]) -> str | None:
    if not translated.strip() or translated.strip() == PENDING:
        return "empty_translation"
    # Audit 24/11/2026: the model keeps loanwords such as protein or salon on every retry,
    # and rejecting them replaced the whole field with the pending marker.
    if needs_translation(translated, "und", terms, phrases_only=True):
        return "foreign_text"
    if Counter(URL.findall(source)) != Counter(URL.findall(translated)):
        return "changed_url"
    if source.count(MISSING) != translated.count(MISSING):
        return "changed_missing_marker"
    if bool(EXCLUSION.search(source)) != bool(EXCLUSION.search(translated)):
        return "changed_exclusion"
    before = URL.sub("", unicodedata.normalize("NFKC", source))
    after = URL.sub("", unicodedata.normalize("NFKC", translated))
    if date_values(before) != date_values(after):
        return "changed_date"
    try:
        if amounts(before) != amounts(after):
            return "changed_number"
    except InvalidOperation:
        return "invalid_number"
    has_unit_value = any(unit.fullmatch(before.strip()) for unit in UNITS)
    if (AMOUNT.search(before) or has_unit_value) and unit_groups(before) != unit_groups(after):
        return "changed_unit"
    return None


def reader_fields(
    row: Mapping[str, Any], render: Callable[[str, str], str], country_aliases: Mapping[str, str]
) -> dict[str, Any]:
    """Transform reader-facing values and preserve identifiers and source links."""
    result: dict[str, Any] = {}
    for field in ("title", "summary", "country"):
        if field in row:
            value = str(row[field])
            result[field] = render(
                field, country_aliases.get(value, value) if field == "country" else value
            )
    for field in ("highlights", "flag_reasons"):
        if field in row:
            result[field] = [render(field, text) for text in row[field]]
    for field, keys in (
        ("product_specs", SPEC_FIELDS),
        ("claims", ("text",)),
        ("facts", ("entity", "value", "unit", "as_of")),
    ):
        if field in row:
            result[field] = [
                {**item, **{key: render(f"{field}.{key}", item[key]) for key in keys}}
                for item in row[field]
            ]
    if "contradictions" in row:
        result["contradictions"] = [
            {
                **conflict,
                "field": render("contradictions.field", conflict["field"]),
                "values": [
                    {**item, "value": render("contradictions.value", item["value"])}
                    for item in conflict["values"]
                ],
            }
            for conflict in row["contradictions"]
        ]
    return result


def reader_texts(
    row: Mapping[str, Any], country_aliases: Mapping[str, str]
) -> list[tuple[str, str]]:
    texts: list[tuple[str, str]] = []

    def collect(field: str, text: str) -> str:
        texts.append((field, text))
        return text

    reader_fields(row, collect, country_aliases)
    return texts


def cached_translations(session: Session, texts: Iterable[str]) -> dict[str, Translation]:
    keys = sorted({translation_key(text) for text in texts})
    found: dict[str, Translation] = {}
    for start in range(0, len(keys), LOOKUP_CHUNK):
        chunk = keys[start : start + LOOKUP_CHUNK]
        query = select(Translation).where(Translation.id.in_(chunk))
        found.update((item.id, item) for item in session.scalars(query))
    return found


def load_cache(
    session: Session, rows: Sequence[Mapping[str, Any]], config: Configuration
) -> dict[str, Translation]:
    aliases = config.pipeline.country_aliases
    return cached_translations(
        session, (text for row in rows for _, text in reader_texts(row, aliases))
    )


def apply_translations(rows: list[dict[str, Any]], session: Session, config: Configuration) -> None:
    cache = load_cache(session, rows, config)
    aliases = config.pipeline.country_aliases
    terms = config.pipeline.translation.foreign_terms
    for row in rows:
        original = {field: row[field] for field in ("title", "summary", "highlights")}
        pending = False

        def render(_field: str, text: str, language: str = str(row["language"])) -> str:
            nonlocal pending
            if not needs_translation(text, language, terms):
                return text
            item = cache.get(translation_key(text))
            if item and not translation_problem(text, item.text, terms):
                return item.text
            pending = True
            return PENDING

        localized = reader_fields(row, render, aliases)
        # An unidentified or incomplete translated fact must not feed comparisons.
        if "facts" in localized:
            localized["facts"] = [
                fact for fact in localized["facts"] if PENDING not in fact.values()
            ]
        row.update(localized)
        if pending:
            row["translation_pending"] = True
        if any(original[field] != row[field] for field in original):
            row["original"] = original


def translation_snapshot(
    rows: Sequence[Mapping[str, Any]], cache: Mapping[str, Translation], config: Configuration
) -> tuple[list[str], dict[str, Any]]:
    """Count incomplete versions without excluding stories whose fields failed or are pending."""
    settings = config.pipeline.translation
    aliases = config.pipeline.country_aliases
    pending: dict[str, None] = {}
    groups: dict[tuple[str, str, str], Counter[str]] = {}
    fields: dict[str, Counter[str]] = {}
    totals: Counter[str] = Counter()
    for row in rows:
        states = set()
        for field, text in reader_texts(row, aliases):
            field_counts = fields.setdefault(field, Counter())
            field_counts["total"] += 1
            if not needs_translation(text, str(row["language"]), settings.foreign_terms):
                field_counts["ready"] += 1
                continue
            cached = cache.get(translation_key(text))
            if cached is None:
                state = "missing"
            elif translation_problem(text, cached.text, settings.foreign_terms):
                state = "invalid"
            elif cached.prompt_version != settings.prompt_version:
                state = "stale"
            else:
                field_counts["ready"] += 1
                continue
            field_counts[state] += 1
            states.add(state)
            pending.setdefault(text, None)
        group = (str(row["week"]), str(row["domain_id"]), str(row["language"]))
        counts = Counter(["total", *sorted(states)] if states else ["total", "ready"])
        groups.setdefault(group, Counter()).update(counts)
        totals.update(counts)

    def stats(counts: Counter[str]) -> dict[str, Any]:
        return {
            **{key: counts[key] for key in ("total", "ready", "missing", "invalid", "stale")},
            "coverage_percent": round(100 * counts["ready"] / counts["total"], 2)
            if counts["total"]
            else None,
        }

    return list(pending), {
        **stats(totals),
        "by_field": {field: stats(counts) for field, counts in sorted(fields.items())},
        "by_period": [
            {"week": week, "scope": scope, "language": language, **stats(counts)}
            for (week, scope, language), counts in sorted(groups.items())
        ],
    }


def translation_audit(engine: Engine, config: Configuration, demo: bool = False) -> dict[str, Any]:
    from bc02.dashboard.repository import published_rows

    rows = published_rows(engine, demo, include_history=True, evidence=True, translated=False)
    with Session(engine) as session:
        _, audit = translation_snapshot(rows, load_cache(session, rows, config), config)
    return audit


def translate_published(
    engine: Engine, config: Configuration, translator: Translator, demo: bool = False
) -> dict[str, Any]:
    """Translate pending fields on published versions and retry only rejected fields."""
    settings = config.pipeline.translation
    if not settings.enabled:
        return {"enabled": False}
    with job_lock(
        engine, "translation", timedelta(minutes=config.pipeline.llm.lock_ttl_minutes)
    ) as holder:
        return translate_locked(engine, config, translator, demo, holder)


def translate_locked(
    engine: Engine, config: Configuration, translator: Translator, demo: bool, holder: str
) -> dict[str, Any]:
    from bc02.dashboard.repository import published_rows

    settings = config.pipeline.translation
    rows = published_rows(engine, demo, include_history=True, evidence=True, translated=False)
    rows.sort(key=lambda row: not row["current"])
    with Session(engine) as session:
        cache = load_cache(session, rows, config)
    pending, _ = translation_snapshot(rows, cache, config)
    summary: dict[str, Any] = {"pending": len(pending), "translated": 0, "failed": 0, "cost": 0.0}
    glossary = {
        source: target
        for pack in config.domains
        if pack.status == "active"
        for source, target in pack.glossary.items()
    }
    rejected: list[str] = []
    halted = False
    for attempt in range(2):
        queue = pending if attempt == 0 else rejected
        rejected = []
        for start in range(0, len(queue), settings.batch_size):
            batch = queue[start : start + settings.batch_size]
            try:
                result = translator.translate(
                    batch, settings.prompt_version, settings.max_output_tokens, glossary
                )
            except ValueError as exc:
                logger.warning("Translation batch did not return usable results")
                if isinstance(exc, ProviderConfigError) or "budget" in str(exc).lower():
                    halted = True
                    break
                rejected.extend(batch)
                continue
            summary["cost"] += result.cost
            if len(result.texts) != len(batch):
                rejected.extend(batch)
                continue
            with Session(engine, expire_on_commit=False) as session:
                ensure_lock(session, "translation", holder)
                for source, text in zip(batch, result.texts, strict=True):
                    problem = translation_problem(source, text, settings.foreign_terms)
                    if problem:
                        rejected.append(source)
                        summary.setdefault("validation_errors", Counter())[problem] += 1
                        continue
                    item = session.merge(
                        Translation(
                            id=translation_key(source),
                            source_text=source,
                            text=text,
                            model=result.model,
                            prompt_version=settings.prompt_version,
                            cost=result.cost / len(batch),
                            created_at=utcnow(),
                        )
                    )
                    cache[item.id] = item
                    summary["translated"] += 1
                session.commit()
        if halted or not rejected:
            break
    summary["failed"] = len(pending) - summary["translated"]
    _, summary["coverage"] = translation_snapshot(rows, cache, config)
    return summary
