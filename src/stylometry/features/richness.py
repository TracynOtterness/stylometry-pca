"""Vocabulary richness (group ``rich``). Words are lower-cased word tokens.

- ``rich:hapax_ratio``: hapax legomena (types used exactly once) / tokens.
- ``rich:hapax_share_types``: hapax legomena / types.
- ``rich:mattr``: moving-average type-token ratio. The mean of the type-token
  ratio over every window of ``mattr_window`` consecutive words. Plain TTR is
  not reported because it falls with text length. MATTR is NaN for texts shorter
  than the window.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from ..config import ExtractConfig
from ..document import Document
from .base import Family, NAN, share


def mattr(words: list[str], window: int) -> float:
    if window < 1 or len(words) < window:
        return NAN
    counts: Counter[str] = Counter(words[:window])
    total = len(words) - window + 1
    ratio_sum = len(counts) / window
    for i in range(1, total):
        out_word = words[i - 1]
        counts[out_word] -= 1
        if counts[out_word] == 0:
            del counts[out_word]
        counts[words[i + window - 1]] += 1
        ratio_sum += len(counts) / window
    return ratio_sum / total


class Richness(Family):
    name = "rich"
    prefix = "rich:"

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        return {"mattr_window": cfg.mattr_window}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        w = state["mattr_window"]
        return [
            {"name": "rich:hapax_ratio", "description": "hapax legomena / tokens"},
            {"name": "rich:hapax_share_types", "description": "hapax legomena / types"},
            {"name": "rich:mattr", "description": f"moving-average type-token ratio, window {w}"},
        ]

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        words = [t.lower_ for t in doc.word_tokens]
        counts = Counter(words)
        hapax = sum(1 for c in counts.values() if c == 1)
        return {
            "rich:hapax_ratio": share(hapax, len(words)),
            "rich:hapax_share_types": share(hapax, len(counts)),
            "rich:mattr": mattr(words, state["mattr_window"]),
        }
