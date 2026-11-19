"""Vietnamese display layer for published stories from foreign-language sources.

The verified snapshot keeps the wording the verifier checked, so translation runs after the
publish gate and is stored as a cache keyed by the source text. `published_rows` applies the
cache, which gives the dashboard, Excel and email the same Vietnamese text.
"""

import logging
import re
from collections.abc import Iterable, Iterator, Mapping
from hashlib import sha256
from typing import Any

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from bc02.adapters.clients import MISSING, Translator
from bc02.adapters.openai import ProviderConfigError
from bc02.config import Configuration
from bc02.db.models import Translation

logger = logging.getLogger(__name__)

# Hangul, kana and Han characters, as in the extraction check for Vietnamese output.
FOREIGN_SCRIPT = re.compile(r"[ᄀ-ᇿ぀-ヿ㄰-㆏㐀-䶿一-鿿가-힯]")
VIETNAMESE_LETTER = re.compile(
    r"[ăâđêôơưàáạảãầấậẩẫằắặẳẵèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ]", re.IGNORECASE
)
PARENTHESES = re.compile(r"\([^()]*\)|（[^（）]*）")
SPEC_FIELDS = ("product", "attribute", "value")
LOOKUP_CHUNK = 500


def translation_key(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def needs_translation(text: str, language: str, ratio: float) -> bool:
    """True for mostly Hangul, kana or Han text, or a Latin phrase from a non-Vietnamese source."""
    letters = [character for character in text.replace(MISSING, "") if character.isalpha()]
    if not letters:
        return False
    foreign = sum(1 for character in letters if FOREIGN_SCRIPT.match(character))
    if foreign / len(letters) > ratio:
        return True
    # An original term kept in parentheses is deliberate; a foreign word in the running text
    # is not. Audit 12/11/2026: "Mô두사이언스" and "18万 won" stayed below the ratio.
    if FOREIGN_SCRIPT.search(PARENTHESES.sub("", text)):
        return True
    # English sources carry no Vietnamese letters; single words such as names stay as they are.
    return (
        language != "vi"
        and not foreign
        and not VIETNAMESE_LETTER.search(text)
        and len(text.split()) > 1
    )


def reader_texts(row: Mapping[str, Any]) -> Iterator[str]:
    """Every published string a reader sees in a story card, the Excel sheet or the email."""
    yield str(row["title"])
    yield str(row["summary"])
    yield from (str(item) for item in row["highlights"])
    yield from (str(item) for item in row["flag_reasons"])
    for spec in row["product_specs"]:
        yield from (str(spec[field]) for field in SPEC_FIELDS)


def cached_translations(session: Session, texts: Iterable[str]) -> dict[str, Translation]:
    keys = sorted({translation_key(text) for text in texts})
    found: dict[str, Translation] = {}
    for start in range(0, len(keys), LOOKUP_CHUNK):
        chunk = keys[start : start + LOOKUP_CHUNK]
        query = select(Translation).where(Translation.id.in_(chunk))
        found.update((item.id, item) for item in session.scalars(query))
    return found


def apply_translations(
    rows: list[dict[str, Any]], session: Session, country_aliases: Mapping[str, str]
) -> None:
    """Replace cached source strings with Vietnamese; keep the originals for comparison."""
    cache = cached_translations(session, (text for row in rows for text in reader_texts(row)))

    def vi(text: Any) -> Any:
        item = cache.get(translation_key(str(text)))
        return item.text if item else text

    for row in rows:
        row["country"] = country_aliases.get(str(row["country"]), row["country"])
        if not any(translation_key(text) in cache for text in reader_texts(row)):
            continue
        row["original"] = {
            "title": row["title"],
            "summary": row["summary"],
            "highlights": list(row["highlights"]),
        }
        row["title"] = vi(row["title"])
        row["summary"] = vi(row["summary"])
        row["highlights"] = [vi(item) for item in row["highlights"]]
        row["flag_reasons"] = [vi(item) for item in row["flag_reasons"]]
        row["product_specs"] = [
            {**spec, **{field: vi(spec[field]) for field in SPEC_FIELDS}}
            for spec in row["product_specs"]
        ]


def pending_texts(
    rows: Iterable[Mapping[str, Any]], cache: Mapping[str, Translation], version: str, ratio: float
) -> list[str]:
    pending: dict[str, None] = {}
    for row in rows:
        for text in reader_texts(row):
            cached = cache.get(translation_key(text))
            if (cached is None or cached.prompt_version != version) and needs_translation(
                text, str(row["language"]), ratio
            ):
                pending.setdefault(text)
    return list(pending)


def translate_published(
    engine: Engine, config: Configuration, translator: Translator, demo: bool = False
) -> dict[str, Any]:
    """Translate uncached foreign strings of every published period; safe to rerun."""
    from bc02.dashboard.repository import published_rows

    settings = config.pipeline.translation
    if not settings.enabled:
        return {"enabled": False}
    rows = published_rows(engine, demo, include_history=True, translated=False)
    with Session(engine) as session:
        cache = cached_translations(session, (text for row in rows for text in reader_texts(row)))
    pending = pending_texts(
        rows, cache, settings.prompt_version, config.pipeline.llm.max_foreign_script_ratio
    )
    summary: dict[str, Any] = {"pending": len(pending), "translated": 0, "failed": 0, "cost": 0.0}
    glossary = {
        source: target
        for pack in config.domains
        if pack.status == "active"
        for source, target in pack.glossary.items()
    }
    for start in range(0, len(pending), settings.batch_size):
        batch = pending[start : start + settings.batch_size]
        try:
            result = translator.translate(
                batch, settings.prompt_version, settings.max_output_tokens, glossary
            )
        except ValueError as exc:
            # Untranslated strings keep their source wording; the next run tries them again.
            logger.warning("Translation batch failed: %s", exc)
            if isinstance(exc, ProviderConfigError) or "budget" in str(exc):
                summary["failed"] += len(pending) - start
                break
            summary["failed"] += len(batch)
            continue
        with Session(engine) as session:
            for source, text in zip(batch, result.texts, strict=True):
                session.merge(
                    Translation(
                        id=translation_key(source),
                        source_text=source,
                        text=text,
                        model=result.model,
                        prompt_version=settings.prompt_version,
                        # One request covers the batch; each string records an equal share.
                        cost=result.cost / len(batch),
                    )
                )
            session.commit()
        summary["translated"] += len(batch)
        summary["cost"] += result.cost
    return summary
