"""Part-of-speech and syntax features, all from the spaCy parse.

``pos:<TAG>`` (group ``pos``): share of syntactic tokens with each coarse UPOS
tag, per 100 tokens. Only the 17 Universal POS tags are used.

``pos2:<A>-<B>`` (group ``pos2``): POS bigrams over consecutive syntactic tokens,
per 100 bigrams. The vocabulary is the ``pos_bigram_top_k`` most frequent bigrams
in the corpus.

``syn`` (group ``syn``):
- ``syn:sconj_per_sent``: subordinating conjunctions (SCONJ) per sentence.
- ``syn:passive_per_sent``: passive subjects (nsubjpass or csubjpass) per sentence.
- ``syn:depth_sent_max``: mean over sentences of the deepest token's depth.
- ``syn:depth_token_mean``: mean depth over all syntactic tokens. Depth 0 is a root.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from ..config import ExtractConfig
from ..document import Document
from .base import Family, NAN, rate

UPOS = ["ADJ", "ADP", "ADV", "AUX", "CCONJ", "DET", "INTJ", "NOUN", "NUM", "PART",
        "PRON", "PROPN", "PUNCT", "SCONJ", "SYM", "VERB", "X"]
PASSIVE_DEPS = frozenset({"nsubjpass", "csubjpass"})


class PosUnigrams(Family):
    name = "pos"
    prefix = "pos:"

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        return {}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        return [{"name": f"pos:{t}", "description": f"{t} tokens per 100 syntactic tokens"} for t in UPOS]

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        tokens = doc.syntactic_tokens
        counts = Counter(t.pos_ for t in tokens)
        return {f"pos:{t}": rate(counts[t], len(tokens), 100.0) for t in UPOS}


class PosBigrams(Family):
    name = "pos2"
    prefix = "pos2:"

    @staticmethod
    def _pairs(doc: Document) -> list[tuple[str, str]]:
        tags = [t.pos_ for t in doc.syntactic_tokens]
        return list(zip(tags, tags[1:]))

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        counts: Counter[tuple[str, str]] = Counter()
        for doc in docs:
            counts.update(self._pairs(doc))
        top = sorted(counts, key=lambda p: (-counts[p], p))[: cfg.pos_bigram_top_k]
        return {"top_k": cfg.pos_bigram_top_k,
                "bigrams": [f"{a}-{b}" for a, b in top],
                "corpus_count": {f"{a}-{b}": counts[(a, b)] for a, b in top}}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        return [{"name": f"pos2:{b}", "description": f"POS bigram {b} per 100 bigrams"}
                for b in state["bigrams"]]

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        pairs = self._pairs(doc)
        counts = Counter(f"{a}-{b}" for a, b in pairs)
        return {f"pos2:{b}": rate(counts[b], len(pairs), 100.0) for b in state["bigrams"]}


class Syntax(Family):
    name = "syn"
    prefix = "syn:"
    names = ["sconj_per_sent", "passive_per_sent", "depth_sent_max", "depth_token_mean"]

    def fit(self, docs: list[Document], cfg: ExtractConfig) -> dict[str, Any]:
        return {}

    def describe(self, state: dict[str, Any]) -> list[dict[str, str]]:
        desc = {
            "sconj_per_sent": "subordinating conjunctions per sentence",
            "passive_per_sent": "passive subjects (nsubjpass, csubjpass) per sentence",
            "depth_sent_max": "mean over sentences of the deepest token's depth",
            "depth_token_mean": "mean dependency depth over syntactic tokens",
        }
        return [{"name": f"syn:{n}", "description": desc[n]} for n in self.names]

    def transform(self, doc: Document, state: dict[str, Any]) -> dict[str, float]:
        n_sents = len(doc.sentences_with_words)
        tokens = doc.syntactic_tokens
        sconj = sum(1 for t in tokens if t.pos_ == "SCONJ")
        passive = sum(1 for t in tokens if t.dep_ in PASSIVE_DEPS)
        depths = doc.depths
        sent_max = [max(depths[t.i] for t in s) for s in doc.sentences_with_words]
        token_depths = [depths[t.i] for t in tokens]
        return {
            "syn:sconj_per_sent": rate(sconj, n_sents, 1.0),
            "syn:passive_per_sent": rate(passive, n_sents, 1.0),
            "syn:depth_sent_max": sum(sent_max) / len(sent_max) if sent_max else NAN,
            "syn:depth_token_mean": sum(token_depths) / len(token_depths) if token_depths else NAN,
        }
