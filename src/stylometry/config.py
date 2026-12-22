"""Extraction settings. Every value here is recorded in features.meta.json."""

from __future__ import annotations

import tomllib
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

FW_POS_CLOSED = "pos-closed-class"


@dataclass
class ExtractConfig:
    # Function words. "pos-closed-class" selects from the corpus by POS tag and
    # document frequency. "public:<name>" and "explicit:<path>" use a fixed list.
    fw_source: str = FW_POS_CLOSED
    fw_min_df: float = 0.8
    fw_n: int = 150
    # Character n-grams: order -> number of top grams by corpus frequency.
    char_orders: dict[int, int] = field(default_factory=lambda: {2: 50, 3: 300})
    # Pos bigrams: number of top bigrams by corpus frequency.
    pos_bigram_top_k: int = 100
    # Vocabulary richness: window for the moving-average type-token ratio.
    mattr_window: int = 500
    # Documents below this many words are kept but reported as warnings.
    min_words: int = 100
    # Corpus cleaning: drop the first block (title and byline) of each file.
    drop_first_block: bool = False
    spacy_model: str = "en_core_web_sm"

    def __post_init__(self) -> None:
        if not (0.0 < self.fw_min_df <= 1.0):
            raise ValueError("fw_min_df must be in (0, 1]")
        if not (1 <= self.fw_n <= 300):
            raise ValueError("fw_n must be between 1 and 300")
        if self.mattr_window < 1:
            raise ValueError("mattr_window must be at least 1")
        if self.pos_bigram_top_k < 1:
            raise ValueError("pos_bigram_top_k must be at least 1")
        for order, k in self.char_orders.items():
            if order < 1 or k < 1:
                raise ValueError("char n-gram order and top-k must be at least 1")

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["char_orders"] = {str(k): v for k, v in sorted(self.char_orders.items())}
        return d

    @classmethod
    def from_toml(cls, path: str | Path) -> "ExtractConfig":
        with Path(path).open("rb") as f:
            raw = tomllib.load(f)
        known = {f.name for f in fields(cls)}
        unknown = set(raw) - known
        if unknown:
            raise ValueError(f"unknown config keys: {sorted(unknown)}")
        if "char_orders" in raw:
            raw["char_orders"] = {int(k): int(v) for k, v in raw["char_orders"].items()}
        return cls(**raw)
