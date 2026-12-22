# Feature reference

Status: built 2026-12-22 by the feature-extractor thread. Applies to the output of
`uv run python -m stylometry.extract`. Companion to `architecture.md` and
`function-words.md`.

Every value is a raw rate or share. Standardising and group balancing belong to
the PCA step. Labels are never used to fit anything.

## Cleaning (before any feature)

Applied to every file, in this order (`src/stylometry/clean.py`):

1. Unicode NFC, `\n` line endings, byte-order mark removed.
2. Project Gutenberg licence wrapper removed (text outside the START and END lines).
3. YAML front matter (`---` ... `---`) at the start removed.
4. With `--drop-first-block`, everything up to the first blank line removed. The
   Federalist essays use this to drop their title and byline block.
5. Bracketed editorial notes (`[Transcriber's note ...]`) and numbered footnote
   markers (`[12]`) removed.
6. Em dashes set off with spaces, so `considerations;—the` yields two words.
   spaCy otherwise keeps the attached word inside one token and drops it from
   the counts. This was found by checking against an independent count.

## Shared definitions (`src/stylometry/document.py`)

- **Word**: a spaCy token with `is_alpha`. Contraction clitics (`n't`, `'s`) and
  numbers are not words.
- **Sentence**: a spaCy sentence with at least one word. A lone `...` is not a sentence.
- **Syntactic token**: any spaCy token that is not whitespace.
- **Parser**: spaCy `en_core_web_sm` 3.8.0. Each cleaned text is parsed once and
  cached (`.cache/stylometry/parse`), keyed by the text and the model and spaCy
  versions.

## Feature groups

| Group | Prefix | Count (Federalist) | What it measures | Denominator |
|---|---|---|---|---|
| `fw` | `fw:` | 65 | Function words chosen from closed-class POS tags, kept by document frequency | words, per 1,000 |
| `char2` | `char2:` | 50 | Top character bigrams by corpus frequency, spaces included | bigrams, per 1,000 |
| `char3` | `char3:` | 300 | Top character trigrams by corpus frequency, spaces included | trigrams, per 1,000 |
| `punct` | `punct:` | 22 | Count of each fixed punctuation symbol | words, per 1,000 |
| `typo` | `typo:` | 4 | Curly vs straight quotes, em vs en dash, ellipsis character | pair share, NaN if absent |
| `sent` | `sent:` | 7 | Sentence length in words: mean, median, sd, 10/25/75/90th percentiles | sentences |
| `word` | `word:` | 15 | Word length: mean, sd, share of words of length 1–12 and 13+ | words |
| `rich` | `rich:` | 3 | Hapax ratio, hapax share of types, MATTR (window 500) | tokens or types |
| `read` | `read:` | 1 | Flesch Reading Ease | words and sentences |
| `pos` | `pos:` | 17 | Universal POS tag share (all 17 tags) | syntactic tokens, per 100 |
| `pos2` | `pos2:` | 100 | Top POS bigrams by corpus frequency | bigrams, per 100 |
| `syn` | `syn:` | 4 | Subordinators per sentence, passive subjects per sentence, dependency depth (sentence max, token mean) | sentences |
| `ctr` | `ctr:` | 1 | Contraction clitics | words, per 1,000 |
| `cap` | `cap:` | 2 | All-caps words; capitalised mid-sentence non-PROPN words | words, per 1,000 |
| `dig` | `dig:` | 2 | Number tokens; digit share of characters | words, per 1,000 / chars |

Counts are for the Federalist run. Function-word and n-gram counts depend on
the corpus and the settings.

### Function words

Default (`pos-closed-class`). A token is a candidate if its POS is DET, PRON,
ADP, CCONJ, SCONJ, AUX or PART. Its lower-cased form is kept if it appears as
such a token in at least `fw_min_df` (0.8) of the documents. The `fw_n` (150)
most frequent survivors form the vocabulary.

In the Federalist run only 65 forms pass the 0.8 document-frequency floor, so
`fw` has 65 features, not 150. The config allows `fw_n` from 1 to 300 and the
floor is the binding constraint here. Lowering `fw_min_df` adds more forms.

Other sources: `public:common-function-words` (a hand-written list in
`src/stylometry/data/`, not from a published study) and `explicit:<path>`.

### Character n-grams

Text is lower-cased and whitespace collapsed to single spaces. Grams do not cross
documents. Feature names carry the gram exactly, spaces included.

### Vocabulary richness

- `rich:hapax_ratio` = hapax legomena / tokens.
- `rich:hapax_share_types` = hapax legomena / types.
- `rich:mattr` = mean type-token ratio over every 500-word window. Plain TTR is
  not reported. MATTR is NaN for texts shorter than the window, and such
  documents get a warning.

### Readability

Flesch Reading Ease, written out in the code, with syllables from pyphen's en_US
hyphenation. textstat was dropped: its syllable counter needs NLTK's CMU
dictionary, which the sandbox cannot download. Pyphen's syllable counts can
differ a little from CMU-based counts.

### Syntax

`syn:passive_per_sent` counts `nsubjpass` and `csubjpass` dependents. Each passive
clause has one nsubjpass, so the count tracks passive clauses.
`syn:depth_sent_max` is the mean over sentences of the deepest token's distance from its
root. `syn:depth_token_mean` is the mean depth over all syntactic tokens.

## Odd cases and how they are handled

| Input | Behaviour |
|---|---|
| Empty file, whitespace only, or no word tokens (`1 2 3`, `... !!!`) | Refused with an error that names the file |
| Duplicate document ids | Refused |
| Fewer words than `min_words` (100) | Kept, with a warning in `features.meta.json` |
| Fewer words than `mattr_window` (500) | Kept; `rich:mattr` is NaN, with a warning |
| One sentence | `sent:sd` is NaN |
| No sentences | Sentence and syntax features NaN, with a warning |
| Non-English text (CJK, Cyrillic, translated English) | Runs without error. Tagger quality drops, so syntax and function-word counts are less reliable. Users can drop groups |
| CRLF line endings | Normalised; same features as LF |
| Emoji, mixed numbers, all caps, curly quotes | Handled; typography shares NaN where the pair is absent |
| Labels absent, partial, or for unknown ids | Absent: no label column. Partial: blank labels. Unknown id: refused |

## How the features were checked

Four layers, all run on this branch.

1. **Hand-counted fixtures** (`tests/test_features.py`). Each family is tested on
   a short text whose expected values were worked out by hand, e.g. "one, two;
   three four ." gives 250 per 1,000 for each of comma, semicolon and full stop.
   Expected values were written before the code was run, and where a test
   disagreed with the code, the test's arithmetic was checked first. The four
   cases that failed on first run were test-side errors: a df floor the text did
   not meet, a miscounted character total, a miscounted word total, and a
   spaCy token ("c.") I had not allowed for.
2. **Odd-input and pipeline tests** (`tests/test_extract.py`): single word, no
   punctuation, CJK, Cyrillic, emoji, long sentence, CRLF, zero-word refusal,
   duplicate ids, label isolation, vocabulary reuse, determinism, strict JSON.
3. **Independent recount on the Federalist corpus.** A separate script, using
   regular expressions and plain string counting and sharing no code path with
   the extractor, recomputed 514 values: function-word rates, character-trigram
   rates, and punctuation rates, for every essay or a sample. All 514 agree
   after the em-dash rule is applied to both sides. The check found the em-dash
   tokenisation gap above, which is now fixed.
4. **MATTR** was recomputed naively (a fresh set per window) on spaCy's own word
   sequence for all 85 essays. The largest difference is 6e-15.

Not yet verified: the syllable counts against a CMU reference, and the tagger's
accuracy on these texts. Pyphen-based readability is a documented approximation.
