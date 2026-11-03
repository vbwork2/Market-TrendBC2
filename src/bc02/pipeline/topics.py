"""High-recall discovery hints, separate from final per-scope relevance decisions."""

import re
import unicodedata

from bc02.config import Configuration, Source


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text)).casefold().strip()


def contains_term(text: str, term: str) -> bool:
    value, query = normalize(text), normalize(term)
    if not query:
        return False
    # Latin words need boundaries; CJK terms also occur inside compound words.
    if re.search(r"[a-z]", query):
        return re.search(r"(?<!\w)" + re.escape(query) + r"(?!\w)", value) is not None
    return query in value


def scope_hints(text: str, config: Configuration, source: Source | None = None) -> list[str]:
    return [
        pack.domain_id
        for pack in config.domains
        if pack.status == "active"
        and (source is None or source.group in pack.source_groups)
        and any(
            contains_term(text, term)
            for mapping in (pack.queries, pack.discovery_terms)
            for terms in mapping.values()
            for term in terms
        )
    ]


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
