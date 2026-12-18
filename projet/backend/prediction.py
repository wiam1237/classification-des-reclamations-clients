"""Partie 4 - Prédiction : anonymisation, modèle ML, seuil de confiance, urgence.

Enchaînement pour un texte reçu (voir README, « Pour le membre 4 ») :

    texte brut ──► src.data_prep.anonymize_text ──► pipeline joblib (preprocess + TF-IDF + régression
                                                    logistique : ne PAS re-vectoriser) ──► predict_proba
                                                └─► backend.urgency.detect_urgency

- Le pipeline est chargé UNE fois (au démarrage de l'API), pas à chaque requête.
- Score de confiance = probabilité de la classe prédite (`predict_proba`, non calibrée).
- `needs_human_review` vaut vrai si ce score est < seuil (0,45, estimé sur le train hors-pli : `model_card.json`).
- Le texte est anonymisé AVANT toute analyse, comme à l'entraînement : les données personnelles ne
  sont ni traitées par le modèle ni conservées (voir corrections.py).
"""
from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass, field
from pathlib import Path

import joblib

from backend import config  # noqa: F401  (garantit sys.path avant les imports src.*)
from backend.urgency import UrgencyResult, detect_urgency
from src.data_prep import anonymize_text
from src.preprocessing import preprocess

log = logging.getLogger(__name__)

TOP_K = 3


class UnusableTextError(ValueError):
    """Le texte ne contient aucun mot exploitable une fois anonymisé et nettoyé."""


@dataclass
class Prediction:
    category: str
    confidence: float
    needs_human_review: bool
    confidence_threshold: float
    top_categories: list[tuple[str, float]]
    urgency: UrgencyResult
    anonymized_text: str = field(repr=False)  # usage interne (corrections) : jamais renvoyé par /predict


class Predictor:
    def __init__(self, model_path: Path, model_card_path: Path | None = None,
                 confidence_threshold: float | None = None):
        model_path = Path(model_path)
        if not model_path.is_file():
            raise FileNotFoundError(
                f"Modèle introuvable : {model_path}. Lancer `python -m src.train` depuis projet/.")
        self.pipeline = joblib.load(model_path)
        if not hasattr(self.pipeline, "predict_proba"):
            raise TypeError("Le modèle chargé ne fournit pas predict_proba : pas de score de confiance.")
        self.labels: list[str] = [str(c) for c in self.pipeline.classes_]
        self.model_version = hashlib.sha256(model_path.read_bytes()).hexdigest()[:12]

        self.card: dict = {}
        if model_card_path and Path(model_card_path).is_file():
            self.card = json.loads(Path(model_card_path).read_text(encoding="utf-8"))

        if confidence_threshold is not None:
            self.threshold = float(confidence_threshold)
        elif "confidence_threshold" in self.card:
            self.threshold = float(self.card["confidence_threshold"])
        else:
            raise ValueError("Aucun seuil de confiance : fiche du modèle absente et CONFIDENCE_THRESHOLD non défini.")

        card_labels = self.card.get("labels")
        if card_labels and sorted(card_labels) != sorted(self.labels):
            log.warning("Les catégories de model_card.json ne correspondent pas à celles du pipeline.")

        import sklearn
        self.sklearn_version = sklearn.__version__
        self.trained_with_sklearn = self.card.get("sklearn_version")
        self.sklearn_mismatch = bool(self.trained_with_sklearn) and self.trained_with_sklearn != self.sklearn_version
        if self.sklearn_mismatch:
            log.warning("Modèle entraîné avec scikit-learn %s, version installée %s : résultats non garantis. "
                        "Installer scikit-learn==%s.", self.trained_with_sklearn, self.sklearn_version,
                        self.trained_with_sklearn)

    def analyze(self, text: str) -> Prediction:
        anonymized, _counts = anonymize_text(text.strip())
        if not preprocess(anonymized).split():
            raise UnusableTextError(
                "Le texte ne contient aucun mot exploitable après anonymisation et nettoyage.")

        proba = self.pipeline.predict_proba([anonymized])[0]
        ranked = sorted(zip(self.labels, (float(p) for p in proba)), key=lambda x: -x[1])
        category, confidence = ranked[0]
        return Prediction(
            category=category,
            confidence=round(confidence, 4),
            needs_human_review=confidence < self.threshold,
            confidence_threshold=self.threshold,
            top_categories=[(c, round(p, 4)) for c, p in ranked[:TOP_K]],
            urgency=detect_urgency(anonymized),
            anonymized_text=anonymized,
        )
