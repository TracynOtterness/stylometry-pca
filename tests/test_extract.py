"""Pipeline tests: odd inputs, label isolation, stored-vocabulary reuse, output files."""

import json
import math
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from helpers import make_doc, make_docs, default_cfg
from stylometry.config import ExtractConfig
from stylometry.extract import ExtractError, extract, write_outputs, _json_safe


ODD_TEXTS = {
    "single_word": "Hello",
    "no_punctuation": "This sentence has no punctuation at all and it keeps going for a while",
    "cjk": "日本語のテキストです。これは二番目の文です。 Another sentence follows here.",
    "cyrillic": "Привет мир. Это тест. Here is some English too.",
    "emoji": "I love this 😀😀. Really 🎉 it works! Yes.",
    "numbers_mixed": "In 1787 and 1788 there were 85 essays, 3 authors and 12.5% votes.",
    "crlf": "Line one.\r\nLine two is here.\r\n\r\nNew paragraph starts now.",
    "all_caps_shout": "STOP RIGHT NOW. THIS IS URGENT! WHY ARE YOU STILL READING?",
    "quotes_mixed": "She said “hi” and he said \"bye\" and it\u2019s over.",
    "long_sentence": " ".join(["word"] * 1500) + ".",
}


class OddInputTest(unittest.TestCase):
    def test_every_odd_text_extracts_without_error_and_with_consistent_columns(self):
        docs = make_docs(ODD_TEXTS)
        result = extract(docs, default_cfg(char_orders={2: 10, 3: 20}, fw_min_df=0.5, fw_n=10))
        table = result.table
        self.assertEqual(len(table), len(ODD_TEXTS))
        self.assertEqual(list(table["doc_id"]), list(ODD_TEXTS))
        feature_cols = [c for c in table.columns if c != "doc_id"]
        self.assertEqual(len(feature_cols), len(set(feature_cols)))
        self.assertTrue(all(table[c].dtype.kind == "f" for c in feature_cols))

    def test_single_word_document_has_defined_and_undefined_features(self):
        docs = make_docs({"x": "Hello", "y": "Hello there my friend, how are you doing today?"})
        table = extract(docs, default_cfg(char_orders={2: 5}, fw_min_df=0.5, fw_n=5)).table
        row = table.set_index("doc_id").loc["x"]
        self.assertEqual(row["word:len_mean"], 5.0)
        self.assertEqual(row["punct:,"], 0.0)
        self.assertTrue(math.isnan(row["sent:sd"]))      # one sentence
        self.assertTrue(math.isnan(row["rich:mattr"]))    # shorter than the window
        self.assertTrue(math.isnan(row["typo:em_dash_share"]))

    def test_long_sentence_gives_expected_length_and_depth(self):
        table = extract(make_docs({"l": ODD_TEXTS["long_sentence"]}),
                        default_cfg(char_orders={2: 5}, fw_min_df=0.5, fw_n=5)).table
        row = table.iloc[0]
        self.assertEqual(row["sent:mean"], 1500.0)  # 1500 word tokens; the final full stop is not a word
        self.assertTrue(math.isnan(row["sent:sd"]))

    def test_crlf_text_matches_lf_text(self):
        a = make_doc("Line one.\r\nLine two is here.")
        b = make_doc("Line one.\nLine two is here.")
        self.assertEqual(a.text, b.text)

    def test_zero_word_documents_are_refused_at_build_time(self):
        from stylometry.extract import build_documents
        from stylometry.parse import Parser
        parser = Parser()
        for text in ["", "   \n\t", "1 2 3 4", "... !!! ???"]:
            with self.subTest(text=text), tempfile.TemporaryDirectory() as tmp:
                Path(tmp, "good.txt").write_text("Good words here.", encoding="utf-8")
                Path(tmp, "bad.txt").write_text(text, encoding="utf-8")
                with self.assertRaises(ExtractError) as cm:
                    build_documents(tmp, default_cfg(), parser)
                self.assertIn("bad", str(cm.exception))

    def test_duplicate_ids_refused(self):
        docs = [make_doc("One two.", "same"), make_doc("Three four.", "same")]
        with self.assertRaises(ExtractError):
            extract(docs, default_cfg())

    def test_empty_document_list_refused(self):
        with self.assertRaises(ExtractError):
            extract([], default_cfg())

    def test_short_documents_produce_warnings(self):
        docs = make_docs({"short": "Only a few words here."})
        result = extract(docs, default_cfg(min_words=100, char_orders={2: 5}, fw_min_df=0.5, fw_n=5))
        self.assertTrue(any("below min_words" in w for w in result.warnings))


class LabelIsolationTest(unittest.TestCase):
    def test_labels_never_change_features(self):
        docs = make_docs(ODD_TEXTS)
        cfg = default_cfg(char_orders={2: 10}, fw_min_df=0.5, fw_n=10)
        plain = extract(docs, cfg).table
        labelled = extract(docs, cfg, labels={k: "A" if i % 2 else "B" for i, k in enumerate(ODD_TEXTS)}).table
        feats = [c for c in plain.columns if c != "doc_id"]
        pd.testing.assert_frame_equal(plain[feats], labelled[feats])
        self.assertIn("label", labelled.columns)
        self.assertNotIn("label", plain.columns)

    def test_swapping_labels_changes_only_the_label_column(self):
        docs = make_docs(ODD_TEXTS)
        cfg = default_cfg(char_orders={2: 10}, fw_min_df=0.5, fw_n=10)
        ids = list(ODD_TEXTS)
        a = extract(docs, cfg, labels={k: "X" for k in ids}).table
        b = extract(docs, cfg, labels={k: ("Y" if i < 3 else "Z") for i, k in enumerate(ids)}).table
        feats = [c for c in a.columns if c not in ("doc_id", "label")]
        pd.testing.assert_frame_equal(a[feats], b[feats])


class ReuseTest(unittest.TestCase):
    def test_stored_vocabulary_reproduces_features_and_is_not_refitted(self):
        cfg = default_cfg(char_orders={2: 10, 3: 20}, fw_min_df=0.5, fw_n=10)
        base_docs = make_docs({"a": "The cat sat on the mat. It was happy.",
                               "b": "The dog ran to the park, and it was fast.",
                               "c": "A bird flew over the hill in the sky."})
        first = extract(base_docs, cfg)
        meta = json.loads(json.dumps(_json_safe(first.meta)))
        again = extract(base_docs, cfg, reuse_meta=meta).table
        pd.testing.assert_frame_equal(first.table, again)

    def test_new_document_is_projected_without_changing_vocabulary(self):
        cfg = default_cfg(char_orders={2: 10}, fw_min_df=0.5, fw_n=10)
        base = make_docs({"a": "The cat sat on the mat. It was happy.",
                          "b": "The dog ran to the park, and it was fast."})
        meta = json.loads(json.dumps(_json_safe(extract(base, cfg).meta)))
        fam_before = next(f for f in meta["families"] if f["name"] == "fw")["state"]["words"]
        new = make_docs({"z": "Completely different zebras and quokkas, unseen words galore."})
        out = extract(new, cfg, reuse_meta=meta)
        fam_after = next(f for f in out.meta["families"] if f["name"] == "fw")["state"]["words"]
        self.assertEqual(fam_before, fam_after)
        self.assertEqual(len(out.table), 1)

    def test_extraction_is_deterministic(self):
        cfg = default_cfg(char_orders={2: 10}, fw_min_df=0.5, fw_n=10)
        docs = make_docs(ODD_TEXTS)
        pd.testing.assert_frame_equal(extract(docs, cfg).table, extract(docs, cfg).table)


class OutputTest(unittest.TestCase):
    def test_parquet_and_strict_json_written(self):
        cfg = default_cfg(char_orders={2: 10}, fw_min_df=0.5, fw_n=10)
        result = extract(make_docs(ODD_TEXTS), cfg, labels={k: "L" for k in ODD_TEXTS})
        with tempfile.TemporaryDirectory() as tmp:
            parquet, meta_path = write_outputs(result, tmp)
            table = pd.read_parquet(parquet)
            self.assertEqual(list(table.columns[:2]), ["doc_id", "label"])
            self.assertEqual(len(table), len(ODD_TEXTS))
            text = Path(meta_path).read_text(encoding="utf-8")
            json.loads(text, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))  # no NaN
            meta = json.loads(text)
            names = [f["name"] for f in meta["features"]]
            self.assertEqual(names, [c for c in table.columns if c not in ("doc_id", "label")])

    def test_every_feature_has_a_group_and_description(self):
        result = extract(make_docs(ODD_TEXTS), default_cfg(char_orders={2: 5}, fw_min_df=0.5, fw_n=5))
        for f in result.meta["features"]:
            self.assertTrue(f["group"] and f["description"], f)


if __name__ == "__main__":
    unittest.main()
