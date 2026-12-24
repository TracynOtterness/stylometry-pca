# stylometry

Open-set, unsupervised stylometry with PCA. The pipeline extracts stylistic
features from a folder of texts, projects them with PCA, and writes static
files that a 3D web viewer can render.

Status: feature extractor (`src/stylometry/extract.py`) and projection
(`src/stylometry/project.py`) built. The viewer reads a scene file; the Federalist
scene is `web/fixtures/federalist-scene.json`, opened with `?scene=federalist-scene.json`. See `docs/features.md` for every feature and how it was checked.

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

## Project

```bash
uv run python -m stylometry.project out/federalist --out web/fixtures/federalist-scene.json
```

Standardises the features, balances feature groups, runs PCA on the features only,
and writes `scene.json` (schema `scene/v1`) for the viewer. Labels are read after
the fit and only set colours.

## Viewer: your own texts

The viewer has an "Use your own texts" button. It takes a folder of `.txt` files
(UTF-8, at least 100 words each, at least 4 files), checks every file, and
computes the scene in the browser. Nothing is uploaded. Subfolder names become
labels, used only to colour points after the fit.

The browser computes a subset of the Python features: character bigrams and
trigrams, punctuation, function words from the public list, and word and
sentence length. It has no tagger, so POS, syntax and readability features are
missing and the numbers will not match a Python run on the same texts. The
scene records this in `settings.features_not_computed_in_browser`.

## Layout

- `src/stylometry/`: Python package. `extract.py` is the extraction CLI; `features/` holds one module per feature group
- `corpora/federalist/`: 85-essay Federalist Papers test corpus (see its README)
- `scripts/build_federalist.py`: rebuilds the corpus from its Gutenberg source
- `src/stylometry/project.py`: PCA projection CLI, writes the viewer's scene file
- `tests/`: unit tests (`uv run python -m unittest discover -s tests -v`)
- `docs/related-work.md`: literature and tool picks
- `docs/architecture.md`: repo layout, stack and data contracts

## Method principles

- Labels never shape the fit. They only colour the plot and score it afterwards.
- Features are chosen by corpus frequency, never by how well they split authors.
- No method assumes a fixed candidate-author set.
