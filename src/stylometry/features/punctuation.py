"""Punctuation and typography.

``punct`` (rates per 1,000 words): the count of each fixed symbol in the text.
``typo`` (shares in 0..1, NaN when the pair is absent): typographic habits such
as curly versus straight quotes, em dash versus double hyphen, and the ellipsis
character versus three full stops.
"""

from __future__ import annotations

from typing import Any

from ..config import ExtractConfig
from ..document import Document
from .base import Family, NAN, rate, share

PUNCT_SYMBOLS = [",", ";", ":", ".", "!", "?", '"', "'", "(", ")", "-", "\u2014", "\u2013",
                 "\u2026", "[", "]", "/", "&", "*", "@", "#", "%"]


class Punctuation(Family):
    name = "punct"
    prefix = "punct:"

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        return {}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        return [{"name": f"punct:{s}", "description": f"{s!r} per 1,000 words"}
                for s in PUNCT_SYMBOLS]

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        return {f"punct:{s}": rate(doc.spacy.text.count(s), doc.n_words) for s in PUNCT_SYMBOLS}


class Typography(Family):
    name = "typo"
    prefix = "typo:"

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        return {}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        return [
            {"name": "typo:curly_double_quote_share",
             "description": "curly double quotes / all double quotes"},
            {"name": "typo:curly_single_share",
             "description": "curly single quotes and apostrophes / all single quotes"},
            {"name": "typo:em_dash_share",
             "description": "em dashes / (em dashes + en dashes + double hyphens)"},
            {"name": "typo:ellipsis_char_share",
             "description": "ellipsis characters / (ellipsis characters + three full stops)"},
        ]

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        text = doc.spacy.text
        curly_dq = text.count("\u201c") + text.count("\u201d")
        straight_dq = text.count('"')
        curly_sq = text.count("\u2018") + text.count("\u2019")
        straight_sq = text.count("'")
        em = text.count("\u2014")
        en = text.count("\u2013")
        hyphens = text.count("--")
        ell = text.count("\u2026")
        dots = text.count("...")
        return {
            "typo:curly_double_quote_share": share(curly_dq, curly_dq + straight_dq),
            "typo:curly_single_share": share(curly_sq, curly_sq + straight_sq),
            "typo:em_dash_share": share(em, em + en + hyphens),
            "typo:ellipsis_char_share": share(ell, ell + dots),
        }
