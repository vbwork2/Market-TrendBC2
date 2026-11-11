"""Hybrid retrieval: dense BGE-M3 cosine plus BM25, fused with reciprocal rank fusion.

The index is small (published stories only), so scores are computed exactly in memory.
Keyword tokens are Latin/Vietnamese words with word bigrams and character bigrams for Han,
kana and Hangul, because PostgreSQL full-text search does not segment CJK text.
"""

import math
import re
from collections import Counter
from collections.abc import Sequence

import numpy as np

CJK_RUN = r"[ᄀ-ᇿ぀-ヿ㄰-㆏㐀-䶿一-鿿가-힯]+"
TOKEN = re.compile(CJK_RUN + r"|\w+")
CJK = re.compile(CJK_RUN)


def tokens(text: str) -> list[str]:
    result: list[str] = []
    words: list[str] = []
    for run in TOKEN.findall(text.lower()):
        if CJK.fullmatch(run):
            result += [run] if len(run) == 1 else [run[i : i + 2] for i in range(len(run) - 1)]
        else:
            words.append(run)
    result += words
    result += [f"{left}_{right}" for left, right in zip(words, words[1:], strict=False)]
    return result


def bm25(documents: Sequence[str], query: str, k1: float = 1.2, b: float = 0.75) -> list[float]:
    """Okapi BM25 score of every document for the query (standard default k1 and b)."""
    docs = [Counter(tokens(text)) for text in documents]
    if not docs:
        return []
    lengths = [sum(doc.values()) for doc in docs]
    average = (sum(lengths) / len(lengths)) or 1.0
    frequency = Counter(term for doc in docs for term in doc)
    scores = []
    for doc, length in zip(docs, lengths, strict=True):
        score = 0.0
        for term in set(tokens(query)):
            count = doc.get(term, 0)
            if not count:
                continue
            idf = math.log(1 + (len(docs) - frequency[term] + 0.5) / (frequency[term] + 0.5))
            score += idf * count * (k1 + 1) / (count + k1 * (1 - b + b * length / average))
        scores.append(score)
    return scores


def cosine(vectors: Sequence[Sequence[float]], query: Sequence[float]) -> list[float]:
    if not vectors:
        return []
    matrix = np.asarray(vectors, dtype=float)
    target = np.asarray(query, dtype=float)
    norms = np.linalg.norm(matrix, axis=1) * (np.linalg.norm(target) or 1.0)
    return [float(value) for value in (matrix @ target) / np.where(norms == 0, 1.0, norms)]


def ranked(scores: Sequence[float], keys: Sequence[str], keep_zero: bool = True) -> list[str]:
    pairs = sorted(zip(scores, keys, strict=True), key=lambda pair: -pair[0])
    return [key for score, key in pairs if keep_zero or score > 0]


def rrf(lists: Sequence[Sequence[str]], k: int) -> list[str]:
    """Reciprocal rank fusion (Cormack et al. 2009); ties keep the first list's order."""
    scores: dict[str, float] = {}
    for items in lists:
        for rank, key in enumerate(items, start=1):
            scores[key] = scores.get(key, 0.0) + 1 / (k + rank)
    return sorted(scores, key=lambda key: -scores[key])


def hybrid(
    keys: Sequence[str],
    texts: Sequence[str],
    vectors: Sequence[Sequence[float]],
    query: str,
    query_vector: Sequence[float],
    k: int,
    extra: Sequence[Sequence[str]] = (),
) -> list[str]:
    """Fuse the dense ranking, the keyword ranking (matches only) and optional extra lists."""
    dense = ranked(cosine(vectors, query_vector), keys)
    keyword = ranked(bm25(texts, query), keys, keep_zero=False)
    return rrf([dense, keyword, *extra], k)
