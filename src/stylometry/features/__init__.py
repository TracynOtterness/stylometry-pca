"""Feature families. Each module holds one group; ``build_families`` lists them in order.

To add a family: write a module with a ``Family`` subclass, then add it to
``build_families``. Its ``name`` must be unique and its feature names must not
clash with another family's.
"""

from __future__ import annotations

from ..config import ExtractConfig
from .base import Family
from .char_ngrams import CharNgrams
from .function_words import FunctionWords
from .punctuation import Punctuation, Typography
from .readability import Readability
from .richness import Richness
from .sentences import SentenceLength
from .surface import Capitalisation, Contractions, Digits
from .syntax import PosBigrams, PosUnigrams, Syntax
from .word_length import WordLength


def build_families(cfg: ExtractConfig) -> list[Family]:
    families: list[Family] = [FunctionWords()]
    families += [CharNgrams(order) for order in sorted(cfg.char_orders)]
    families += [Punctuation(), Typography(), SentenceLength(), WordLength(), Richness(),
                 PosUnigrams(), PosBigrams(), Syntax(), Readability(),
                 Contractions(), Capitalisation(), Digits()]
    return families


__all__ = ["Family", "build_families"]
