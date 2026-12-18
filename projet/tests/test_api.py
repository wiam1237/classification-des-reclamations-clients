"""Tests de la Partie 4 : python -m unittest tests.test_api -v

Nécessite `models/classifier_pipeline.joblib` (produit par `python -m src.train`) et, pour
l'API, `fastapi` + `httpx` (requirements.txt). Les corrections vont dans une base SQLite temporaire.
"""
import csv
import io
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from backend.config import ROOT, load_settings
from backend.corrections import CorrectionStore, InvalidCategoryError
from backend.main import create_app
from backend.prediction import Predictor, UnusableTextError
from backend.urgency import detect_urgency

DEBT_TEXT = ("A debt collector keeps calling my workplace and threatens to sue me over a debt "
             "I never owed. I asked for written validation and received nothing.")
URGENT_TEXT = ("My bank froze my account after someone made unauthorized transactions. "
               "I am locked out and cannot pay my rent.")


class TestUrgency(unittest.TestCase):
    def test_strong_signal_alone_is_urgent(self):
        r = detect_urgency("The bank started foreclosure proceedings on my house.")
        self.assertTrue(r.urgent)
        self.assertEqual(r.reasons[0].rule, "foreclosure_eviction")

    def test_medium_signal_alone_is_not_urgent(self):
        r = detect_urgency("I think this charge on my statement is a fraud, please check it.")
        self.assertFalse(r.urgent)
        self.assertEqual(r.score, 2)

    def test_medium_signals_add_up(self):
        r = detect_urgency("The scam emptied my account and now my funds are frozen.")
        self.assertTrue(r.urgent)
        self.assertEqual({x.rule for x in r.reasons}, {"fraud_scam", "blocked_funds"})

    def test_fraud_department_is_not_a_fraud_signal(self):
        self.assertEqual(detect_urgency("I called the fraud department of my bank.").score, 0)

    def test_narrative_immediately_is_not_urgency(self):
        self.assertEqual(detect_urgency("I immediately signed up for automatic payments.").score, 0)

    def test_explicit_request_for_immediate_attention(self):
        r = detect_urgency("This is urgent, I need immediate attention.")
        self.assertEqual([x.rule for x in r.reasons], ["explicit_urgency"])

    def test_typographic_apostrophe(self):
        self.assertTrue(detect_urgency("I can’t afford my rent and I am being evicted.").urgent)

    def test_each_rule_counts_once(self):
        self.assertEqual(detect_urgency("foreclosure foreclosure foreclosure").score, 3)

    def test_empty_text_and_custom_threshold(self):
        self.assertFalse(detect_urgency("").urgent)
        self.assertTrue(detect_urgency("this is a scam", threshold=2).urgent)

    def test_reason_contains_extract(self):
        r = detect_urgency("They threatened to take me to court over this.")
        self.assertTrue(any(x.rule == "legal_threat" and "threatened" in x.match for x in r.reasons))


class TestPredictor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s = load_settings()
        cls.predictor = Predictor(s.model_path, s.model_card_path)

    def test_labels_match_model_card(self):
        self.assertEqual(sorted(self.predictor.labels), sorted(self.predictor.card["labels"]))

    def test_threshold_comes_from_model_card(self):
        self.assertEqual(self.predictor.threshold, self.predictor.card["confidence_threshold"])

    def test_prediction_shape(self):
        p = self.predictor.analyze(DEBT_TEXT)
        self.assertIn(p.category, self.predictor.labels)
        self.assertEqual(p.category, p.top_categories[0][0])
        self.assertEqual(len(p.top_categories), 3)
        self.assertTrue(0.0 < p.confidence <= 1.0)
        scores = [s for _, s in p.top_categories]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_obvious_debt_collection_is_found(self):
        p = self.predictor.analyze(DEBT_TEXT)
        self.assertEqual(p.category, "Debt collection")

    def test_threshold_controls_human_review(self):
        s = load_settings()
        always = Predictor(s.model_path, s.model_card_path, confidence_threshold=1.01)
        never = Predictor(s.model_path, s.model_card_path, confidence_threshold=0.0)
        self.assertTrue(always.analyze(DEBT_TEXT).needs_human_review)
        self.assertFalse(never.analyze(DEBT_TEXT).needs_human_review)

    def test_text_is_anonymized_before_analysis(self):
        p = self.predictor.analyze(DEBT_TEXT + " Contact me at jane.doe@example.com")
        self.assertNotIn("jane.doe@example.com", p.anonymized_text)
        self.assertIn("[EMAIL]", p.anonymized_text)

    def test_text_without_usable_words_is_rejected(self):
        with self.assertRaises(UnusableTextError):
            self.predictor.analyze("XXXX XXXX 12/34/5678 [MASQUE] 1234 !!!")

    def test_missing_model_fails_loudly(self):
        with self.assertRaises(FileNotFoundError):
            Predictor(Path("does/not/exist.joblib"))


class TestCorrectionStore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s = load_settings()
        cls.predictor = Predictor(s.model_path, s.model_card_path)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = CorrectionStore(Path(self.tmp.name) / "c.db", self.predictor.labels, "vtest")

    def test_validation_vs_correction(self):
        pred = self.predictor.analyze(DEBT_TEXT)
        ok = self.store.add(pred, pred.category)
        other = next(c for c in self.predictor.labels if c != pred.category)
        ko = self.store.add(pred, other, final_urgent=True, agent_id=" agent-7 ")
        self.assertEqual((ok["is_correction"], ko["is_correction"]), (0, 1))
        self.assertEqual(ko["agent_id"], "agent-7")
        self.assertEqual(ko["final_urgent"], 1)

    def test_unknown_category_is_refused(self):
        with self.assertRaises(InvalidCategoryError):
            self.store.add(self.predictor.analyze(DEBT_TEXT), "Fraud")
        self.assertEqual(self.store.stats()["total"], 0)

    def test_comment_is_anonymized(self):
        pred = self.predictor.analyze(DEBT_TEXT)
        row = self.store.add(pred, pred.category, comment="Client said to mail bob@example.org")
        self.assertNotIn("bob@example.org", row["comment"])

    def test_export_keeps_latest_decision_per_text(self):
        pred = self.predictor.analyze(DEBT_TEXT)
        other = next(c for c in self.predictor.labels if c != pred.category)
        self.store.add(pred, pred.category)
        self.store.add(pred, other)
        rows = self.store.export_rows(latest_only=True)
        self.assertEqual([r["final_category"] for r in rows], [other])
        self.assertEqual(len(self.store.export_rows(latest_only=False)), 2)

    def test_stats(self):
        pred = self.predictor.analyze(DEBT_TEXT)
        other = next(c for c in self.predictor.labels if c != pred.category)
        self.store.add(pred, pred.category)
        self.store.add(pred, other, final_urgent=not pred.urgency.urgent)
        st = self.store.stats()
        self.assertEqual((st["total"], st["validations"], st["corrections"]), (2, 1, 1))
        self.assertEqual(st["correction_rate"], 0.5)
        self.assertEqual(st["top_confusions"][0]["final"], other)
        self.assertEqual((st["urgency_feedback"], st["urgency_disagreements"]), (1, 1))

    def test_empty_store_stats(self):
        st = self.store.stats()
        self.assertEqual(st["total"], 0)
        self.assertIsNone(st["correction_rate"])


class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        settings = replace(load_settings(), corrections_db=Path(cls.tmp.name) / "corrections.db", api_key=None)
        cls.client = TestClient(create_app(settings))
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        cls.tmp.cleanup()

    def test_health(self):
        r = self.client.get("/health")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertTrue(body["model_loaded"])
        self.assertEqual(body["n_categories"], 9)
        self.assertEqual(body["confidence_threshold"], 0.45)

    def test_categories_have_descriptions(self):
        body = self.client.get("/categories").json()
        self.assertEqual(len(body), 9)
        self.assertTrue(all(c["description"] for c in body))

    def test_predict_returns_category_confidence_urgency(self):
        r = self.client.post("/predict", json={"text": DEBT_TEXT})
        self.assertEqual(r.status_code, 200)
        b = r.json()
        for key in ("category", "confidence", "needs_human_review", "confidence_threshold", "top_categories",
                    "urgent", "urgency_score", "urgency_reasons", "model_version"):
            self.assertIn(key, b)
        self.assertEqual(b["category"], "Debt collection")
        self.assertEqual(b["needs_human_review"], b["confidence"] < b["confidence_threshold"])
        self.assertNotIn("text", b)  # le texte (même anonymisé) n'est pas renvoyé

    def test_predict_flags_urgent_text_with_reasons(self):
        b = self.client.post("/predict", json={"text": URGENT_TEXT}).json()
        self.assertTrue(b["urgent"])
        self.assertGreaterEqual(b["urgency_score"], b["urgency_threshold"])
        self.assertTrue(b["urgency_reasons"])

    def test_predict_validation_errors(self):
        self.assertEqual(self.client.post("/predict", json={}).status_code, 422)
        self.assertEqual(self.client.post("/predict", json={"text": "short"}).status_code, 422)
        self.assertEqual(self.client.post("/predict", json={"text": "   " * 20}).status_code, 422)
        self.assertEqual(self.client.post("/predict", json={"text": "a" * 50_001}).status_code, 422)
        r = self.client.post("/predict", json={"text": "XXXX XXXX [MASQUE] 12345678 !!!!"})
        self.assertEqual(r.status_code, 422)
        self.assertIn("exploitable", r.json()["detail"])

    def test_correction_flow(self):
        pred = self.client.post("/predict", json={"text": DEBT_TEXT}).json()
        other = next(c["category"] for c in self.client.get("/categories").json() if c["category"] != pred["category"])

        r = self.client.post("/corrections", json={"text": DEBT_TEXT, "final_category": pred["category"]})
        self.assertEqual(r.status_code, 201)
        self.assertFalse(r.json()["is_correction"])

        r = self.client.post("/corrections", json={
            "text": DEBT_TEXT + " Reach me at me@example.com", "final_category": other,
            "final_urgent": True, "agent_id": "agent-1", "comment": "Wrong team"})
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.json()["is_correction"])
        self.assertEqual(r.json()["predicted_category"], pred["category"])  # recalculé côté serveur

        rows = self.client.get("/corrections", params={"only_corrections": True}).json()
        self.assertEqual(len(rows), 1)
        self.assertNotIn("me@example.com", rows[0]["text"])

        stats = self.client.get("/corrections/stats").json()
        self.assertEqual((stats["total"], stats["corrections"]), (2, 1))

        export = self.client.get("/corrections/export.csv", params={"latest_only": False})
        self.assertEqual(export.status_code, 200)
        self.assertTrue(export.headers["content-type"].startswith("text/csv"))
        parsed = list(csv.DictReader(io.StringIO(export.text)))
        self.assertEqual(len(parsed), 2)
        self.assertIn("final_category", parsed[0])

    def test_correction_with_unknown_category(self):
        r = self.client.post("/corrections", json={"text": DEBT_TEXT, "final_category": "Fraud"})
        self.assertEqual(r.status_code, 422)

    def test_pagination_limits(self):
        self.assertEqual(self.client.get("/corrections", params={"limit": 0}).status_code, 422)
        self.assertEqual(self.client.get("/corrections", params={"limit": 501}).status_code, 422)


class TestApiKey(unittest.TestCase):
    def test_api_key_required_when_configured(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings = replace(load_settings(), corrections_db=Path(tmp) / "c.db", api_key="secret")
            with TestClient(create_app(settings)) as client:
                self.assertEqual(client.get("/health").status_code, 200)  # sonde toujours accessible
                self.assertEqual(client.post("/predict", json={"text": DEBT_TEXT}).status_code, 401)
                self.assertEqual(client.post("/predict", json={"text": DEBT_TEXT},
                                             headers={"X-API-Key": "wrong"}).status_code, 401)
                ok = client.post("/predict", json={"text": DEBT_TEXT}, headers={"X-API-Key": "secret"})
                self.assertEqual(ok.status_code, 200)
                self.assertEqual(client.get("/corrections/stats").status_code, 401)


if __name__ == "__main__":
    unittest.main()
