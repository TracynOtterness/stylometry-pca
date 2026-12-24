// Feature groups that need no tagger. The Python extractor also computes POS,
// syntax, readability, richness, contractions, caps and digits; those are not
// computed here, so browser scenes will not match a Python run on the same texts.
import { FUNCTION_WORDS } from "./function-words";
import { cleanText, sentenceWordCounts, words } from "./text";

// Same symbols as src/stylometry/features/punctuation.py.
const PUNCT_SYMBOLS = [",", ";", ":", ".", "!", "?", '"', "'", "(", ")", "-", "\u2014", "\u2013",
  "\u2026", "[", "]", "/", "&", "*", "@", "#", "%"];
const TOP_BIGRAMS = 50;
const TOP_TRIGRAMS = 300;

export const NOT_COMPUTED_IN_BROWSER = ["pos", "pos2", "syn", "typo", "rich", "read", "ctr", "cap", "dig"];

export interface FeatureTable {
  names: string[];
  groups: Record<string, string>;
  rows: number[][]; // one row per document, same order as the input
}

export function cleanedDocs(raws: string[]): string[] {
  return raws.map(cleanText);
}

function mean(xs: number[]): number {
  return xs.reduce((a, b) => a + b, 0) / xs.length;
}

function sd(xs: number[]): number {
  const m = mean(xs);
  return Math.sqrt(xs.reduce((a, b) => a + (b - m) ** 2, 0) / xs.length);
}

// Linear interpolation between order statistics, as numpy's default percentile.
function percentile(sorted: number[], p: number): number {
  const pos = (sorted.length - 1) * p;
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
}

// Counts n-grams over code points, as Python's str does.
function ngramCounts(chars: string[], n: number): Map<string, number> {
  const counts = new Map<string, number>();
  for (let i = 0; i + n <= chars.length; i++) {
    const g = chars.slice(i, i + n).join("");
    counts.set(g, (counts.get(g) ?? 0) + 1);
  }
  return counts;
}

// Top n grams by corpus frequency, ties broken alphabetically so runs repeat exactly.
function topGrams(perDoc: Map<string, number>[], n: number): string[] {
  const total = new Map<string, number>();
  for (const counts of perDoc) for (const [g, c] of counts) total.set(g, (total.get(g) ?? 0) + c);
  return [...total.entries()]
    .sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0))
    .slice(0, n)
    .map(([g]) => g);
}

export function computeFeatures(cleaned: string[]): FeatureTable {
  const names: string[] = [];
  const groups: Record<string, string> = {};
  const add = (name: string, group: string): void => {
    names.push(name);
    groups[name] = group;
  };
  const rows: number[][] = cleaned.map(() => []);

  // Character n-grams: lower-case, whitespace collapsed, grams do not cross documents.
  const squashed = cleaned.map((t) => Array.from(t.toLowerCase().replace(/\s+/g, " ")));
  for (const [n, top, group] of [[2, TOP_BIGRAMS, "char2"], [3, TOP_TRIGRAMS, "char3"]] as const) {
    const perDoc = squashed.map((chars) => ngramCounts(chars, n));
    const denoms = squashed.map((chars) => Math.max(chars.length - n + 1, 1));
    for (const g of topGrams(perDoc, top)) {
      add(`${group}:${g}`, group);
      perDoc.forEach((counts, i) => rows[i].push(((counts.get(g) ?? 0) / denoms[i]) * 1000));
    }
  }

  const tokens = cleaned.map((t) => words(t).map((w) => w.toLowerCase()));

  // Function words from the public list, per 1,000 words.
  for (const fw of FUNCTION_WORDS) {
    add(`fw:${fw}`, "fw");
    tokens.forEach((toks, i) => {
      const c = toks.filter((w) => w === fw).length;
      rows[i].push((c / toks.length) * 1000);
    });
  }

  // Punctuation symbols, per 1,000 words, counted in the cleaned text.
  for (const s of PUNCT_SYMBOLS) {
    add(`punct:${s}`, "punct");
    cleaned.forEach((t, i) => {
      const c = t.split(s).length - 1;
      rows[i].push((c / tokens[i].length) * 1000);
    });
  }

  // Word length in code points.
  const wordLens = tokens.map((toks) => toks.map((w) => Array.from(w).length));
  add("word:len_mean", "word");
  add("word:len_sd", "word");
  add("word:share_1_12", "word");
  add("word:share_13_plus", "word");
  wordLens.forEach((lens, i) => {
    rows[i].push(mean(lens), sd(lens));
    rows[i].push(lens.filter((l) => l <= 12).length / lens.length);
    rows[i].push(lens.filter((l) => l >= 13).length / lens.length);
  });

  // Sentence length in words.
  const sentLens = cleaned.map((t) => sentenceWordCounts(t));
  for (const name of ["mean", "median", "sd", "p10", "p25", "p75", "p90"]) add(`sent:${name}`, "sent");
  sentLens.forEach((lens, i) => {
    const sorted = [...lens].sort((a, b) => a - b);
    rows[i].push(
      mean(lens),
      percentile(sorted, 0.5),
      sd(lens),
      percentile(sorted, 0.1),
      percentile(sorted, 0.25),
      percentile(sorted, 0.75),
      percentile(sorted, 0.9),
    );
  });

  return { names, groups, rows };
}
