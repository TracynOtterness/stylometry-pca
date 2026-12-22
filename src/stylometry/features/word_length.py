"""Word-length profile (group ``word``). Lengths are in characters of word tokens.

``word:len_share_k`` is the share of words with exactly k characters, for k = 1
to 12; ``word:len_share_13plus`` holds the rest. The shares sum to 1. Mean and
sample standard deviation use the same words.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from ..config import ExtractConfig
from ..document import Document
from .base import Family, NAN

MAX_LEN = 12


class WordLength(Family):
    name = "word"
    prefix = "word:"

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        return {}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        out = [
            {"name": "word:len_mean", "description": "mean word length (characters)"},
            {"name": "word:len_sd", "description": "sample standard deviation of word length"},
        ]
        for k in range(1, MAX_LEN + 1):
            out.append({"name": f"word:len_share_{k}", "description": f"share of words with {k} characters"})
        out.append({"name": f"word:len_share_{MAX_LEN + 1}plus",
                    "description": f"share of words with {MAX_LEN + 1} or more characters"})
        return out

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        lengths = np.asarray([len(t.text) for t in doc.word_tokens], dtype=float)
        values: dict[str, float] = {}
        if lengths.size == 0:
            values["word:len_mean"] = NAN
            values["word:len_sd"] = NAN
            for k in range(1, MAX_LEN + 2):
                name = f"word:len_share_{k}" if k <= MAX_LEN else f"word:len_share_{MAX_LEN + 1}plus"
                values[name] = NAN
            return values
        values["word:len_mean"] = float(lengths.mean())
        values["word:len_sd"] = float(np.std(lengths, ddof=1)) if lengths.size >= 2 else NAN
        n = lengths.size
        for k in range(1, MAX_LEN + 1):
            values[f"word:len_share_{k}"] = float(np.sum(lengths == k)) / n
        values[f"word:len_share_{MAX_LEN + 1}plus"] = float(np.sum(lengths > MAX_LEN)) / n
        return values
