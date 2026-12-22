"""Character n-gram frequencies (groups ``char2``, ``char3``, ...). Rates per 1,000 n-grams.

Text is lower-cased and every whitespace run becomes one space, so spaces and
punctuation are part of the grams. Grams do not cross document boundaries. The
vocabulary is the ``k`` most frequent grams in the corpus (ties sorted by text).
Each feature name is the prefix followed by the gram, spaces included.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from ..config import ExtractConfig
from ..document import Document
from .base import Family, rate


def ngram_counts(text: str, n: int) -> Counter[str]:
    return Counter(text[i : i + n] for i in range(len(text) - n + 1))


class CharNgrams(Family):
    def __init__(self, order: int) -> None:
        self.order = order
        self.name = f"char{order}"
        self.prefix = f"char{order}:"

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        k = cfg.char_orders[self.order]
        counts: Counter[str] = Counter()
        for doc in docs:
            counts.update(ngram_counts(doc.normalized_text, self.order))
        grams = sorted(counts, key=lambda g: (-counts[g], g))[:k]
        return {"order": self.order, "top_k": k, "grams": grams,
                "corpus_count": {g: counts[g] for g in grams}}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        return [
            {"name": f"{self.prefix}{g}",
             "description": f"{self.order}-gram {g!r} per 1,000 {self.order}-grams"}
            for g in state["grams"]
        ]

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        text = doc.normalized_text
        total = max(len(text) - self.order + 1, 0)
        counts = ngram_counts(text, self.order)
        return {f"{self.prefix}{g}": rate(counts[g], total) for g in state["grams"]}
