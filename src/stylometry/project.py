"""Projection: ``features.parquet`` in, ``scene.json`` out.

Run from the repository root:

    uv run python -m stylometry.project out/federalist --out web/fixtures/federalist-scene.json

The input folder is the output of ``stylometry.extract``. The steps are:

1. Drop features that are NaN for any document, and features with no variance.
   Both are listed in the scene settings.
2. Standardise every remaining feature to z-scores.
3. Balance feature groups (default): divide each column by the square root of
   its group's size, so every group has the same total variance. Without this,
   the 300 char3 columns would outweigh the 1 Flesch column. ``--balance none``
   skips this step.
4. Run PCA on the scaled matrix and keep the first ``--components`` (default 10).

Labels are read only after the PCA. They set colours in ``colour_map`` and are
stored per document, and nothing in steps 1 to 4 uses them.

The output follows contract 2 (``scene/v1``): per document, its id, label and
PC scores; per PC, its explained variance ratio and its largest loadings.
Loadings are the PCA eigenvectors on the scaled features, so their size depends
on the scaling choices above.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

SCHEMA = "scene/v1"
FEATURES_NAME = "features.parquet"
META_NAME = "features.meta.json"
PALETTE = [
    "#e4572e", "#17bebb", "#ffc914", "#7b2cbf", "#6a994e",
    "#f72585", "#4cc9f0", "#fb8500", "#90be6d", "#b5838d",
]
UNLABELLED_NAME = None
BALANCE_MODES = ("group-variance", "none")


class ProjectError(ValueError):
    """Raised when the features cannot be projected as given."""


def _feature_groups(meta: dict[str, Any], columns: list[str]) -> dict[str, str]:
    known = {f["name"]: f["group"] for f in meta["features"]}
    missing = [c for c in columns if c not in known]
    if missing:
        raise ProjectError(f"features without a group in the meta file: {missing[:5]}")
    return {c: known[c] for c in columns}


def project(
    table: pd.DataFrame,
    groups: dict[str, str],
    *,
    n_components: int = 10,
    balance: str = "group-variance",
    top_loadings: int = 10,
) -> dict[str, Any]:
    """Fit the projection and return the scene dict.

    ``table`` holds ``doc_id``, an optional ``label`` column, and feature columns
    named in ``groups``. ``groups`` maps each feature to its group.
    """
    if balance not in BALANCE_MODES:
        raise ProjectError(f"balance must be one of {BALANCE_MODES}")
    if table["doc_id"].duplicated().any():
        raise ProjectError("duplicate document ids")
    n_docs = len(table)
    if n_docs < 3:
        raise ProjectError("need at least 3 documents for a projection")

    feature_cols = list(groups)
    x = table[feature_cols].to_numpy(dtype=float)
    nan_cols = [c for c, col in zip(feature_cols, x.T) if np.isnan(col).any()]
    keep = [c for c in feature_cols if c not in set(nan_cols)]
    x = table[keep].to_numpy(dtype=float)
    stds = x.std(axis=0)
    const_cols = [c for c, s in zip(keep, stds) if s == 0]
    keep = [c for c in keep if c not in set(const_cols)]
    if len(keep) < 2:
        raise ProjectError("fewer than two usable features after dropping NaN and constant columns")
    x = table[keep].to_numpy(dtype=float)

    z = StandardScaler().fit_transform(x)
    if balance == "group-variance":
        sizes = Counter(groups[c] for c in keep)
        scale = np.array([1.0 / np.sqrt(sizes[groups[c]]) for c in keep])
        z = z * scale

    k = min(n_components, n_docs - 1, len(keep))
    pca = PCA(n_components=k, svd_solver="full")
    scores = pca.fit_transform(z)

    labels = table["label"] if "label" in table.columns else pd.Series([""] * n_docs)
    labels = [None if (pd.isna(v) or str(v).strip() == "") else str(v).strip() for v in labels]
    names = sorted({l for l in labels if l is not None})
    colour_map = {name: PALETTE[i % len(PALETTE)] for i, name in enumerate(names)}

    pcs = []
    for i in range(k):
        comp = pca.components_[i]
        order = np.argsort(-np.abs(comp))[:top_loadings]
        pcs.append({
            "name": f"PC{i + 1}",
            "explained_variance": round(float(pca.explained_variance_ratio_[i]), 6),
            "top_loadings": [
                {"feature": keep[j], "loading": round(float(comp[j]), 6)} for j in order
            ],
        })

    docs = []
    for row, label, pc in zip(table["doc_id"], labels, scores):
        docs.append({
            "id": str(row),
            "label": label,
            "pc": [round(float(v), 6) for v in pc],
        })

    group_counts = Counter(groups[c] for c in keep)
    return {
        "schema": SCHEMA,
        "settings": {
            "n_documents": n_docs,
            "n_features": len(keep),
            "features": sorted(group_counts),
            "feature_counts": dict(sorted(group_counts.items())),
            "dropped": {"nan": nan_cols, "constant": const_cols},
            "scaling": "standardize",
            "group_balance": balance,
            "pca": {"n_components": k, "svd_solver": "full", "fit_on": "features_only"},
            "loadings": "PCA eigenvectors on the scaled features",
            "top_loadings": top_loadings,
            "labels_used_for_fit": False,
        },
        "colour_map": colour_map,
        "pcs": pcs,
        "docs": docs,
    }


def load_features(folder: str | Path) -> tuple[pd.DataFrame, dict[str, str], dict[str, Any]]:
    folder = Path(folder)
    parquet = folder / FEATURES_NAME
    meta_path = folder / META_NAME
    if not parquet.is_file() or not meta_path.is_file():
        raise ProjectError(f"expected {FEATURES_NAME} and {META_NAME} in {folder}")
    table = pd.read_parquet(parquet)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    skip = {"doc_id", "label"}
    feature_cols = [c for c in table.columns if c not in skip]
    return table, _feature_groups(meta, feature_cols), meta


def write_scene(scene: dict[str, Any], out: str | Path) -> Path:
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(scene, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="stylometry.project", description=__doc__.split("\n")[0])
    ap.add_argument("features", help="folder holding features.parquet and features.meta.json")
    ap.add_argument("--out", required=True, help="scene.json path to write")
    ap.add_argument("--components", type=int, default=10, help="number of principal components to keep")
    ap.add_argument("--balance", choices=BALANCE_MODES, default="group-variance")
    args = ap.parse_args(argv)
    try:
        table, groups, _meta = load_features(args.features)
        scene = project(table, groups, n_components=args.components, balance=args.balance)
    except (ProjectError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    path = write_scene(scene, args.out)
    s = scene["settings"]
    print(f"wrote {path}: {s['n_documents']} documents, {s['n_features']} features, "
          f"{len(scene['pcs'])} PCs, dropped {len(s['dropped']['nan'])} NaN and "
          f"{len(s['dropped']['constant'])} constant features")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
