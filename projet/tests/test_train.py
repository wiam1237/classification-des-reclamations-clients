"""Tests de la Partie 3 : python -m unittest tests.test_train -v

Le test de rechargement lit models/classifier_pipeline.joblib produit par
`python -m src.train`. Il ne réentraîne pas la grille.
"""
import unittest

import joblib
import numpy as np

from src.preprocessing import preprocess
from src.train import (ROOT, THRESHOLD_MIN_ACCURACY, THRESHOLD_MIN_COVERAGE,
                       build_pipeline, choose_model, select_threshold, threshold_table)


class TestChooseModel(unittest.TestCase):
    def test_logistic_when_scores_are_close(self):
        name, reason = choose_model({"logistic_regression": 0.84, "linear_svc": 0.845})
        self.assertEqual(name, "logistic_regression")
        self.assertIn("predict_proba", reason)

    def test_svc_when_clearly_better(self):
        name, reason = choose_model({"logistic_regression": 0.80, "linear_svc": 0.82})
        self.assertEqual(name, "linear_svc")
        self.assertIn("CalibratedClassifierCV", reason)

    def test_logistic_when_it_wins(self):
        name, _ = choose_model({"logistic_regression": 0.90, "linear_svc": 0.85})
        self.assertEqual(name, "logistic_regression")


class TestThreshold(unittest.TestCase):
    def test_lowest_threshold_that_keeps_accuracy(self):
        # Confiance élevée et juste sur les 6 premiers, faible et fausse sur les 4 derniers.
        classes = np.array(["a", "b"])
        proba = np.array(
            [[0.95, 0.05]] * 6 + [[0.55, 0.45]] * 4
        )
        y = ["a"] * 6 + ["b"] * 4
        table = threshold_table(y, proba, classes)
        chosen = select_threshold(table)
        self.assertGreaterEqual(chosen["accuracy_accepted"], THRESHOLD_MIN_ACCURACY)
        self.assertGreaterEqual(chosen["coverage"], THRESHOLD_MIN_COVERAGE)
        # 0,40 accepterait aussi les 4 erreurs (exactitude 0,60) : il doit être écarté.
        self.assertGreater(chosen["threshold"], 0.40)
        self.assertTrue(chosen["rule_met"])


class TestPipeline(unittest.TestCase):
    def test_shared_preprocessor_is_inside_the_vectorizer(self):
        pipe = build_pipeline("logistic_regression")
        self.assertIs(pipe.named_steps["tfidf"].preprocessor, preprocess)
        self.assertIsNone(pipe.named_steps["tfidf"].token_pattern)

    def test_svc_has_no_proba_until_calibration(self):
        svc = build_pipeline("linear_svc").named_steps["clf"]
        self.assertFalse(hasattr(svc, "predict_proba"))


class TestSavedModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "models" / "classifier_pipeline.joblib"
        if not path.exists():
            raise unittest.SkipTest("Lancer python -m src.train avant ce test")
        cls.pipe = joblib.load(path)

    def test_reload_predicts_a_known_category_with_a_probability(self):
        text = ["The escrow payment on my mortgage increased and the servicer will not explain it"]
        pred = self.pipe.predict(text)
        self.assertEqual(len(pred), 1)
        self.assertIn(pred[0], list(self.pipe.classes_))
        proba = self.pipe.predict_proba(text)
        self.assertEqual(proba.shape, (1, len(self.pipe.classes_)))
        self.assertAlmostEqual(float(proba.sum()), 1.0, places=5)
        self.assertGreaterEqual(float(proba.max()), float(proba.min()))

    def test_empty_text_does_not_crash(self):
        pred = self.pipe.predict(["", "[MASQUE] [DATE]"])
        self.assertEqual(len(pred), 2)
