"""Text cleaning: remove front matter, licence blocks and editorial apparatus.

The cleaner only removes material that is not the author's prose. It does not
change words, case or punctuation. Each rule is a plain regular expression so a
reader can check it by eye.
"""

from __future__ import annotations

import re
import unicodedata

# Project Gutenberg licence wrapper. The start and end lines are fixed by the
# publisher; everything outside them is the licence or catalogue text.
_GUTENBERG_START = re.compile(
    r"^\*\*\*\s*START OF (?:THIS |THE )?PROJECT GUTENBERG[^\n]*$", re.IGNORECASE | re.MULTILINE
)
_GUTENBERG_END = re.compile(
    r"^\*\*\*\s*END OF (?:THIS |THE )?PROJECT GUTENBERG[^\n]*$", re.IGNORECASE | re.MULTILINE
)
# Editorial notes in square brackets, e.g. "[Transcriber's note: ...]".
_EDITORIAL_NOTE = re.compile(
    r"\[(?:Transcriber|Editor|Illustration|Footnote|Note)[^\]]*\]", re.IGNORECASE
)
# Numbered footnote markers, e.g. "prostitute,[1]".
_FOOTNOTE_MARKER = re.compile(r"\[\d{1,4}\]")
# YAML-style front matter at the very start of a file.
_YAML_FRONT_MATTER = re.compile(r"\A---[ \t]*\n.*?\n---[ \t]*\n", re.DOTALL)
_BLANK_LINE = re.compile(r"\n[ \t]*\n")


def clean_text(raw: str, *, drop_first_block: bool = False) -> str:
    """Return the author's prose from a raw text file.

    Steps, in order:

    1. Normalise to NFC Unicode and to ``\\n`` line endings; drop a byte-order mark.
    2. Keep only the text between the Project Gutenberg start and end lines.
    3. Remove a leading YAML front matter block (``---`` ... ``---``).
    4. If ``drop_first_block``, remove everything up to the first blank line.
       Use this for corpora whose files start with a title and byline block.
    5. Remove editorial notes in square brackets and numbered footnote markers.
    6. Set em dashes off with spaces. spaCy otherwise keeps "word\u2014word"
       as one token, so the second word would silently drop out of word counts.
    7. Strip leading and trailing whitespace.

    Line wraps inside paragraphs are kept. Tokenisation handles them, and the
    character n-gram family collapses whitespace itself.
    """
    text = unicodedata.normalize("NFC", raw)
    text = text.replace("\ufeff", "").replace("\r\n", "\n").replace("\r", "\n")

    start = _GUTENBERG_START.search(text)
    if start is not None:
        text = text[start.end():]
    end = _GUTENBERG_END.search(text)
    if end is not None:
        text = text[: end.start()]

    text = _YAML_FRONT_MATTER.sub("", text, count=1)

    if drop_first_block:
        stripped = text.lstrip("\n")
        match = _BLANK_LINE.search(stripped)
        if match is not None:
            text = stripped[match.end():]

    text = _EDITORIAL_NOTE.sub("", text)
    text = _FOOTNOTE_MARKER.sub("", text)
    text = text.replace("\u2014", " \u2014 ")
    return text.strip()
