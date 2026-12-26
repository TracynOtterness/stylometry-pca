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

## Use it on your own texts

The GitHub Pages demo shows the Federalist scene only. To run the method on your
own documents, work from a clone:

1. Clone the repo and run the Setup steps above (`uv sync`).
2. Put one plain-text file per document in a folder, for example `my-texts/`.
   Optional: a CSV with `doc_id,label` columns to colour points afterwards.
3. Extract features and project them:

   ```bash
   uv run python -m stylometry.extract my-texts --out out/mine
   uv run python -m stylometry.project out/mine --out web/fixtures/mine-scene.json
   ```

   Run `uv run python -m stylometry.extract --help` for the other options
   (`--labels`, `--config`).
4. Start the viewer from `web/` and open it:

   ```bash
   cd web && npm ci && npx vite
   ```

   Then open `http://localhost:5173/?scene=mine-scene.json`, or open
   `http://localhost:5173/` and pick the scene from the **Scene** list in the side panel.

**Where the viewer looks for scenes:** the viewer server reads only the `*.json`
files in `web/fixtures/`. The Scene list shows exactly those files, so a scene
has to be written there (step 3 does this) before it appears. Files elsewhere in
the repo are not listed. The built site (`npm run build`) lists the scenes that
were in `web/fixtures/` at build time. Generated outputs (`*.parquet`,
`features.meta.json`) are not committed.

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
