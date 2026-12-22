# Federalist Papers test corpus

All 85 essays of *The Federalist* (1787–1788), for unit tests and for trying
out the pipeline. Each essay is one document. Chunking is not used.

## Source

- Project Gutenberg eBook #18, *The Federalist Papers* by Alexander Hamilton,
  John Jay and James Madison: https://www.gutenberg.org/ebooks/18
- Stored in this repo as `source/gutenberg-18-raw.txt`, copied from
  `data-raw/Federalist-raw.txt` in the friendly/HistData repository on GitHub
  (https://github.com/friendly/HistData). The Gutenberg licence block was
  already stripped from that copy.
- The essays are in the US public domain. The Gutenberg licence applies to
  the eBook text.
- Essay 70 appears twice in this edition. The build keeps the clean second
  copy and drops the first.

## Files

| File | Contents |
| --- | --- |
| `essays/federalist_NN.txt` | Plain text, one file per essay. Header line, then the text. |
| `essays.jsonl` | One JSON object per essay with all fields and the full text. |
| `metadata.csv` | Same metadata as `essays.jsonl`, without the text. |
| `source/gutenberg-18-raw.txt` | The unmodified source the build reads. |

`essays.jsonl` fields:

- `doc_id`: `federalist_01` to `federalist_85`.
- `essay`: the essay number, 1–85.
- `title`: the title as printed.
- `author`: traditional authorship (Mosteller & Wallace consensus):
  Hamilton 51, Madison 17, Jay 5, Disputed 12 (Nos. 49–58, 62, 63).
- `byline`: the byline as printed. It differs from `author` for Nos. 18–20
  (`Hamilton and Madison`), Nos. 49–57, 62, 63 (`Hamilton or Madison`), and
  No. 58 (`Madison`).
- `venue`: the newspaper, or `McLEAN's Edition`.
- `date`: ISO date, or `null` for the 35 essays with no dateline in this
  transcription.
- `label`: same as `author`. Use it for colouring plots, not for fitting.
- `text`: body text, paragraphs separated by a blank line, footnote markers
  removed, line wraps joined.

## Rebuilding

```bash
python3 scripts/build_federalist.py
python3 -m unittest discover -s tests -v
```

The build uses only the Python standard library and is deterministic.
