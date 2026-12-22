# stylometry

Open-set, unsupervised stylometry with PCA. The pipeline extracts stylistic
features from a folder of texts, projects them with PCA, and writes static
files that a 3D web viewer can render.

Status: package skeleton only. No feature code yet.

## Setup

This project uses [uv](https://docs.astral.sh/uv/) for Python packages.

```bash
uv sync
uv run python -c "import stylometry; print(stylometry.__version__)"
```

The spaCy English model is not a declared dependency yet. Install it when
the extractor needs it:

```bash
uv run python -m spacy download en_core_web_sm
```

## Layout

- `src/stylometry/`: Python package (extraction and projection CLIs, to come)
- `corpora/federalist/`: 85-essay Federalist Papers test corpus (see its README)
- `scripts/build_federalist.py`: rebuilds the corpus from its Gutenberg source
- `tests/`: unit tests (`python3 -m unittest discover -s tests -v`)
- `docs/related-work.md`: literature and tool picks
- `docs/architecture.md`: repo layout, stack and data contracts

## Method principles

- Labels never shape the fit. They only colour the plot and score it afterwards.
- Features are chosen by corpus frequency, never by how well they split authors.
- No method assumes a fixed candidate-author set.
