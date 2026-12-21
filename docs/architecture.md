# PCA stylometry tool: architecture recommendation

Status: proposed 2026-12-21, not yet confirmed. Source Claude Doc:
https://claude.ai/artifact/CYoSruuyedA5gCKZLyGA86

## Recommendation

One repo with a Python pipeline that writes static files, and a static web
viewer that reads them. No backend.

- **Extraction (component 1):** a Python package and CLI that turns a folder
  of texts plus an optional labels file into `features.parquet` (N x F, plus
  label) and a small `features.meta.json`.
- **Projection (component 2a):** a second CLI step that scales features, runs
  scikit-learn PCA, and writes `scene.json` with 3D coordinates, labels,
  explained variance and top loadings.
- **Viewer (component 2b):** Vite + TypeScript + React with Three.js (via
  react-three-fiber). It fetches `scene.json` and draws the 3D plot. Hosted on
  GitHub Pages.

## Options compared

| Option | How it works | Strengths | Weaknesses |
|---|---|---|---|
| A. Python only | One package; Plotly 3D chart as HTML or in a notebook | Fastest to first answer | Limited styling and interaction |
| B. Python pipeline + static viewer (recommended) | Python CLIs write parquet and JSON; static app renders | Full visual control; free hosting; clear file contract | Two languages |
| C. Backend service | FastAPI extracts and projects on request | Live re-projection; user uploads | Hosting, state, more to build |

Phase-2 idea: with N around 85, the viewer could re-run PCA in the browser for
interactivity without a server.

## Contracts

**Contract 1: `features.parquet`**
- One row per document. Columns: `doc_id`, optional `label`, then one column per feature.
- Feature names carry a group prefix, e.g. `fw:upon`, `char3:_th`, `pos:ADJ`, `punct:;`, `sent:len_mean`, `read:flesch`.
- Counts are rates (per 1,000 tokens or characters).
- `features.meta.json` records extractor version, settings, and each feature's group.

**Contract 2: `scene.json`**
- Per document: id, label, display title, coordinates for top 10 PCs.
- Per PC: explained variance ratio, top positive and negative loadings.
- Run settings: feature groups, scaling method, label colour map.

## Method choices

- Standardize every feature (z-scores) before PCA.
- Balance feature groups; optionally scale each group to equal total variance.
- Optional chunking (for example 1,000-word chunks), as a flag.

## Feature groups (first pass)

| Group | Prefix | Rough size |
|---|---|---|
| Function words | `fw:` | 70 to 300 |
| Character n-grams | `char2:`, `char3:`, `char4:` | 300 to 1,000 (top-k) |
| Word bigrams | `w2:` | 100 to 300 |
| Part of speech | `pos:`, `pos2:` | about 217 |
| Punctuation | `punct:` | about 15 |
| Sentence and word length | `sent:`, `word:` | about 20 |
| Vocabulary richness | `rich:` | about 6 |
| Readability | `read:` | about 8 |
| Syntax | `syn:` | about 50 |

Favour content-independent features, because topic words let PCA separate
documents by subject rather than author.

## Stack

- Python 3.12, uv
- spaCy (English model) for tokens, POS, parses
- scikit-learn for n-grams, scaling, PCA
- textstat for readability
- pandas + pyarrow for tables and Parquet
- Viewer: Vite, TypeScript, React, react-three-fiber, drei; hosted on GitHub Pages

## Open questions

- Chunk documents or keep them whole by default? Federalist papers run from about 1,000 to over 3,000 words.
- Equal weight per feature group, or plain standardization, as the default projection?
- Which Federalist labels: Hamilton, Madison, Jay, joint, and the 12 disputed papers as their own colour?
- Does the related-work report turn up an existing extractor worth adopting?
