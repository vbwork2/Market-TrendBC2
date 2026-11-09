"""High-recall discovery hints, separate from final per-scope relevance decisions."""

import re
import unicodedata
from functools import cache

from bc02.config import Configuration, Source


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text)).casefold().strip()


@cache
def term_matcher(term: str) -> tuple[str, re.Pattern[str] | None]:
    query = normalize(term)
    pattern = (
        re.compile(r"(?<!\w)" + re.escape(query) + r"(?!\w)")
        if re.search(r"[a-z]", query)
        else None
    )
    return query, pattern


def contains_normalized_term(value: str, term: str) -> bool:
    """Match an already normalized paragraph without scanning it again for every term."""
    query, pattern = term_matcher(term)
    if not query:
        return False
    # Latin words need boundaries; CJK terms also occur inside compound words.
    if pattern is not None:
        return pattern.search(value) is not None
    return query in value


def contains_term(text: str, term: str) -> bool:
    return contains_normalized_term(normalize(text), term)


def scope_hints(text: str, config: Configuration, source: Source | None = None) -> list[str]:
    hints = []
    for pack in config.domains:
        if pack.status != "active" or (source and source.group not in pack.source_groups):
            continue
        value = normalize(text)
        for phrase in pack.ignored_phrases:
            value = value.replace(normalize(phrase), " ")
        value = normalize(value)
        if any(
            contains_normalized_term(value, term)
            for mapping in (pack.queries, pack.discovery_terms)
            for terms in mapping.values()
            for term in terms
        ):
            hints.append(pack.domain_id)
    return hints


def discovery_keywords(config: Configuration, source: Source) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            term
            for pack in config.domains
            if pack.status == "active" and source.group in pack.source_groups
            for mapping in (pack.queries, pack.discovery_terms)
            for terms in mapping.values()
            for term in terms
        )
    )
