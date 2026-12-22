"""spaCy parsing with an on-disk cache.

Each cleaned text is parsed once. The result is stored as a spaCy ``DocBin``
under a key made from the cleaned text and the model and library versions, so a
changed model or text never reads a stale parse.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import spacy
from spacy.language import Language
from spacy.tokens import Doc, DocBin

DEFAULT_MODEL = "en_core_web_sm"


class Parser:
    def __init__(self, model: str = DEFAULT_MODEL, cache_dir: str | Path | None = None) -> None:
        self.nlp: Language = spacy.load(model)
        self.model_info = {
            "name": model,
            "version": str(self.nlp.meta["version"]),
            "spacy_version": spacy.__version__,
        }
        self.cache_dir = Path(cache_dir) if cache_dir is not None else None
        if self.cache_dir is not None:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _key(self, text: str) -> str:
        payload = json.dumps([self.model_info, text], ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def parse(self, text: str) -> Doc:
        path = None
        if self.cache_dir is not None:
            path = self.cache_dir / f"{self._key(text)}.spacy"
            if path.exists():
                docs = list(DocBin().from_bytes(path.read_bytes()).get_docs(self.nlp.vocab))
                if len(docs) == 1 and docs[0].text == text:
                    return docs[0]
        if len(text) + 1 > self.nlp.max_length:
            self.nlp.max_length = len(text) + 1
        doc = self.nlp(text)
        if path is not None:
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(DocBin(docs=[doc]).to_bytes())
            os.replace(tmp, path)
        return doc
