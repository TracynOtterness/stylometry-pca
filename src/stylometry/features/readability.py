"""Readability (group ``read``): one score, Flesch Reading Ease.

    206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / words)

Words are word tokens and sentences are sentences with a word (see document.py).
Syllables come from pyphen's en_US hyphenation: a word has one more syllable
than the number of hyphenation points it has, and at least one. textstat's own
counter needs NLTK's CMU dictionary, which is not available offline, so the
formula is written out here. Pyphen's counts can differ slightly from CMU-based
counts. NaN when the text has no words or no sentences.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import pyphen

from ..config import ExtractConfig
from ..document import Document
from .base import Family, NAN


@lru_cache(maxsize=1)
def _hyphenator() -> pyphen.Pyphen:
    return pyphen.Pyphen(lang="en_US")


def syllables(word: str, dic: pyphen.Pyphen | None = None) -> int:
    dic = dic or _hyphenator()
    return len(dic.positions(word)) + 1


class Readability(Family):
    name = "read"
    prefix = "read:"

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        return {}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        return [{"name": "read:flesch_reading_ease",
                 "description": "Flesch Reading Ease (higher is easier)"}]

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        n_words = doc.n_words
        n_sents = len(doc.sentence_word_counts)
        if n_words == 0 or n_sents == 0:
            return {"read:flesch_reading_ease": NAN}
        dic = _hyphenator()
        n_syll = sum(syllables(t.lower_, dic) for t in doc.word_tokens)
        score = 206.835 - 1.015 * (n_words / n_sents) - 84.6 * (n_syll / n_words)
        return {"read:flesch_reading_ease": score}
