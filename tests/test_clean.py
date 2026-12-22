import unittest

from helpers import ROOT  # noqa: F401  (sets sys.path)
from stylometry.clean import clean_text


class CleanTextTest(unittest.TestCase):
    def test_keeps_plain_text_unchanged_apart_from_outer_whitespace(self):
        self.assertEqual(clean_text("  Hello there.  \n"), "Hello there.")

    def test_crlf_and_cr_become_lf(self):
        self.assertEqual(clean_text("one\r\ntwo\rthree"), "one\ntwo\nthree")

    def test_byte_order_mark_removed(self):
        self.assertEqual(clean_text("\ufeffHello"), "Hello")

    def test_unicode_is_nfc_normalised(self):
        decomposed = "cafe\u0301"  # e + combining acute
        self.assertEqual(clean_text(decomposed), "caf\u00e9")

    def test_gutenberg_licence_removed(self):
        raw = (
            "The Project Gutenberg eBook of X\n"
            "*** START OF THIS PROJECT GUTENBERG EBOOK X ***\n"
            "Real prose here.\n"
            "*** END OF THIS PROJECT GUTENBERG EBOOK X ***\n"
            "Licence text that is not the author's.\n"
        )
        self.assertEqual(clean_text(raw), "Real prose here.")

    def test_yaml_front_matter_removed(self):
        raw = "---\ntitle: Test\nauthor: Someone\n---\nBody text.\n"
        self.assertEqual(clean_text(raw), "Body text.")

    def test_front_matter_only_at_start(self):
        raw = "Body.\n---\nnot front matter\n---\nMore."
        self.assertEqual(clean_text(raw), raw.strip())

    def test_drop_first_block_removes_title_block(self):
        raw = "General Introduction\nFederalist No. 1 | Hamilton\n\nTo the People:\n\nText."
        self.assertEqual(clean_text(raw, drop_first_block=True), "To the People:\n\nText.")

    def test_drop_first_block_without_blank_line_keeps_text(self):
        self.assertEqual(clean_text("Only one block.", drop_first_block=True), "Only one block.")

    def test_editorial_notes_removed(self):
        raw = "Word [Transcriber's note: spelling as printed] more."
        self.assertEqual(clean_text(raw), "Word  more.")

    def test_footnote_markers_removed(self):
        self.assertEqual(clean_text("prostitute,[1] at the expense[23]."), "prostitute, at the expense.")

    def test_square_brackets_without_digits_kept(self):
        self.assertEqual(clean_text("He said [sic] this."), "He said [sic] this.")

    def test_em_dash_is_set_off_with_spaces(self):
        self.assertEqual(clean_text("considerations;\u2014the desire"), "considerations; \u2014 the desire")

    def test_empty_and_whitespace_only(self):
        self.assertEqual(clean_text(""), "")
        self.assertEqual(clean_text("  \n\t \n"), "")


if __name__ == "__main__":
    unittest.main()
