"""Function-word frequencies (group ``fw``). Rates per 1,000 words.

Three sources, chosen in the config:

- ``pos-closed-class`` (default). A token is a candidate if its spaCy coarse POS
  is one of DET, PRON, ADP, CCONJ, SCONJ, AUX, PART. Candidate surface forms
  (lower-cased) are kept if they occur as such a token in at least ``fw_min_df``
  of the documents. The ``fw_n`` most frequent survivors are the vocabulary.
  Labels and any split quality play no part.
- ``public:<name>``. A list shipped in the package, e.g. ``public:common-function-words``.
- ``explicit:<path>``. One word per line; lines starting with ``#`` are ignored.

For the two list sources every listed word is a feature, and a token counts
whenever its lower-cased text matches the word, whatever its tag.
"""

from __future__ import annotations

from collections import Counter
from importlib import resources
from pathlib import Path
from typing import Any

from ..config import FW_POS_CLOSED, ExtractConfig
from ..document import Document
from .base import Family, rate

CLOSED_CLASS_POS = frozenset({"DET", "PRON", "ADP", "CCONJ", "SCONJ", "AUX", "PART"})
PUBLIC_PREFIX = "public:"
EXPLICIT_PREFIX = "explicit:"


def read_word_list(text: str) -> list[str]:
    words: list[str] = []
    for line in text.splitlines():
        word = line.strip().lower()
        if word and not word.startswith("#") and word not in words:
            words.append(word)
    return words


def load_source_list(source: str) -> list[str]:
    if source.startswith(PUBLIC_PREFIX):
        name = source[len(PUBLIC_PREFIX):]
        filename = f"{name}.txt"
        data = resources.files("stylometry.data")
        if not data.joinpath(filename).is_file():
            raise ValueError(f"unknown public function-word list: {name!r}")
        return read_word_list(data.joinpath(filename).read_text(encoding="utf-8"))
    if source.startswith(EXPLICIT_PREFIX):
        path = Path(source[len(EXPLICIT_PREFIX):])
        words = read_word_list(path.read_text(encoding="utf-8"))
        if not words:
            raise ValueError(f"explicit function-word list is empty: {path}")
        return words
    raise ValueError(f"unknown function_words source: {source!r}")


class FunctionWords(Family):
    name = "fw"
    prefix = "fw:"

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        if cfg.fw_source != FW_POS_CLOSED:
            words = load_source_list(cfg.fw_source)
            return {"source": cfg.fw_source, "words": words}
        n_docs = len(docs)
        counts: Counter[str] = Counter()
        doc_freq: Counter[str] = Counter()
        for doc in docs:
            seen = Counter(t.lower_ for t in doc.spacy if t.is_alpha and t.pos_ in CLOSED_CLASS_POS)
            counts.update(seen)
            doc_freq.update(seen.keys())
        candidates = [w for w in counts if doc_freq[w] / n_docs >= cfg.fw_min_df] if n_docs else []
        ranked = sorted(candidates, key=lambda w: (-counts[w], w))[: cfg.fw_n]
        return {
            "source": FW_POS_CLOSED,
            "min_df": cfg.fw_min_df,
            "n": cfg.fw_n,
            "n_docs_fitted": n_docs,
            "words": ranked,
            "corpus_count": {w: counts[w] for w in ranked},
            "doc_freq": {w: doc_freq[w] / n_docs for w in ranked},
        }

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        if state["source"] == FW_POS_CLOSED:
            how = "closed-class POS token"
        else:
            how = "token matching the list word"
        return [
            {"name": f"fw:{w}", "description": f"{w!r} per 1,000 words ({how})"}
            for w in state["words"]
        ]

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        if state["source"] == FW_POS_CLOSED:
            counts = Counter(
                t.lower_ for t in doc.word_tokens if t.pos_ in CLOSED_CLASS_POS
            )
        else:
            counts = Counter(t.lower_ for t in doc.word_tokens)
        return {f"fw:{w}": rate(counts[w], doc.n_words) for w in state["words"]}
