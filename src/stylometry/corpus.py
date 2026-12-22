"""Reading a corpus folder and its optional labels file.

A corpus is a folder of ``*.txt`` files, one document per file. The document id
is the file name without ``.txt``. Labels come from an optional CSV with the
columns ``doc_id,label``. Labels are attached to the output after extraction;
no feature is ever computed from them.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path


class CorpusError(ValueError):
    """Raised when the corpus or its labels cannot be used as given."""


@dataclass(frozen=True)
class RawDocument:
    doc_id: str
    raw_text: str


def load_corpus(folder: str | Path) -> list[RawDocument]:
    """Read every ``*.txt`` file directly inside ``folder``, sorted by id."""
    folder = Path(folder)
    if not folder.is_dir():
        raise CorpusError(f"corpus folder not found: {folder}")
    docs = []
    for path in sorted(folder.glob("*.txt")):
        docs.append(RawDocument(doc_id=path.stem, raw_text=path.read_bytes().decode("utf-8-sig")))
    if not docs:
        raise CorpusError(f"no .txt files in {folder}")
    return docs


def load_labels(path: str | Path, doc_ids: list[str]) -> dict[str, str]:
    """Read ``doc_id,label`` rows. Every row must name a known document.

    Documents without a row get an empty label, so the output keeps one row per
    document. Duplicate rows for one id are an error.
    """
    path = Path(path)
    known = set(doc_ids)
    labels: dict[str, str] = {}
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or not {"doc_id", "label"} <= set(reader.fieldnames):
            raise CorpusError(f"{path} needs the columns doc_id,label")
        for row in reader:
            doc_id = row["doc_id"].strip()
            if doc_id not in known:
                raise CorpusError(f"label row for unknown document: {doc_id!r}")
            if doc_id in labels:
                raise CorpusError(f"duplicate label row for document: {doc_id!r}")
            labels[doc_id] = row["label"].strip()
    return {doc_id: labels.get(doc_id, "") for doc_id in doc_ids}
