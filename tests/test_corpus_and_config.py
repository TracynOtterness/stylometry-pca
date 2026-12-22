import tempfile
import unittest
from pathlib import Path

from helpers import ROOT  # noqa: F401
from stylometry.config import ExtractConfig
from stylometry.corpus import CorpusError, load_corpus, load_labels


class CorpusTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_reads_txt_files_sorted_by_id_and_ignores_others(self):
        (self.dir / "b.txt").write_text("second", encoding="utf-8")
        (self.dir / "a.txt").write_text("first", encoding="utf-8")
        (self.dir / "notes.md").write_text("ignored", encoding="utf-8")
        docs = load_corpus(self.dir)
        self.assertEqual([d.doc_id for d in docs], ["a", "b"])
        self.assertEqual(docs[0].raw_text, "first")

    def test_strips_utf8_bom_from_file(self):
        (self.dir / "a.txt").write_bytes("\ufeffhi".encode("utf-8"))
        self.assertEqual(load_corpus(self.dir)[0].raw_text, "hi")

    def test_missing_folder_is_an_error(self):
        with self.assertRaises(CorpusError):
            load_corpus(self.dir / "nope")

    def test_empty_folder_is_an_error(self):
        with self.assertRaises(CorpusError):
            load_corpus(self.dir)

    def test_labels_fill_missing_rows_with_empty_string(self):
        (self.dir / "a.csv").write_text("doc_id,label\na,Hamilton\n", encoding="utf-8")
        labels = load_labels(self.dir / "a.csv", ["a", "b"])
        self.assertEqual(labels, {"a": "Hamilton", "b": ""})

    def test_label_for_unknown_document_is_an_error(self):
        (self.dir / "l.csv").write_text("doc_id,label\nzzz,X\n", encoding="utf-8")
        with self.assertRaises(CorpusError):
            load_labels(self.dir / "l.csv", ["a"])

    def test_duplicate_label_row_is_an_error(self):
        (self.dir / "l.csv").write_text("doc_id,label\na,X\na,Y\n", encoding="utf-8")
        with self.assertRaises(CorpusError):
            load_labels(self.dir / "l.csv", ["a"])

    def test_label_file_needs_columns(self):
        (self.dir / "l.csv").write_text("id,name\na,X\n", encoding="utf-8")
        with self.assertRaises(CorpusError):
            load_labels(self.dir / "l.csv", ["a"])


class ConfigTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "cfg.toml"

    def tearDown(self):
        self.tmp.cleanup()

    def test_defaults_match_the_decided_values(self):
        cfg = ExtractConfig()
        self.assertEqual(cfg.fw_source, "pos-closed-class")
        self.assertEqual(cfg.fw_min_df, 0.8)
        self.assertEqual(cfg.fw_n, 150)
        self.assertEqual(cfg.char_orders, {2: 50, 3: 300})
        self.assertEqual(cfg.mattr_window, 500)

    def test_toml_overrides_and_char_orders_parse(self):
        self.path.write_text('fw_n = 100\n[char_orders]\n"3" = 20\n', encoding="utf-8")
        cfg = ExtractConfig.from_toml(self.path)
        self.assertEqual(cfg.fw_n, 100)
        self.assertEqual(cfg.char_orders, {3: 20})

    def test_unknown_key_is_rejected(self):
        self.path.write_text("fw_nn = 1\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            ExtractConfig.from_toml(self.path)

    def test_bad_values_are_rejected(self):
        for kwargs in ({"fw_min_df": 0.0}, {"fw_min_df": 1.5}, {"fw_n": 0}, {"fw_n": 301},
                       {"mattr_window": 0}, {"char_orders": {2: 0}}, {"pos_bigram_top_k": 0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                ExtractConfig(**kwargs)

    def test_to_dict_is_json_friendly(self):
        d = ExtractConfig().to_dict()
        self.assertEqual(d["char_orders"], {"2": 50, "3": 300})


if __name__ == "__main__":
    unittest.main()
