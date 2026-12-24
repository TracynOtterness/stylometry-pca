// Cleaning and tokenising, mirroring src/stylometry/clean.py and document.py.
// Not spaCy: words are runs of letters, sentences are split on terminal punctuation.

const FRONT_MATTER = /^---[ \t]*\n[\s\S]*?\n---[ \t]*\n/;
const GUTENBERG_START = /^\*\*\*\s*START OF (?:THIS |THE )?PROJECT GUTENBERG[^\n]*$/im;
const GUTENBERG_END = /^\*\*\*\s*END OF (?:THIS |THE )?PROJECT GUTENBERG[^\n]*$/im;
const EDITORIAL_NOTE = /\[(?:Transcriber|Editor|Illustration|Footnote|Note)[^\]]*\]/gi;
const FOOTNOTE_MARKER = /\[\d{1,4}\]/g;
const WORD = /\p{L}+/gu;
const SENTENCE_END = /[.!?]+["'\u201d\u2019)\]]*\s+/;

export function cleanText(raw: string): string {
  let text = raw.normalize("NFC").replace(/\uFEFF/g, "").replace(/\r\n?/g, "\n");
  const start = GUTENBERG_START.exec(text);
  if (start) text = text.slice(start.index + start[0].length);
  const end = GUTENBERG_END.exec(text);
  if (end) text = text.slice(0, end.index);
  text = text.replace(FRONT_MATTER, "");
  text = text.replace(EDITORIAL_NOTE, "").replace(FOOTNOTE_MARKER, "");
  text = text.split("\u2014").join(" \u2014 ");
  return text.trim();
}

export function words(text: string): string[] {
  return text.match(WORD) ?? [];
}

export function sentenceWordCounts(text: string): number[] {
  const counts: number[] = [];
  for (const part of text.split(SENTENCE_END)) {
    const n = words(part).length;
    if (n > 0) counts.push(n);
  }
  return counts;
}
