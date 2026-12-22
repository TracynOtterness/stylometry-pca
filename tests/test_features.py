"""Hand-checked family tests. Each expected value is worked out from the text by hand."""

import math
import tempfile
import unittest
from pathlib import Path

from helpers import make_doc, make_docs, default_cfg
from stylometry.features import build_families
from stylometry.features.base import rate, share
from stylometry.features.char_ngrams import CharNgrams, ngram_counts
from stylometry.features.function_words import FunctionWords, read_word_list
from stylometry.features.punctuation import Punctuation, Typography
from stylometry.features.readability import syllables
from stylometry.features.richness import mattr

NAN = math.nan


def close(a, b, tol=1e-6):
    if math.isnan(b):
        return math.isnan(a)
    return abs(a - b) <= tol


class Assert(unittest.TestCase):
    def assertValues(self, got, want):
        self.assertEqual(set(got), set(want))
        for k, v in want.items():
            with self.subTest(feature=k):
                self.assertTrue(close(got[k], v), f"{k}: got {got[k]!r}, want {v!r}")


class HelpersTest(Assert):
    def test_rate_and_share_handle_zero(self):
        self.assertEqual(rate(3, 4), 750.0)
        self.assertTrue(math.isnan(rate(1, 0)))
        self.assertEqual(share(1, 4), 0.25)
        self.assertTrue(math.isnan(share(0, 0)))

    def test_ngram_counts_overlap(self):
        self.assertEqual(dict(ngram_counts("abab", 2)), {"ab": 2, "ba": 1})
        self.assertEqual(dict(ngram_counts("a", 2)), {})

    def test_mattr_hand_examples(self):
        # windows of 2 over [a, a, b]: {a}=0.5, {a,b}=1.0 -> mean 0.75
        self.assertAlmostEqual(mattr(["a", "a", "b"], 2), 0.75)
        # windows of 2 over [the, cat, and, the, dog]: all four windows have 2 types
        self.assertAlmostEqual(mattr("the cat and the dog".split(), 2), 1.0)
        # windows of 3 over [a, b, a, c]: [a,b,a]=2/3, [b,a,c]=1 -> mean 5/6
        self.assertAlmostEqual(mattr(["a", "b", "a", "c"], 3), 5 / 6)
        self.assertTrue(math.isnan(mattr(["a", "b"], 3)))
        self.assertTrue(math.isnan(mattr([], 3)))

    def test_mattr_matches_naive_recount(self):
        words = ("to be or not to be that is the question " * 20).split()
        w = 7
        naive = sum(len(set(words[i:i + w])) / w for i in range(len(words) - w + 1)) / (len(words) - w + 1)
        self.assertAlmostEqual(mattr(words, w), naive, places=12)

    def test_read_word_list_dedups_and_skips_comments(self):
        self.assertEqual(read_word_list("# note\nThe\n\nthe\nOF\n"), ["the", "of"])


class SentenceAndWordLengthTest(Assert):
    def test_sentence_stats(self):
        # sentences: "The cat sat." (3 words) and "The dog ran away!" (4 words)
        doc = make_doc("The cat sat. The dog ran away!")
        self.assertEqual(doc.sentence_word_counts, [3, 4])
        got = build_by_name("sent").transform(doc, {})
        self.assertValues(got, {
            "sent:mean": 3.5, "sent:median": 3.5, "sent:sd": math.sqrt(0.5),
            "sent:q10": 3.1, "sent:q25": 3.25, "sent:q75": 3.75, "sent:q90": 3.9,
        })

    def test_sentence_of_only_punctuation_is_dropped(self):
        doc = make_doc("Yes. ... No.")
        self.assertEqual(doc.sentence_word_counts, [1, 1])

    def test_single_sentence_has_nan_sd(self):
        got = build_by_name("sent").transform(make_doc("Just one sentence here."), {})
        self.assertTrue(math.isnan(got["sent:sd"]))
        self.assertEqual(got["sent:mean"], 4.0)

    def test_word_length_profile(self):
        # words: I (1), am (2), here (4)
        got = build_by_name("word").transform(make_doc("I am here."), {})
        self.assertAlmostEqual(got["word:len_mean"], 7 / 3)
        self.assertAlmostEqual(got["word:len_share_1"], 1 / 3)
        self.assertAlmostEqual(got["word:len_share_2"], 1 / 3)
        self.assertAlmostEqual(got["word:len_share_4"], 1 / 3)
        self.assertAlmostEqual(got["word:len_share_3"], 0.0)
        shares = [got[f"word:len_share_{k}"] for k in range(1, 13)] + [got["word:len_share_13plus"]]
        self.assertAlmostEqual(sum(shares), 1.0)


class PunctuationTest(Assert):
    def test_punctuation_rates_per_1000_words(self):
        # "one, two; three four ." has 4 words (spaCy keeps "c." as one token, so
        # avoid ending a word in a full stop); one comma, one semicolon, one full stop
        got = Punctuation().transform(make_doc("one, two; three four ."), {})
        self.assertAlmostEqual(got["punct:,"], 250.0)
        self.assertAlmostEqual(got["punct:;"], 250.0)
        self.assertAlmostEqual(got["punct:."], 250.0)
        self.assertEqual(got["punct:!"], 0.0)

    def test_typography_shares(self):
        text = 'He said "x" and \u201cy\u201d. It\'s and it\u2019s. a \u2014 b -- c \u2013 d. \u2026 and ...'
        got = Typography().transform(make_doc(text), {})
        self.assertValues(got, {
            "typo:curly_double_quote_share": 0.5,   # 2 straight, 2 curly
            "typo:curly_single_share": 0.5,         # 1 straight, 1 curly
            "typo:em_dash_share": 1 / 3,            # 1 em, 1 en, 1 double hyphen
            "typo:ellipsis_char_share": 0.5,        # 1 ellipsis char, 1 three-dot
        })

    def test_typography_nan_when_absent(self):
        got = Typography().transform(make_doc("Plain words only."), {})
        self.assertTrue(all(math.isnan(v) for v in got.values()))


class RichnessAndReadabilityTest(Assert):
    def test_hapax_ratios(self):
        # words: the cat and the dog -> N=5, types=4, hapax=cat,and,dog=3
        got = build_by_name("rich").transform(make_doc("The cat and the dog."), {"mattr_window": 500})
        self.assertAlmostEqual(got["rich:hapax_ratio"], 0.6)
        self.assertAlmostEqual(got["rich:hapax_share_types"], 0.75)
        self.assertTrue(math.isnan(got["rich:mattr"]))  # shorter than the window

    def test_flesch_hand_value(self):
        # "The cat sat.": 3 words, 1 sentence, 3 one-syllable words
        # 206.835 - 1.015*3 - 84.6*1 = 119.19
        got = build_by_name("read").transform(make_doc("The cat sat."), {})
        self.assertAlmostEqual(got["read:flesch_reading_ease"], 119.19, places=6)

    def test_syllable_counts(self):
        self.assertEqual(syllables("cat"), 1)
        self.assertEqual(syllables("the"), 1)
        self.assertEqual(syllables("beautiful"), 3)

    def test_flesch_nan_without_words(self):
        got = build_by_name("read").transform(make_doc("123 456."), {})
        self.assertTrue(math.isnan(got["read:flesch_reading_ease"]))


class CharNgramAndFunctionWordTest(Assert):
    def test_char_ngram_rates(self):
        fam = CharNgrams(2)
        docs = make_docs({"a": "abab"})
        state = fam.fit(docs, default_cfg(char_orders={2: 2}))
        self.assertEqual(state["grams"], ["ab", "ba"])
        got = fam.transform(docs[0], state)
        self.assertAlmostEqual(got["char2:ab"], 2 / 3 * 1000)
        self.assertAlmostEqual(got["char2:ba"], 1 / 3 * 1000)

    def test_char_ngrams_collapse_whitespace_and_keep_spaces(self):
        doc = make_doc("a  b\n\nc")
        self.assertEqual(doc.normalized_text, "a b c")

    def test_char_ngram_text_shorter_than_order_is_nan(self):
        fam = CharNgrams(3)
        docs = make_docs({"a": "ab"})
        state = fam.fit(docs, default_cfg(char_orders={3: 5}))
        self.assertEqual(state["grams"], [])
        self.assertEqual(fam.transform(docs[0], state), {})

    def test_pos_closed_class_selection_by_df_and_frequency(self):
        texts = {
            "d1": "The cat sat on the mat and it was happy.",
            "d2": "The dog ran to the park, and it was fast.",
            "d3": "A bird flew over the hill in the sky.",
        }
        docs = make_docs(texts)
        cfg = default_cfg(fw_min_df=0.6, fw_n=5)
        state = FunctionWords().fit(docs, cfg)
        # "the" is in every document and most frequent; "and" is in 2 of 3 (df 0.67),
        # so it survives a 0.6 floor but would not survive 0.8
        self.assertEqual(state["words"][0], "the")
        self.assertIn("and", state["words"])
        self.assertLessEqual(len(state["words"]), 5)
        self.assertNotIn("cat", state["words"])   # content noun, never closed class
        self.assertNotIn("happy", state["words"])

    def test_function_word_rate_hand_value(self):
        doc = make_doc("The cat and the dog and the bird.")  # 8 words; "the" x3, "and" x2
        state = {"source": "explicit:x", "words": ["the", "and", "of"]}
        got = FunctionWords().transform(doc, state)
        self.assertAlmostEqual(got["fw:the"], 3 / 8 * 1000)
        self.assertAlmostEqual(got["fw:and"], 2 / 8 * 1000)
        self.assertEqual(got["fw:of"], 0.0)

    def test_fw_nan_when_no_words(self):
        doc = make_doc("1 2 3")
        state = {"source": "explicit:x", "words": ["the"]}
        self.assertTrue(math.isnan(FunctionWords().transform(doc, state)["fw:the"]))


class SyntaxAndSurfaceTest(Assert):
    def test_sentence_depth(self):
        # "Dogs bark.": root "bark" depth 0; "Dogs" and "." depth 1
        doc = make_doc("Dogs bark.")
        got = build_by_name("syn").transform(doc, {})
        self.assertAlmostEqual(got["syn:depth_sent_max"], 1.0)
        self.assertAlmostEqual(got["syn:depth_token_mean"], 2 / 3)

    def test_subordinators_per_sentence(self):
        got = build_by_name("syn").transform(make_doc("I left because it rained."), {})
        self.assertAlmostEqual(got["syn:sconj_per_sent"], 1.0)

    def test_pos_unigrams_sum_to_100(self):
        doc = make_doc("The cat sat on the mat.")
        got = build_by_name("pos").transform(doc, {})
        self.assertAlmostEqual(sum(got.values()), 100.0)

    def test_contraction_clitics_exclude_possessive(self):
        # words: I, do, know, John, dog (5). "n't" is one clitic; "John's" 's is tagged POS
        got = build_by_name("ctr").transform(make_doc("I don't know John's dog."), {})
        self.assertAlmostEqual(got["ctr:per_1000_words"], 1000 / 5)

    def test_all_caps_and_digits(self):
        # "We saw NASA. It was big." -> 6 words, one all-caps word
        got = build_by_name("cap").transform(make_doc("We saw NASA. It was big."), {})
        self.assertAlmostEqual(got["cap:all_caps_per_1000_words"], 1000 / 6)
        # "I have 3 cats and 12 dogs." -> words I have cats and dogs (5); 2 number tokens
        got = build_by_name("dig").transform(make_doc("I have 3 cats and 12 dogs."), {})
        self.assertAlmostEqual(got["dig:number_tokens_per_1000_words"], 400.0)
        # digits 3, 1, 2 = 3 of 20 non-space characters
        self.assertAlmostEqual(got["dig:digit_char_share"], 3 / 20)


def build_by_name(name):
    fams = {f.name: f for f in build_families(default_cfg())}
    return fams[name]


if __name__ == "__main__":
    unittest.main()
