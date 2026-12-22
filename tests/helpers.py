"""Shared helpers for the extractor tests. Parses are cached across test modules."""

from __future__ import annotations

import functools
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from stylometry.clean import clean_text  # noqa: E402
from stylometry.config import ExtractConfig  # noqa: E402
from stylometry.document import Document  # noqa: E402
from stylometry.parse import Parser  # noqa: E402


@functools.lru_cache(maxsize=1)
def _parser() -> Parser:
    return Parser()


def make_doc(text: str, doc_id: str = "t", *, drop_first_block: bool = False) -> Document:
    cleaned = clean_text(text, drop_first_block=drop_first_block)
    return Document(doc_id=doc_id, text=cleaned, spacy=_parser().parse(cleaned))


def make_docs(texts: dict[str, str]) -> list[Document]:
    return [make_doc(t, i) for i, t in texts.items()]


def default_cfg(**kw) -> ExtractConfig:
    return ExtractConfig(**kw)
