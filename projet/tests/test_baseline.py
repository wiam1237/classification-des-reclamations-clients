"""Tests de la Partie 2 : python -m unittest tests.test_baseline -v"""
import unittest

from src.baseline import KEYWORDS, KeywordBaseline, MajorityBaseline, evaluate
from src.preprocessing import preprocess, preprocess_with_stopwords


class TestPreprocess(unittest.TestCase):
    def test_lowercase_placeholders_punctuation(self):
        out = preprocess("I was NOT refunded on [DATE] ! [MASQUE] Bank, $1,200.")
        self.assertEqual(out, "i was not refunded on bank")

    def test_apostrophes(self):
        self.assertEqual(preprocess("The bank didn’t pay 'quoted'"), "the bank didn't pay quoted")

    def test_negations_kept_with_stopwords(self):
        out = preprocess_with_stopwords("I have never received it and they did not help, no refund")
        for neg in ("never", "not", "no"):
            self.assertIn(neg, out.split())
        self.assertNotIn("the", out.split())
        self.assertNotIn("and", out.split())

    def test_empty_and_none(self):
        self.assertEqual(preprocess(None), "")
        self.assertEqual(preprocess(float("nan")), "")
        self.assertEqual(preprocess("[MASQUE] [DATE]"), "")

    def test_glued_cfpb_masks_removed(self):
        self.assertEqual(preprocess("called XXXXand paid XXXX2025, XXXXI said"), "called and paid i said")
        self.assertEqual(preprocess("Exxon card"), "exxon card")

    def test_idempotent(self):
        once = preprocess("My Credit-Card was charged TWICE!!")
        self.assertEqual(preprocess(once), once)


class TestBaselines(unittest.TestCase):
    def setUp(self):
        self.train_y = (["Credit card or prepaid card"] * 5 + ["Mortgage"] * 3
                        + ["Student loan"] * 2)
        self.train_x = ["x"] * len(self.train_y)

    def test_majority_uses_train_only(self):
        m = MajorityBaseline().fit(self.train_x, self.train_y)
        self.assertEqual(m.predict(["a", "b"]), ["Credit card or prepaid card"] * 2)

    def test_keyword_match(self):
        kw = {"Credit card or prepaid card": ["credit card"], "Mortgage": ["escrow", "mortgage"],
              "Student loan": ["navient"]}
        m = KeywordBaseline(kw).fit(self.train_x, self.train_y)
        self.assertEqual(m.predict_one("My MORTGAGE escrow is wrong"), ("Mortgage", "match"))

    def test_no_keyword_falls_back_to_majority(self):
        kw = {"Mortgage": ["escrow"], "Student loan": ["navient"]}
        m = KeywordBaseline(kw).fit(self.train_x, self.train_y)
        self.assertEqual(m.predict_one("nothing relevant here"),
                         ("Credit card or prepaid card", "aucun_mot_cle"))

    def test_tie_broken_by_train_frequency(self):
        kw = {"Mortgage": ["escrow"], "Student loan": ["navient"]}
        m = KeywordBaseline(kw).fit(self.train_x, self.train_y)
        self.assertEqual(m.predict_one("navient and escrow"), ("Mortgage", "egalite"))

    def test_multiword_keywords_survive_stopwords(self):
        kw = {"Mortgage": ["enrolled in"], "Student loan": ["navient"]}
        m = KeywordBaseline(kw, remove_stopwords=True).fit(self.train_x, self.train_y)
        self.assertEqual(m.predict_one("I enrolled in a plan")[0], "Mortgage")

    def test_stats_sum_to_one(self):
        kw = {"Mortgage": ["escrow"], "Student loan": ["navient"]}
        m = KeywordBaseline(kw).fit(self.train_x, self.train_y)
        m.predict(["escrow", "navient escrow", "nothing"])
        self.assertAlmostEqual(sum(m.last_stats_.values()), 1.0)

    def test_dictionary_covers_categories_once(self):
        self.assertEqual(len(KEYWORDS), 9)
        self.assertTrue(all(KEYWORDS.values()))

    def test_evaluate(self):
        labels = ["A", "B"]
        summary, per_class, cm = evaluate("t", ["A", "A", "B"], ["A", "B", "B"], labels)
        self.assertAlmostEqual(summary["accuracy"], 2 / 3)
        self.assertEqual(int(cm.values.sum()), 3)
        self.assertEqual(list(per_class["category"]), labels)


if __name__ == "__main__":
    unittest.main()
