"""Feature extraction: a corpus folder in, ``features.parquet`` and ``features.meta.json`` out.

Run from the repository root:

    uv run python -m stylometry.extract corpora/federalist/essays --out out/federalist

Options: ``--labels labels.csv`` attaches labels after extraction,
``--config settings.toml`` overrides defaults, ``--reuse-meta path`` projects a
new corpus onto the vocabularies stored in an earlier run, and
``--cache-dir`` sets where parses are cached.

Output layout:

- ``features.parquet``: one row per document. Columns are ``doc_id``, then
  ``label`` if labels were given, then one float column per feature.
- ``features.meta.json``: the extractor version, the spaCy model, the settings,
  every feature with its group and description, the learned vocabularies, and
  per-document statistics and warnings.

Features are raw rates. Standardising and group balancing belong to the PCA
step, not here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from . import __version__
from .clean import clean_text
from .config import ExtractConfig
from .corpus import CorpusError, load_corpus, load_labels
from .document import Document
from .features import build_families
from .features.base import Family
from .parse import Parser

PARQUET_NAME = "features.parquet"
META_NAME = "features.meta.json"


class ExtractError(ValueError):
    """Raised when the corpus cannot be measured at all."""


@dataclass
class ExtractResult:
    table: pd.DataFrame
    meta: dict[str, Any]
    warnings: list[str] = field(default_factory=list)


def _doc_stats(doc: Document) -> dict[str, Any]:
    text_hash = hashlib.sha256(doc.text.encode("utf-8")).hexdigest()
    return {
        "doc_id": doc.doc_id,
        "n_words": doc.n_words,
        "n_sentences": len(doc.sentence_word_counts),
        "n_chars": len(doc.text),
        "clean_sha256": text_hash,
    }


def build_documents(
    folder: str | Path, cfg: ExtractConfig, parser: Parser, drop_first_block: bool | None = None
) -> list[Document]:
    drop = cfg.drop_first_block if drop_first_block is None else drop_first_block
    docs = []
    for raw in load_corpus(folder):
        text = clean_text(raw.raw_text, drop_first_block=drop)
        docs.append(Document(doc_id=raw.doc_id, text=text, spacy=parser.parse(text)))
    empty = [d.doc_id for d in docs if d.n_words == 0]
    if empty:
        raise ExtractError(f"documents with no words after cleaning: {', '.join(empty)}")
    return docs


def extract(
    docs: list[Document],
    cfg: ExtractConfig,
    *,
    labels: dict[str, str] | None = None,
    reuse_meta: dict[str, Any] | None = None,
    parser_info: dict[str, str] | None = None,
    cleaning: dict[str, Any] | None = None,
) -> ExtractResult:
    """Measure ``docs``. Labels are attached to the output only, after all fitting.

    ``reuse_meta`` is a previously written meta dict. Families found there are
    projected with their stored state and are not refitted.
    """
    if not docs:
        raise ExtractError("no documents to extract")
    ids = [d.doc_id for d in docs]
    if len(set(ids)) != len(ids):
        raise ExtractError("duplicate document ids")

    families = build_families(cfg)
    stored: dict[str, dict[str, Any]] = {}
    if reuse_meta is not None:
        stored = {f["name"]: f["state"] for f in reuse_meta["families"]}

    states: dict[str, dict[str, Any]] = {}
    for fam in families:
        states[fam.name] = stored[fam.name] if fam.name in stored else fam.fit(docs, cfg)

    feature_meta: list[dict[str, Any]] = []
    seen: dict[str, str] = {}
    for fam in families:
        for item in fam.describe(states[fam.name]):
            name = item["name"]
            if name in seen:
                raise ExtractError(f"feature name {name!r} from {fam.name} clashes with {seen[name]}")
            seen[name] = fam.name
            feature_meta.append({"name": name, "group": fam.name, "description": item["description"]})
    names = [f["name"] for f in feature_meta]

    rows = []
    for doc in docs:
        row: dict[str, Any] = {"doc_id": doc.doc_id}
        if labels is not None:
            row["label"] = labels.get(doc.doc_id, "")
        values: dict[str, float] = {}
        for fam in families:
            got = fam.transform(doc, states[fam.name])
            values.update(got)
        for name in names:
            row[name] = float(values[name])
        rows.append(row)
    table = pd.DataFrame(rows)

    warnings: list[str] = []
    stats = [_doc_stats(d) for d in docs]
    for s in stats:
        doc_warnings = []
        if s["n_words"] < cfg.min_words:
            doc_warnings.append(f"{s['n_words']} words, below min_words={cfg.min_words}")
        if s["n_words"] < cfg.mattr_window:
            doc_warnings.append(f"shorter than mattr_window={cfg.mattr_window}; rich:mattr is NaN")
        if s["n_sentences"] == 0:
            doc_warnings.append("no sentences; sentence and syntax features are NaN")
        s["warnings"] = doc_warnings
        for w in doc_warnings:
            warnings.append(f"{s['doc_id']}: {w}")

    nan_cols = [c for c in names if table[c].isna().any()]
    if nan_cols:
        warnings.append(f"{len(nan_cols)} feature columns contain NaN values")

    meta = {
        "extractor_version": __version__,
        "parser": parser_info or {},
        "config": cfg.to_dict(),
        "cleaning": cleaning or {},
        "n_documents": len(docs),
        "documents": stats,
        "warnings": warnings,
        "features": feature_meta,
        "families": [{"name": f.name, "state": states[f.name]} for f in families],
    }
    return ExtractResult(table=table, meta=meta, warnings=warnings)


def write_outputs(result: ExtractResult, out_dir: str | Path) -> tuple[Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    parquet = out / PARQUET_NAME
    meta_path = out / META_NAME
    result.table.to_parquet(parquet, index=False)
    meta_path.write_text(json.dumps(_json_safe(result.meta), indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                         encoding="utf-8")
    return parquet, meta_path


def _json_safe(meta: dict[str, Any]) -> dict[str, Any]:
    """NaN is not valid JSON. Keep the meta strict by converting it to null."""
    def fix(x: Any) -> Any:
        if isinstance(x, float) and not math.isfinite(x):
            return None
        if isinstance(x, dict):
            return {k: fix(v) for k, v in x.items()}
        if isinstance(x, list):
            return [fix(v) for v in x]
        return x
    return fix(meta)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="stylometry.extract", description=__doc__.split("\n")[0])
    ap.add_argument("corpus", help="folder of .txt files, one document per file")
    ap.add_argument("--out", required=True, help="output folder")
    ap.add_argument("--labels", help="CSV with columns doc_id,label (never used for fitting)")
    ap.add_argument("--config", help="TOML file with extraction settings")
    ap.add_argument("--reuse-meta", help="features.meta.json from an earlier run; reuse its vocabularies")
    ap.add_argument("--cache-dir", default=".cache/stylometry/parse", help="parse cache folder")
    ap.add_argument("--drop-first-block", action="store_true",
                    help="drop everything up to the first blank line in each file (title and byline)")
    args = ap.parse_args(argv)

    try:
        cfg = ExtractConfig.from_toml(args.config) if args.config else ExtractConfig()
        if args.drop_first_block:
            cfg.drop_first_block = True
        parser = Parser(cfg.spacy_model, cache_dir=args.cache_dir)
        docs = build_documents(args.corpus, cfg, parser)
        labels = None
        if args.labels:
            labels = load_labels(args.labels, [d.doc_id for d in docs])
        reuse = None
        if args.reuse_meta:
            reuse = json.loads(Path(args.reuse_meta).read_text(encoding="utf-8"))
        result = extract(
            docs, cfg, labels=labels, reuse_meta=reuse,
            parser_info=parser.model_info,
            cleaning={"drop_first_block": cfg.drop_first_block,
                      "rules": ["gutenberg_licence", "yaml_front_matter", "editorial_notes",
                                "footnote_markers"]},
        )
    except (CorpusError, ExtractError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    parquet, meta_path = write_outputs(result, args.out)
    for w in result.warnings:
        print(f"warning: {w}", file=sys.stderr)
    print(f"wrote {len(result.table)} rows x {result.table.shape[1]} columns to {parquet}")
    print(f"wrote {meta_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
