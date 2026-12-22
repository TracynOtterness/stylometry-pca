"""Build the Federalist Papers test corpus from the Project Gutenberg source.

Reads corpora/federalist/source/gutenberg-18-raw.txt (Project Gutenberg eBook #18)
and writes, under corpora/federalist/:

  essays/federalist_01.txt ... federalist_85.txt  one plain-text file per essay
  metadata.csv                                    one row per essay, no text
  essays.jsonl                                    one JSON object per essay, with text

Run from the repository root:

    python3 scripts/build_federalist.py

Standard library only. The output is deterministic, so rerunning the script
should leave git with no diff.

Authorship follows the traditional attribution (Mosteller & Wallace consensus).
The printed byline is kept separately, because the two disagree for No. 58.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "corpora" / "federalist" / "source" / "gutenberg-18-raw.txt"
OUT = ROOT / "corpora" / "federalist"

ESSAY_HEADER_RE = re.compile(r"\nTHE FEDERALIST\.\nNo\. ([IVXLC]+)\.\n")
BYLINE_RE = re.compile(
    r"\n(HAMILTON(?: OR MADISON| AND MADISON)?|MADISON|JAY)\n+\s*\nTo the People"
)
DATE_RE = re.compile(
    r"(January|February|March|April|May|June|July|August|September|October|"
    r"November|December) \d{1,2}, \d{4}"
)
FOOTNOTE_RE = re.compile(r"\[\d+\]")

BYLINE_NAMES = {
    "HAMILTON": "Hamilton",
    "MADISON": "Madison",
    "JAY": "Jay",
    "HAMILTON AND MADISON": "Hamilton and Madison",
    "HAMILTON OR MADISON": "Hamilton or Madison",
}


def traditional_author(n: int) -> str:
    """Traditional authorship grouping (Mosteller & Wallace consensus)."""
    if n in (2, 3, 4, 5, 64):
        return "Jay"
    if n in (49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 62, 63):
        return "Disputed"
    if n in (10, 14, 18, 19, 20) or 37 <= n <= 48:
        return "Madison"
    return "Hamilton"


def roman_to_int(s: str) -> int:
    values = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    total = 0
    for i, ch in enumerate(s):
        v = values[ch]
        if i + 1 < len(s) and values[s[i + 1]] > v:
            total -= v
        else:
            total += v
    return total


@dataclass
class Essay:
    number: int
    title: str
    venue: str
    date: str  # ISO 8601, or "" when the transcription has no dateline
    byline: str
    author: str
    text: str  # paragraphs separated by a blank line


def split_blocks(raw: str) -> list[tuple[int, str]]:
    """Return (essay number, block text) for every essay header in the source."""
    matches = list(ESSAY_HEADER_RE.finditer(raw))
    blocks = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
        blocks.append((roman_to_int(m.group(1)), raw[m.end():end]))
    return blocks


def parse_essay(number: int, block: str) -> Essay:
    byline_m = BYLINE_RE.search(block)
    if not byline_m:
        raise ValueError(f"No. {number}: byline not found")
    byline = BYLINE_NAMES[byline_m.group(1)]
    head = block[: byline_m.start()]
    # Keep the "To the People ..." salutation: it is part of the essay text.
    body = block[byline_m.end() - len("To the People"):]

    # Head: title lines, then an optional "For/From the ..." venue and date.
    chunks = [c.strip() for c in re.split(r"\n\s*\n", head) if c.strip()]
    venue_idx = next((i for i, c in enumerate(chunks) if re.match(r"(For|From) ", c)), None)
    if venue_idx is None:
        title_chunks, venue_chunk = chunks, ""
    else:
        title_chunks = chunks[:venue_idx]
        venue_chunk = " ".join(chunks[venue_idx:])
    title = re.sub(r"\s+", " ", " ".join(title_chunks)).strip()
    venue_m = re.match(r"(?:For|From) (?:the )?([^.]+?)\.", venue_chunk)
    venue = venue_m.group(1) if venue_m else ""
    date_m = DATE_RE.search(venue_chunk)
    date = ""
    if date_m:
        from datetime import datetime

        date = datetime.strptime(date_m.group(0), "%B %d, %Y").date().isoformat()

    # Body: everything up to the PUBLIUS signature, then paragraphs.
    end = body.find("PUBLIUS.")
    if end != -1:
        body = body[:end]
    paragraphs = []
    for para in re.split(r"\n\s*\n", body):
        cleaned = re.sub(r"\s+", " ", FOOTNOTE_RE.sub("", para)).strip()
        if cleaned:
            paragraphs.append(cleaned)
    text = "\n\n".join(paragraphs)

    return Essay(
        number=number,
        title=title,
        venue=venue,
        date=date,
        byline=byline,
        author=traditional_author(number),
        text=text,
    )


def load_essays() -> list[Essay]:
    raw = SOURCE.read_text(encoding="utf-8")
    # Essay 70 appears twice in this edition. Keep the clean second copy and
    # drop the first, which has an editorial note where the title should be.
    by_number: dict[int, str] = {}
    for number, block in split_blocks(raw):
        if number == 70 and "two slightly different versions" in block:
            continue
        if number in by_number:
            raise ValueError(f"duplicate essay No. {number}")
        by_number[number] = block
    if sorted(by_number) != list(range(1, 86)):
        raise ValueError("expected essays 1 through 85")
    return [parse_essay(n, by_number[n]) for n in range(1, 86)]


def write_outputs(essays: list[Essay]) -> None:
    essays_dir = OUT / "essays"
    essays_dir.mkdir(parents=True, exist_ok=True)
    for old in essays_dir.glob("federalist_*.txt"):
        old.unlink()

    for e in essays:
        doc_id = f"federalist_{e.number:02d}"
        header = (
            f"{e.title}\n"
            f"Federalist No. {e.number} | {e.author} | printed byline: {e.byline}\n\n"
        )
        (essays_dir / f"{doc_id}.txt").write_text(header + e.text + "\n", encoding="utf-8")

    with (OUT / "metadata.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["doc_id", "essay", "title", "author", "byline", "venue", "date", "n_words"])
        for e in essays:
            w.writerow([
                f"federalist_{e.number:02d}", e.number, e.title, e.author, e.byline,
                e.venue, e.date, len(e.text.split()),
            ])

    with (OUT / "essays.jsonl").open("w", encoding="utf-8") as f:
        for e in essays:
            record = {
                "doc_id": f"federalist_{e.number:02d}",
                "essay": e.number,
                "title": e.title,
                "author": e.author,
                "byline": e.byline,
                "venue": e.venue,
                "date": e.date or None,
                "label": e.author,
                "text": e.text,
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    write_outputs(load_essays())
    print(f"wrote 85 essays to {OUT.relative_to(ROOT)}")
