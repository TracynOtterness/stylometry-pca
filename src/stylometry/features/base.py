"""The contract every feature family follows.

A family is one group of features (its ``name`` is the group name in
features.meta.json). It has two steps:

- ``fit(docs, cfg)`` learns anything that depends on the corpus, such as which
  words or n-grams to keep. It returns a JSON-serialisable state dict. It sees
  only texts and the configuration, never labels.
- ``transform(doc, state)`` returns ``{feature_name: value}`` for one document.
  Values are floats. A value is NaN where it is undefined (for example a rate
  over zero words). ``transform`` must return exactly the names that
  ``describe(state)`` lists.

A new document is projected onto a stored state, so ``fit`` never reruns for it.
"""

from __future__ import annotations

import math
from typing import Any

from ..config import ExtractConfig
from ..document import Document

NAN = math.nan


def rate(count: float, denominator: float, scale: float = 1000.0) -> float:
    """``count / denominator * scale``, or NaN when the denominator is zero."""
    if denominator <= 0:
        return NAN
    return count / denominator * scale


def share(part: float, whole: float) -> float:
    """``part / whole``, or NaN when the whole is zero."""
    if whole <= 0:
        return NAN
    return part / whole


class Family:
    name: str = ""
    prefix: str = ""

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        return {}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        raise NotImplementedError

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        raise NotImplementedError

    def feature_names(self, state: dict[str, Any]) -> list[str]:
        return [d["name"] for d in self.describe(state)]
