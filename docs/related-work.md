# Related work: PCA for stylometry

Source: Claude Doc "Related work: PCA for stylometry" (Dec 2026),
https://claude.ai/artifact/8Pf44Z5M1RaiUxfCp3tAaJ

> This is a condensed copy. The full tables and citations live in the Claude
> Doc. Rows marked * in that doc rely on memory or citation pages and should
> be checked before quoting.

## Summary

This report covers only open-set and unsupervised work: methods that never
assume the true author is in a fixed candidate list. PCA and clustering of
function-word frequencies have been used this way since the late 1980s
(Burrows, Holmes, Binongo, Eder). They often separate authors when samples
are long and genre is held constant.

Open-set alternatives to closed-set attribution: authorship verification with
a "no" answer, author clustering with an unknown number of authors, and style
change detection inside one document.

Labels should only ever colour the plot and score it afterwards, never shape it.

## Tools to reuse

| Job | Choice | Verdict |
|---|---|---|
| Tokenizing, POS, parses | spaCy | Use as the NLP backbone |
| Tokenizing (alt) | NLTK | Optional, for corpora and word lists |
| Readability and counts | textstat | Use for the readability block |
| Broad stylometric metrics | pystylometry (v1.4.3) | Evaluate first for features and drift. Ignore its closed-set attribution module. Pin a version and spot-check values |
| Function-word / n-gram counts | scikit-learn `CountVectorizer` | Use. Pick vocabulary by corpus frequency, never by how well words split authors |
| PCA | scikit-learn `PCA` + `StandardScaler` | Use. Add the scaler to get the correlation-matrix PCA the literature uses |
| Clustering, unknown k | scikit-learn agglomerative, DBSCAN/HDBSCAN | Use later as the open-set partner to PCA |
| Pairwise same-author probability | faststylometry (MIT) | Optional for verification. Do not use its closed-set attribution mode |
| Reference implementation | stylo (R) | Do not adopt; use to sanity-check PCA plots |
| 3D interactive plot | Plotly `scatter_3d` | Use for the first version |
| 3D custom page | three.js | Only if Plotly is not beautiful enough |

Dropped: JGAAP, a Java GUI built around attributing a text to one of a fixed set of candidates.

One open check: pystylometry's metric definitions should be compared with
textstat and stylo on a few texts before we trust it.

## Literature: unsupervised PCA and clustering

- **2017**, Eder, "Visualization in stylometry: cluster analysis using networks" (DSH 32(1)). Consensus networks over many settings. Single plots are unstable; consensus is the fix.
- **2016**, Eder, Rybicki & Kestemont, "Stylometry with R" (R Journal 8(1)). The stylo package. Made unsupervised PCA of the top 100 to 1,000 words the field's default exploratory plot.
- **2009**, Stamatatos, "A survey of modern authorship attribution methods" (JASIST 60(3)). Feature catalogue for our F features.
- **2003**, Binongo, "Who Wrote the 15th Book of Oz?" (Chance 16(2)). Standardized PCA of the 50 most frequent function words on 223 blocks of 5,000 words. PC1 (about 20% of variance) splits Baum from Thompson. The closest template for this project.
- **2001**, Hoover, "Experiments in Multivariate Analysis and Authorship Attribution". PCA and cluster analysis of function words. Under 90% accuracy at best.
- **1999**, Binongo & Smith, "The application of principal component analysis to stylometry" (LLC 14(4)). *PCA of function words on Shakespeare and Wilkins.
- **1992**, Holmes, "A Stylometric Analysis of Mormon Scripture" (JRSS A 155(1)). PCA and clustering of 5 richness measures on 24 samples of 10,000 words.
- **1987**, Burrows, *Computation into Criticism*. *PCA of the 30 most common words in Austen's dialogue.

## Literature: open-set equivalents

- **2023**, Zangerle et al., PAN 2023 multi-author writing style analysis (CLEF). Style change detection with no reference authors. Best F1 0.98 when topics vary, about 0.82 when all paragraphs share a topic.
- **2019**, Bevendorff et al., "Generalizing Unmasking for Short Texts" (NAACL). Verification on about four printed pages. 75 to 80% accuracy.
- **2016**, Stamatatos et al., PAN 2016 Author Clustering (CLEF). Number of authors unknown. The standard benchmark for this project's open-set question.
- **2016**, Kestemont et al., "Authenticating the writings of Julius Caesar" (ESWA 63). General Impostors verification against background impostors.
- **2014**, Stolerman et al., "Breaking the Closed-World Assumption in Stylometric Authorship Attribution". Classify-Verify.
- **2014**, Koppel & Winter, "Determining if two documents are written by the same author" (JASIST 65(1)). Impostors method for pair verification.
- **2011**, Stein, Lipka & Prettenhofer, "Intrinsic plagiarism analysis" (LRE 45). Intrinsic analysis with no reference corpus.
- **2011**, Koppel, Schler & Argamon, "Authorship Attribution in the Wild" (LRE 45(1)). Thousands of candidates, "don't know" allowed.
- **2004**, Koppel & Schler, "Authorship Verification as a One-Class Classification Problem" (ICML). Unmasking.

## Limitations and pitfalls

- **Candidate assumptions can sneak back in.** Three later steps can make PCA closed-set again: choosing features because they split known authors, choosing suspect texts for the corpus, and reading the plot as "which cluster is the unknown nearest?". Use frequency-only feature choice, a broad background corpus, and an explicit "belongs to no cluster" outcome.
- **The corpus defines the axes.** Adding or removing texts changes the picture. Eder (2017) recommends consensus over many settings.
- **Genre and topic dominate.** Craig's Shakespeare PC1 separates histories from comedies. Hold genre constant; keep content-heavy features optional.
- **Short texts are noisy.** Expect overlap below a few thousand words per sample. Several Federalist papers are near 2,000 words.
- **Scaling decides the answer.** Unscaled PCA lets "the" and "of" dominate.
- **Mixed feature types skew PCA.** Feature groups should be selectable or weighted.
- **Low variance explained.** Report explained variance per axis.
- **A visual split is not proof.** Check clusters quantitatively, ideally with stability across settings.

## Implications for this project

1. Keep labels out of every fitted step.
2. Choose features by corpus frequency, never by discriminating power.
3. Validate on known-answer corpora (Federalist, Oz), used only as tests.
4. Organize features into named groups and let the viewer toggle them.
5. Show explained variance for PC1 to PC3 and the top loadings per axis.
6. Measure clustering without assuming authors: stability across feature counts.
7. Leave room for open-set extensions: unknown-k clustering, impostor verification, style change detection.
8. Support fixed-size blocks (Binongo used 5,000 words).

## Open questions

- Which corpora beyond the Federalist Papers should we target first?
- Should the label column allow "disputed" or "unknown" as a grey class?
- Do you want a broad background corpus bundled in, so unknown documents are compared against many unrelated authors?
