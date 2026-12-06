"""Tests de la Partie 1 : python -m unittest tests.test_data_prep -v"""
import unittest

import pandas as pd

from src.data_prep import (anonymize_text, clean_text, detect_language, make_split,
                           normalize_labels, prepare)


class TestAnonymize(unittest.TestCase):
    def test_email_url(self):
        t, c = anonymize_text("Écrivez à jean.dupont@mail.com ou voir https://banque.ma/x")
        self.assertNotIn("@", t)
        self.assertIn("[EMAIL]", t)
        self.assertIn("[URL]", t)

    def test_phone_moroccan_formats(self):
        for num in ["+212 6 12 34 56 78", "06 12 34 56 78", "0612345678", "00212612345678"]:
            t, _ = anonymize_text(f"Appelez-moi au {num} svp")
            self.assertIn("[TELEPHONE]", t, num)

    def test_card_and_account(self):
        t, _ = anonymize_text("Carte 4111 1111 1111 1111 débitée")
        self.assertIn("[CARTE]", t)
        t, _ = anonymize_text("RIB 123456789012345678901234")
        self.assertIn("[COMPTE]", t)
        t, _ = anonymize_text("IBAN FR76 3000 6000 0112 3456 7890 189")
        self.assertIn("[IBAN]", t)

    def test_amounts_and_dates_kept(self):
        t, _ = anonymize_text("Prélevé 1 250 DH le 12/03/2024 et 45,50 euros")
        self.assertIn("1 250 DH", t)
        self.assertIn("12/03/2024", t)

    def test_names_after_title(self):
        t, _ = anonymize_text("Bonjour Madame Alami, je suis Monsieur Karim Benani.")
        self.assertNotIn("Alami", t)
        self.assertNotIn("Benani", t)
        t, _ = anonymize_text("Madame, Monsieur, je vous écris")
        self.assertNotIn("[NOM]", t)

    def test_cfpb_masks(self):
        t, _ = anonymize_text("On XX/XX/2019 XXXX called XXXX")
        self.assertIn("[DATE]", t)
        self.assertNotIn("XXXX", t)

    def test_names_after_english_title_with_dot(self):
        t, _ = anonymize_text("I spoke to Mr. Smith and Mrs. Jones")
        self.assertNotIn("Smith", t)
        self.assertNotIn("Jones", t)

    def test_mr_cooper_company_kept(self):
        t, _ = anonymize_text("My loan with Mr. Cooper")
        self.assertIn("Cooper", t)

    def test_glued_cfpb_masks(self):
        t, counts = anonymize_text("paid XXXXand XXXX2025")
        self.assertNotIn("XX", t)
        self.assertEqual(counts.get("[MASQUE]"), 2)


class TestClean(unittest.TestCase):
    def test_negations_and_case_kept(self):
        t = clean_text("  Je   n'ai   JAMAIS  reçu\n\tma carte, aucun   retour &amp; pas de réponse ")
        self.assertEqual(t, "Je n'ai JAMAIS reçu ma carte, aucun retour & pas de réponse")

    def test_label_case_variants_merged(self):
        s = pd.Series(["Facturation", "facturation", " Facturation ", "Livraison", None])
        out, changes = normalize_labels(s)
        self.assertEqual(out.dropna().nunique(), 2)
        self.assertTrue(changes)


class TestLanguage(unittest.TestCase):
    def test_detect(self):
        self.assertEqual(detect_language("Je n'ai pas reçu mon colis et je suis très déçu"), "fr")
        self.assertEqual(detect_language("I have not received the money from my account"), "en")
        self.assertEqual(detect_language("wach kayn mochkil f lflous dyal compte"), "darija_latin")


class TestPrepare(unittest.TestCase):
    def setUp(self):
        rows = []
        for i in range(30):
            rows.append(("Facturation", f"Je conteste le prélèvement numéro {i} sur mon compte"))
            rows.append(("Livraison", f"Mon colis {i} n'est jamais arrivé à la maison"))
        rows += [
            ("facturation", "Je conteste le prélèvement numéro 0 sur mon compte"),   # doublon (casse)
            ("Facturation", "Je conteste le prélèvement numéro 1 sur mon compte"),   # doublon exact
            ("Livraison", "Texte ambigu présent deux fois dans le jeu"),
            ("Facturation", "Texte ambigu présent deux fois dans le jeu"),           # conflit
            ("Facturation", None),                                                   # texte manquant
            (None, "Réclamation sans étiquette du tout ici"),                        # étiquette manquante
            ("Facturation", "court"),                                                # trop court
            ("Rare", "Une catégorie qui n'a presque aucune réclamation"),            # rare
        ]
        self.raw = pd.DataFrame(rows, columns=["Category", "complaint_text"])

    def test_pipeline(self):
        df, log, conflicts = prepare(self.raw, "complaint_text", "Category", min_class_count=10)
        self.assertEqual(log["rows_raw"], len(self.raw))
        self.assertEqual(log["rows_clean"], 60)
        self.assertEqual(set(df["category"]), {"Facturation", "Livraison"})
        self.assertEqual(len(conflicts), 2)
        self.assertEqual(log["dropped"]["doublon_exact"], 2)
        self.assertEqual(log["dropped"]["texte_manquant_ou_vide"], 1)
        self.assertEqual(log["dropped"]["etiquette_manquante"], 1)
        self.assertFalse(df["text"].isna().any())
        self.assertTrue(df["complaint_id"].is_unique)
        self.assertTrue(df["text"].str.contains("jamais").any())  # négation conservée

    def test_split_stratified_reproducible(self):
        df, _, _ = prepare(self.raw, "complaint_text", "Category")
        s1, s2 = make_split(df, seed=42), make_split(df, seed=42)
        pd.testing.assert_frame_equal(s1, s2)
        merged = df.merge(s1, on="complaint_id")
        test_share = merged[merged.split == "test"]["category"].value_counts(normalize=True)
        self.assertAlmostEqual(test_share["Facturation"], 0.5, delta=0.1)
        self.assertEqual(len(s1), len(df))


if __name__ == "__main__":
    unittest.main()
