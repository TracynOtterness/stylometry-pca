"""Sentence-length rhythm (group ``sent``). Lengths are in words.

Sentences come from the same spaCy parse as every other family. Sentences with
no word (for example a lone "...") are left out. Quantiles use numpy's default
linear interpolation. The standard deviation is the sample one (ddof 1), so it
is NaN for fewer than two sentences.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from ..config import ExtractConfig
from ..document import Document
from .base import Family, NAN


class SentenceLength(Family):
    name = "sent"
    prefix = "sent:"
    names = ["mean", "median", "sd", "q10", "q25", "q75", "q90"]

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        return {}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        desc = {
            "mean": "mean sentence length (words)",
            "median": "median sentence length (words)",
            "sd": "sample standard deviation of sentence length (words)",
            "q10": "10th percentile of sentence length (words)",
            "q25": "25th percentile of sentence length (words)",
            "q75": "75th percentile of sentence length (words)",
            "q90": "90th percentile of sentence length (words)",
        }
        return [{"name": f"sent:{n}", "description": desc[n]} for n in self.names]

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        lengths = np.asarray(doc.sentence_word_counts, dtype=float)
        if lengths.size == 0:
            return {f"sent:{n}": NAN for n in self.names}
        q10, q25, q75, q90 = np.percentile(lengths, [10, 25, 75, 90])
        sd = float(np.std(lengths, ddof=1)) if lengths.size >= 2 else NAN
        return {
            "sent:mean": float(lengths.mean()),
            "sent:median": float(np.median(lengths)),
            "sent:sd": sd,
            "sent:q10": float(q10),
            "sent:q25": float(q25),
            "sent:q75": float(q75),
            "sent:q90": float(q90),
        }
