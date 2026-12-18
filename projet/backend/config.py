"""Partie 4 - Configuration du backend (chemins, limites, variables d'environnement).

Le backend se lance depuis le dossier `projet/` :  uvicorn backend.main:app --reload

Variables d'environnement (toutes facultatives) :
    MODEL_PATH           pipeline joblib            (défaut : models/classifier_pipeline.joblib)
    MODEL_CARD_PATH      fiche du modèle            (défaut : models/model_card.json)
    CONFIDENCE_THRESHOLD seuil de revue humaine     (défaut : valeur de la fiche du modèle, 0,45)
    CORRECTIONS_DB       base SQLite des corrections (défaut : data/corrections/corrections.db)
    API_KEY              si définie, l'en-tête X-API-Key est exigé (sauf /health)
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # dossier projet/

# `src.preprocessing` doit être importable : le pipeline joblib le référence par son nom de module.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

MIN_TEXT_CHARS = 10        # même minimum que src.data_prep (--min-chars 10)
MAX_TEXT_CHARS = 50_000    # le plus long texte du corpus fait ~37 000 caractères
MAX_COMMENT_CHARS = 1_000


@dataclass(frozen=True)
class Settings:
    model_path: Path
    model_card_path: Path
    corrections_db: Path
    confidence_threshold: float | None  # None -> lire la fiche du modèle
    api_key: str | None


def load_settings() -> Settings:
    threshold = os.getenv("CONFIDENCE_THRESHOLD")
    if threshold is not None:
        threshold_value = float(threshold)
        if not 0.0 <= threshold_value <= 1.0:
            raise ValueError("CONFIDENCE_THRESHOLD doit être compris entre 0 et 1")
    else:
        threshold_value = None
    return Settings(
        model_path=Path(os.getenv("MODEL_PATH", ROOT / "models" / "classifier_pipeline.joblib")),
        model_card_path=Path(os.getenv("MODEL_CARD_PATH", ROOT / "models" / "model_card.json")),
        corrections_db=Path(os.getenv("CORRECTIONS_DB", ROOT / "data" / "corrections" / "corrections.db")),
        confidence_threshold=threshold_value,
        api_key=os.getenv("API_KEY") or None,
    )
