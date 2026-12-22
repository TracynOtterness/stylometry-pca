# stylometry

Open-set, unsupervised stylometry with PCA. The pipeline extracts stylistic
features from a folder of texts, projects them with PCA, and writes static
files that a 3D web viewer can render.

Status: feature extractor built (`src/stylometry/extract.py`). Projection and the
viewer are next. See `docs/features.md` for every feature and how it was checked.

## Setup

This project uses [uv](https://docs.astral.sh/uv/) for Python packages.

```bash
uv sync
uv run python -c "import stylometry; print(stylometry.__version__)"
```

The spaCy English model (`en_core_web_sm`) is a declared dependency and installs
with `uv sync`.

## Extract features

```bash
uv run python -m stylometry.extract corpora/federalist/essays --out out/federalist --drop-first-block
```

Writes `features.parquet` (one row per document) and `features.meta.json`
(settings, feature list, learned vocabularies, warnings). Add `--labels` to attach
labels after extraction, `--config` for a TOML file of settings, and
`--reuse-meta` to project a new corpus onto an earlier run's vocabularies.

## Layout

- `src/stylometry/`: Python package. `extract.py` is the extraction CLI; `features/` holds one module per feature group
- `corpora/federalist/`: 85-essay Federalist Papers test corpus (see its README)
- `scripts/build_federalist.py`: rebuilds the corpus from its Gutenberg source
- `tests/`: unit tests (`uv run python -m unittest discover -s tests -v`)
- `docs/related-work.md`: literature and tool picks
- `docs/architecture.md`: repo layout, stack and data contracts

## Method principles

- Labels never shape the fit. They only colour the plot and score it afterwards.
- Features are chosen by corpus frequency, never by how well they split authors.
- No method assumes a fixed candidate-author set.
