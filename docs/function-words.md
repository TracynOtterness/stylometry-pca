# Function-word feature definition

Status: decided 2026-12-21 for the first extractor. Applies to the `fw:` feature
group in `features.parquet`. Companion to `architecture.md`.

## Decision

The default function-word set is defined by part of speech and then selected by
document frequency in the user's own corpus. Hand-written public lists stay
available as a named option.

1. **Closed-class tags.** Using spaCy's English tagger, a token is a candidate
   function word if its coarse POS tag is one of: `DET`, `PRON`, `ADP`,
   `CCONJ`, `SCONJ`, `AUX`, `PART`. Proper nouns, content words, numbers and
   punctuation are excluded.
2. **Lowercase** the lemma-free surface form, so "The" and "the" count as one
   feature.
3. **Document-frequency filter.** Keep candidates that appear in at least
   `min_df` of the documents (default 0.8). Rank the survivors by corpus
   frequency and keep the top `n` (default 150, allowed range 70 to 300).
4. **Record the list.** The exact words, their document frequencies and the
   settings go into `features.meta.json`. A new document is projected onto this
   stored vocabulary and never triggers a new selection.

No labels, candidate author sets or split quality enter any step. This keeps the
tool open-set.

## Why not a fixed public list as the default

| | Public list (fixed) | Corpus-derived (POS + df) |
|---|---|---|
| Reproducible across projects | Yes, if the same list is used | Only with the same corpus and settings |
| Stable when the corpus changes | Yes | No, so the stored vocabulary must be reused |
| Fits the user's texts | Not tuned; some words may be rare or absent, adding zero-heavy noise | Yes, by construction |
| Topic leakage | Low if the list is truly function words | Low, because content and proper nouns are excluded by tag |
| Ambiguous members | Common lists disagree; some include words such as "will" or "one" | Decided by the tagger's tag, not a hand list |
| Comparable to published studies | Yes | Only approximately |
| Translated English | Behaves as the list was built | Can pick up translator habits if the corpus is a single translator's output |

The POS rule still depends on the tagger and on a short hand-chosen list of tags,
so the approach is not fully independent of human choices. Those choices are
written down here and in `features.meta.json`.

## Configuration

`function_words.source` takes one of:

- `pos-closed-class` (default): the procedure above, with `min_df` and `n`.
- `public:<name>`: a named list shipped in the package, for comparison with the
  literature. The list name and version are recorded in the metadata.
- `explicit:<path>`: a user-supplied word list, one word per line.

## Translated texts

The tool treats translated English as a known confound, not as something it can
detect automatically. Function words and syntax carry the most translator
signal, so:

- The `fw:` and `syn:` groups are reported separately in `scene.json`, so a user
  can see how much of the separation they explain.
- A run can drop any feature group. The default configuration does not drop
  groups; the user decides.

## Open items

- Confirm the tag set against the spaCy version pinned in `uv.lock`.
- Decide whether the `min_df` threshold should count tokens or documents. The
  default counts documents.
