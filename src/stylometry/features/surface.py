"""Contractions, capitalisation and digits.

``ctr`` (group): ``ctr:per_1000_words``, contraction clitics per 1,000 words.
Clitics are the tokens n't, 's, 're, 've, 'll, 'd and 'm, with the apostrophe
either straight or curly. Possessive 's is excluded because spaCy tags it POS.

``cap`` (group):
- ``cap:all_caps_per_1000_words``: words of 2+ letters in capitals, per 1,000 words.
- ``cap:mid_sentence_cap_per_1000_words``: capitalised words that are not sentence
  initial, not all caps and not tagged PROPN, per 1,000 words.

``dig`` (group):
- ``dig:number_tokens_per_1000_words``: tokens that spaCy reads as numbers, per 1,000 words.
- ``dig:digit_char_share``: digit characters / non-space characters (NaN if none).
"""

from __future__ import annotations

from typing import Any

from ..config import ExtractConfig
from ..document import Document
from .base import Family, NAN, rate, share

CLITICS = frozenset({"n't", "'s", "'re", "'ve", "'ll", "'d", "'m"})


class Contractions(Family):
    name = "ctr"
    prefix = "ctr:"

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        return {}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        return [{"name": "ctr:per_1000_words", "description": "contraction clitics per 1,000 words"}]

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        n = 0
        for t in doc.spacy:
            if t.tag_ == "POS":
                continue
            if t.lower_.replace("\u2019", "'") in CLITICS:
                n += 1
        return {"ctr:per_1000_words": rate(n, doc.n_words)}


class Capitalisation(Family):
    name = "cap"
    prefix = "cap:"

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        return {}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        return [
            {"name": "cap:all_caps_per_1000_words", "description": "all-caps words (2+ letters) per 1,000 words"},
            {"name": "cap:mid_sentence_cap_per_1000_words",
             "description": "capitalised non-initial, non-PROPN words per 1,000 words"},
        ]

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        starts = {s[0].i for s in doc.sentences if s}
        all_caps = 0
        mid = 0
        for t in doc.word_tokens:
            text = t.text
            if len(text) >= 2 and text.isupper():
                all_caps += 1
            elif text[:1].isupper() and t.i not in starts and t.pos_ != "PROPN":
                mid += 1
        return {
            "cap:all_caps_per_1000_words": rate(all_caps, doc.n_words),
            "cap:mid_sentence_cap_per_1000_words": rate(mid, doc.n_words),
        }


class Digits(Family):
    name = "dig"
    prefix = "dig:"

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        return {}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        return [
            {"name": "dig:number_tokens_per_1000_words", "description": "number tokens per 1,000 words"},
            {"name": "dig:digit_char_share", "description": "digit characters / non-space characters"},
        ]

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        numbers = sum(1 for t in doc.spacy if t.like_num)
        text = doc.spacy.text
        digits = sum(1 for ch in text if ch.isdigit())
        non_space = sum(1 for ch in text if not ch.isspace())
        return {
            "dig:number_tokens_per_1000_words": rate(numbers, doc.n_words),
            "dig:digit_char_share": share(digits, non_space) if non_space else NAN,
        }
