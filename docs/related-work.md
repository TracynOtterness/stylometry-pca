# Related work: PCA for stylometry

Source: Claude Doc "Related work: PCA for stylometry" (Dec 2026),
https://claude.ai/artifact/8Pf44Z5M1RaiUxfCp3tAaJ

Rows marked * are from memory or secondary sources; the paper itself was not opened. Check them before quoting.

## Summary

This report covers only open-set and unsupervised work: methods that never assume the true author is in a fixed candidate list. PCA and clustering of function-word frequencies have been used this way since the late 1980s (Burrows, Holmes, Binongo, Eder). They often separate authors when samples are long and genre is held constant.

The open-set alternatives to closed-set attribution are authorship verification with a "no" answer, author clustering with an unknown number of authors, and style change detection inside one document. Our project should reuse scikit-learn for PCA and clustering, Plotly for the 3D view, and spaCy, textstat and scikit-learn's `CountVectorizer` (possibly pystylometry) for features. Labels should only ever color the plot and score it afterwards, never shape it.

## Tools to reuse

Nothing off the shelf does the whole pipeline in Python, so we should assemble mature pieces and only write the glue and the feature catalogue ourselves. Recommended pick in bold.

| Job | Option | What it gives us | Verdict |
|---|---|---|---|
| Tokenizing, POS tags, parses | **[spaCy](https://spacy.io/)** | Fast tokenizer, sentence splitter, POS and dependency tags; feeds syntactic features | **Use** as the NLP backbone |
| Tokenizing (alt) | [NLTK](https://www.nltk.org/) | Tokenizers, stopword lists, corpus helpers | Optional, for corpora and word lists |
| Readability and counts | **[textstat](https://pypi.org/project/textstat)** (MIT, v0.7.13, Feb 2026) | Flesch, Flesch-Kincaid, Gunning Fog, SMOG, ARI, Coleman-Liau, Dale-Chall; syllable, word, sentence counts | **Use** for the readability block |
| Broad stylometric metrics | **[pystylometry](https://pypi.org/project/pystylometry/)** (MIT, v1.4.3, Feb 2026) | 50+ metrics: lexical richness (TTR, MTLD, Yule's K, hapax), readability, POS ratios, character and n-gram profiles, plus an intra-document style-drift module | **Evaluate first** for features and drift. Ignore its closed-set attribution module (Delta, Zeta against candidates). Young project: pin a version and spot-check values |
| Function-word / n-gram counts | **[scikit-learn](https://scikit-learn.org/) `CountVectorizer`** | Most-frequent-word and character n-gram frequency matrices | **Use**. Pick the vocabulary from the whole corpus by frequency, never by how well words split known authors |
| PCA | **scikit-learn [`PCA`](https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.PCA.html) + `StandardScaler`** | SVD-based PCA with `explained_variance_ratio_` and `components_` (loadings) | **Use**. It centers but does not scale, so add `StandardScaler` to get the correlation-matrix PCA the literature uses |
| Clustering, unknown number of authors | **scikit-learn clustering** (agglomerative, DBSCAN/HDBSCAN) | Groups documents without labels or a preset k | **Use** later as the open-set partner to PCA (the PAN author-clustering setup) |
| Same-author probability for a pair | [faststylometry](https://github.com/fastdatascience/faststylometry) (MIT) | Delta distances with a calibrated probability that two texts share an author | Optional, for pairwise verification. Its attribution mode is closed-set; don't use that |
| Reference implementation | [stylo (R)](https://journal.r-project.org/articles/RJ-2016-007) | Unsupervised tools: correlation-matrix PCA, cluster analysis, bootstrap consensus trees, consensus networks | **Don't adopt** (R), but use it to sanity-check our PCA plots on the same corpus |
| 3D interactive plot | **[Plotly](https://plotly.com/python/3d-scatter-plots/)** (`scatter_3d`) | Rotatable, zoomable WebGL scatter with hover text and color by label; exports standalone HTML | **Use** for the first version |
| 3D custom page | [three.js](https://threejs.org/) | Full control over look, animation, camera | Only if Plotly's look isn't "beautiful" enough; much more work |

Dropped: JGAAP, a Java GUI built around attributing a text to one of a fixed set of candidates.

One open check: pystylometry's metric definitions should be compared with textstat and stylo on a few texts before we trust it, because it is a new library and we have not verified its outputs.

## Literature: unsupervised and open-set work

Only studies whose method works without a fixed candidate list are included. Two families qualify: unsupervised projection and clustering, where labels are only used afterwards to read the plot, and open-set methods, which can answer "none of these" or need no candidates at all.

### Unsupervised PCA and clustering

| Year | Work | What they did | Finding |
|---|---|---|---|
| 2017 | [Eder, "Visualization in stylometry: Cluster analysis using networks"](https://scispace.com/pdf/visualization-in-stylometry-cluster-analysis-using-networks-334wkbo547.pdf) (DSH 32(1)) | Links each text to its nearest stylistic neighbours across 100 to 1,000 most frequent words, sums the links into a consensus network | Names the main weakness of unsupervised stylometry: unstable, unvalidated plots that invite cherry-picking. Consensus across many settings is the fix; applies equally to our PCA |
| 2016 | [Eder, Rybicki & Kestemont, "Stylometry with R"](https://journal.r-project.org/articles/RJ-2016-007) (R Journal 8(1)) | The stylo package: frequency culling, correlation-matrix PCA, clustering, bootstrap consensus trees | Made unsupervised PCA of the top 100 to 1,000 words the field's default exploratory plot |
| 2009 | [Stamatatos, "A survey of modern authorship attribution methods"](https://www.clips.uantwerpen.be/~walter/educational/material/Stamatatos_survey2009.pdf) (JASIST 60(3)) | Survey of feature types (lexical, character, syntactic, semantic) | Use only as a catalogue for our F features; most methods it surveys are closed-set |
| 2003 | [Binongo, "Who Wrote the 15th Book of Oz?"](https://www.digitalmitford.org/courses/tutorials/Binongo-Chance.pdf) (Chance 16(2)) | Standardized PCA of the 50 most frequent function words on 223 blocks of 5,000 words; no labels used in the fit | PC1 (about 20% of variance) splits Baum from Thompson on its own; the 15th book falls on Thompson's side. The closest template for our project, though the reading of the plot still compares two named authors |
| 2001 | [Hoover, "Experiments in Multivariate Analysis and Authorship Attribution"](https://dh-abstracts.library.virginia.edu/works/174) | PCA and cluster analysis of function words on novels and criticism | Under 90% accuracy at best; failed on some 2 to 4 author sets. A caution on trusting the picture |
| 1999 | [Binongo & Smith, "The application of principal component analysis to stylometry"](https://bibbase.org/network/publication/binongo-smith-theapplicationofprincipalcomponentanalysistostylometry-1999) (LLC 14(4)) | \*PCA of function words, applied to Shakespeare and Wilkins | \*Tutorial on how and why PCA works on word rates; worth reading in full |
| 1992 | [Holmes, "A Stylometric Analysis of Mormon Scripture"](https://www.physics.smu.edu/pseudo/ScienceReligion/MormonStylometric.pdf) (JRSS A 155(1)) | PCA and clustering of 5 vocabulary-richness measures on 24 samples of 10,000 words | Joseph Smith's own writings and Isaiah form separate groups; the Book of Mormon's "prophets" do not separate. An example of PCA answering "how many voices?" without candidates |
| 1987 | Burrows, *Computation into Criticism* | \*PCA and correlation of the 30 most common words in Jane Austen's characters' dialogue | \*Characters' idiolects separate; established the most-frequent-words method |

### Open-set equivalents

| Year | Work | Setting | What it does | Finding |
|---|---|---|---|---|
| 2023 | [Zangerle et al., "Overview of the Multi-Author Writing Style Analysis Task at PAN 2023"](https://dbis-web1.uibk.ac.at/sites/default/files/2023-11/zangerle-pan-2023.pdf) (CLEF) | Style change detection, no reference authors | Flags paragraph boundaries where the writing style changes inside one document | Best F1 0.98 when topics vary, about 0.82 when all paragraphs share a topic, so topic leaks into "style" |
| 2019 | [Bevendorff et al., "Generalizing Unmasking for Short Texts"](https://aclanthology.org/N19-1068/) (NAACL) | Verification, one pair | Makes unmasking work on texts of about four printed pages | 75 to 80% accuracy, with high precision and an adjustable recall trade-off |
| 2016 | [Stamatatos et al., PAN 2016 Author Clustering](https://pan.webis.de/clef16/pan16-web/author-clustering.html) (CLEF) | Clustering, number of authors unknown | Groups up to 100 documents by author and ranks pairs by likelihood of shared authorship | The standard benchmark for exactly our open-set question; scored with BCubed F and mean average precision. English, Dutch, Greek |
| 2016 | [Kestemont et al., "Authenticating the writings of Julius Caesar"](https://www.clips.uantwerpen.be/~walter/papers/2016/kskkd16.pdf) (Expert Systems with Applications 63) | Verification against background "impostors" | General Impostors: repeatedly samples features and distractor authors from a background corpus and asks if the text is closer to the target than to all distractors | Gallic War books 1 to 7 are Caesar's, book 8 is Hirtius'; the African and Spanish Wars are likely by one or two other authors. Avoided web-crawled impostors for reproducibility |
| 2014 | [Stolerman et al., "Breaking the Closed-World Assumption in Stylometric Authorship Attribution"](https://rd.springer.com/chapter/10.1007/978-3-662-44952-3_13) (IFIP Digital Forensics) | Open-world attribution | Classify-Verify: any classifier's answer must pass a verification step, else "unknown" | Classic classifiers fail when the author is outside the set; with verification, F1 0.87 in the open world |
| 2014 | [Koppel & Winter, "Determining if two documents are written by the same author"](https://cs.cornell.edu/courses/cs6740/2016sp/classes/Determining%20If%20Two%20Documents%20Are%20by%20the%20Same.pdf) (JASIST 65(1)) | Verification, one pair, no candidates | Impostors method: X and Y are same-author if they stay more similar to each other than to impostor texts across random feature subsets | Turns a pair question into a many-candidate one using generic background texts. Too few impostors give false positives; genre-mismatched ones give false negatives |
| 2011 | [Stein, Lipka & Prettenhofer, "Intrinsic plagiarism analysis"](https://www.doi.org/10.1007/S10579-010-9115-Y) (LRE 45) | Intrinsic analysis, no reference corpus | Finds stylistic outliers within one document via chunking, style models and one-class classification | A template for checking a single document's consistency with no outside texts at all |
| 2011 | [Koppel, Schler & Argamon, "Authorship Attribution in the Wild"](https://touroscholar.touro.edu/president_pubs/281) (LRE 45(1)) | Thousands of candidates, "don't know" allowed | \*Random-feature-subset similarity voting; abstains when no candidate wins often enough | \*High precision when the method is allowed to say "don't know" |
| 2004 | [Koppel & Schler, "Authorship Verification as a One-Class Classification Problem"](https://icml.cc/Conferences/2004/proceedings/abstracts/415.htm) (ICML) | Verification, one known author | Unmasking: drops the most discriminating features one round at a time and watches how fast two text sets stop being separable | Same-author pairs collapse quickly. Needed book-length texts until Bevendorff (2019) |

## Reading the plots in practice

As a reading of what PCA plots look like in practice, Hugh Craig's [chapter in *A Companion to Digital Humanities*](https://companions.digitalhumanities.org/DH/content/9781405103213_chapter_20.html) runs PCA on 12 common words across 25 Shakespeare plays: PC1 (33%) contrasts dialogue words (*I*, *you*) with narrative words (*of*, *the*) and splits off the histories, which is genre, not authorship.

## Limitations and pitfalls

The literature's main warning is that PCA finds the biggest source of variance, and that is often genre, topic, period or text length rather than author.

- **Candidate assumptions can sneak back in.** PCA is unsupervised, but three later steps can make it closed-set again: picking features because they split known authors, choosing which texts go in the corpus as a suspect list, and reading the plot as "which colored cluster is the unknown nearest?". Open-set work avoids the first two with frequency-only feature choice and a broad background corpus (the impostors idea), and the third with an explicit "belongs to no cluster" outcome.
- **The corpus defines the axes.** PCs are directions of greatest variance in whatever texts are included, so adding or removing texts changes the picture. Eder (2017) shows single plots are unstable and recommends consensus over many settings.
- **Genre and topic dominate.** Craig's Shakespeare PC1 separates histories from comedies, not hands, and PAN 2023 style-change scores fall from 0.98 to about 0.82 once topic cues are removed. Hold genre constant; keep content-heavy features optional.
- **Short texts are noisy.** Expect overlap below a few thousand words per sample (Binongo used 5,000-word blocks; unmasking needed book length until 2019). Several Federalist papers are near 2,000 words.
- **Scaling decides the answer.** Unscaled PCA lets *the* and *of* dominate. The literature uses standardized (correlation-matrix) PCA.
- **Mixed feature types skew PCA.** 500 word rates beside 10 readability scores lets the larger block set the axes. Feature groups should be selectable or weighted.
- **Low variance explained.** Binongo's PC1 and PC2 carry only about 27% of the variance, so a 3D plot shows a minority of the signal. Report explained variance per axis.
- **A visual split is not proof.** Hoover's under-90% results show clusters need a quantitative check, ideally one that also works without labels (cluster stability across settings).

## Implications for our project

What would make this more than a re-run of Binongo is the large, mixed feature set and an honest check of whether the 3D view helps.

1. **Keep labels out of every fitted step.** Vocabulary selection, scaling and the PCA fit see only the N x F matrix. The label column is carried alongside for coloring and for after-the-fact scoring only.
2. **Choose features by corpus frequency, never by discriminating power.** Selecting words that best split known authors is the classic closed-set leak.
3. **Validate on known-answer corpora, used only as tests.** The Federalist Papers (labels from Mosteller & Wallace, with the 12 disputed papers marked "disputed") and the Oz books check whether unsupervised structure lines up with authorship. The method itself is never told the candidates.
4. **Organize features into named groups** (function-word rates, character n-grams, lexical richness, readability, syntactic/POS) and let the viewer toggle them before PCA, to test which families carry authorship.
5. **Show why points separate.** Explained variance for PC1 to PC3 and the top loadings per axis.
6. **Measure clustering without assuming authors.** Report cluster stability across feature counts (Eder's consensus idea) and, when labels exist, a silhouette or BCubed score by label as an evaluation only.
7. **Leave room for open-set extensions:** unknown-k clustering (PAN 2016 setup), pairwise verification against a background impostor corpus (Koppel & Winter; Kestemont et al.), and within-document style change detection (Stein et al.; PAN 2023). Each keeps "none of these" or "no candidates" as a possible answer.
8. **Support fixed-size blocks** (Binongo used 5,000 words), which also enables within-document drift plots.

## Open questions

- Which corpora beyond the Federalist Papers should we target first?
- Should the label column allow "disputed" or "unknown" as a class shown in grey?
- Do you want a broad background corpus (generic texts of the same genre and era) bundled in, so unknown documents are compared against many unrelated authors rather than a chosen suspect list?

## Sources

All links are in the tables above. Pages opened for this report: the stylo R Journal article, faststylometry README, pystylometry and textstat on PyPI, scikit-learn PCA docs, Binongo (2003), Holmes (1992), Hoover (2001), Craig's Companion chapter, Eder (2017), the PAN 2016 author clustering page, Zangerle et al. (2023), Kestemont et al. (2016), Koppel & Winter (2014), Stolerman et al. (2014 abstract), Stein et al. (2011 abstract), Bevendorff et al. (2019 abstract) and Koppel & Schler (2004 abstract). Rows marked * rely on memory or citation pages only and should be checked before being quoted.
