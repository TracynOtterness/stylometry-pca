"""Checks for the Federalist Papers test corpus in corpora/federalist/.

Run from the repository root with:

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import csv
import json
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "corpora" / "federalist"


class FederalistCorpusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with (CORPUS / "essays.jsonl").open(encoding="utf-8") as f:
            cls.records = [json.loads(line) for line in f]
        with (CORPUS / "metadata.csv").open(encoding="utf-8", newline="") as f:
            cls.metadata = list(csv.DictReader(f))

    def test_has_85_essays_in_order(self) -> None:
        self.assertEqual([r["essay"] for r in self.records], list(range(1, 86)))
        self.assertEqual(len(self.metadata), 85)

    def test_essay_files_exist_one_per_essay(self) -> None:
        files = sorted((CORPUS / "essays").glob("federalist_*.txt"))
        self.assertEqual(len(files), 85)
        self.assertEqual(files[0].name, "federalist_01.txt")
        self.assertEqual(files[-1].name, "federalist_85.txt")

    def test_doc_ids_are_unique_and_match_files(self) -> None:
        ids = [r["doc_id"] for r in self.records]
        self.assertEqual(len(set(ids)), 85)
        for doc_id in ids:
            self.assertTrue((CORPUS / "essays" / f"{doc_id}.txt").exists(), doc_id)

    def test_essay_70_appears_once_with_its_title(self) -> None:
        rec = next(r for r in self.records if r["essay"] == 70)
        self.assertEqual(rec["title"], "The Executive Department Further Considered")

    def test_traditional_authorship_counts(self) -> None:
        counts = Counter(r["author"] for r in self.records)
        self.assertEqual(counts, Counter({"Hamilton": 51, "Madison": 17, "Disputed": 12, "Jay": 5}))

    def test_label_matches_author(self) -> None:
        for r in self.records:
            self.assertEqual(r["label"], r["author"])

    def test_printed_byline_kept_separately(self) -> None:
        rec = next(r for r in self.records if r["essay"] == 58)
        self.assertEqual(rec["author"], "Disputed")
        self.assertEqual(rec["byline"], "Madison")

    def test_35_essays_have_no_date(self) -> None:
        self.assertEqual(sum(1 for r in self.records if r["date"] is None), 35)

    def test_text_is_clean_prose(self) -> None:
        for r in self.records:
            text = r["text"]
            self.assertTrue(text.startswith("To the People"), r["doc_id"])
            self.assertNotIn("PUBLIUS.", text, r["doc_id"])
            self.assertNotIn("[1]", text, r["doc_id"])  # footnote markers removed
            self.assertNotIn("\n", text.replace("\n\n", ""), r["doc_id"])  # no hard line wraps
            self.assertGreater(len(text.split()), 500, r["doc_id"])

    def test_metadata_word_counts_match_text(self) -> None:
        by_id = {r["doc_id"]: r for r in self.records}
        for row in self.metadata:
            self.assertEqual(int(row["n_words"]), len(by_id[row["doc_id"]]["text"].split()))


if __name__ == "__main__":
    unittest.main()
