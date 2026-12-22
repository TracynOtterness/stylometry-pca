"""A cleaned, parsed document and the token views the feature families share.

Every family reads its counts from here, so each definition of "word",
"sentence" or "syntactic token" lives in one place:

- word: a spaCy token with ``is_alpha`` true. Contraction clitics ("n't", "'s")
  and punctuation are not words. Numbers are not words.
- sentence: a spaCy sentence. A sentence with no words (for example "...") is
  dropped from sentence statistics.
- syntactic token: any spaCy token that is not whitespace.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from typing import Any


@dataclass
class Document:
    doc_id: str
    text: str
    spacy: Any  # spacy.tokens.Doc

    @cached_property
    def word_tokens(self) -> list[Any]:
        return [t for t in self.spacy if t.is_alpha]

    @cached_property
    def n_words(self) -> int:
        return len(self.word_tokens)

    @cached_property
    def syntactic_tokens(self) -> list[Any]:
        return [t for t in self.spacy if not t.is_space]

    @cached_property
    def sentences(self) -> list[list[Any]]:
        """Sentences as lists of syntactic tokens. Empty sentences are removed."""
        if len(self.spacy) == 0:
            return []
        out = []
        for sent in self.spacy.sents:
            tokens = [t for t in sent if not t.is_space]
            if tokens:
                out.append(tokens)
        return out

    @cached_property
    def sentences_with_words(self) -> list[list[Any]]:
        return [s for s in self.sentences if any(t.is_alpha for t in s)]

    @cached_property
    def sentence_word_counts(self) -> list[int]:
        """Word count of each sentence that has at least one word."""
        return [sum(1 for t in s if t.is_alpha) for s in self.sentences_with_words]

    @cached_property
    def normalized_text(self) -> str:
        """Text with every whitespace run collapsed to one space, lower-cased."""
        return " ".join(self.text.split()).lower()

    @cached_property
    def depths(self) -> dict[int, int]:
        """Distance from each token to its sentence root in the dependency tree."""
        depths: dict[int, int] = {}
        for token in self.spacy:
            steps, cur = 0, token
            while cur.head.i != cur.i and steps <= len(self.spacy):
                cur = cur.head
                steps += 1
            depths[token.i] = steps
        return depths
