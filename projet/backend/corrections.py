"""Partie 4 - Enregistrement des validations et corrections faites par les conseillers.

Chaque ligne = une décision d'agent sur une réclamation : il a validé la catégorie proposée
(`is_correction = 0`) ou il l'a corrigée (`is_correction = 1`). Les lignes servent de données
étiquetées pour un futur réentraînement (voir `export_rows`) et à suivre la qualité du modèle.

Respect des données personnelles : seul le texte ANONYMISÉ est stocké (jamais le texte brut), et le
commentaire de l'agent est anonymisé lui aussi. Le fichier SQLite est ignoré par git.

Retour sur l'urgence : l'agent peut aussi indiquer si la réclamation était réellement urgente
(`final_urgent`). C'est la seule source de vérité terrain disponible pour valider les règles d'urgence.

Stockage : SQLite (bibliothèque standard), une connexion par appel, donc sûr avec les threads de FastAPI.
"""
from __future__ import annotations

import hashlib
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from backend.prediction import Prediction
from src.data_prep import anonymize_text

_SCHEMA = """
CREATE TABLE IF NOT EXISTS corrections (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at          TEXT    NOT NULL,
    text_sha256         TEXT    NOT NULL,
    text                TEXT    NOT NULL,           -- anonymisé
    predicted_category  TEXT    NOT NULL,
    confidence          REAL    NOT NULL,
    needs_human_review  INTEGER NOT NULL,
    predicted_urgent    INTEGER NOT NULL,
    urgency_score       INTEGER NOT NULL,
    final_category      TEXT    NOT NULL,
    is_correction       INTEGER NOT NULL,           -- 1 si final_category != predicted_category
    final_urgent        INTEGER,                    -- NULL si l'agent n'a pas donné d'avis
    agent_id            TEXT,
    comment             TEXT,                       -- anonymisé
    model_version       TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_corrections_hash ON corrections(text_sha256);
CREATE INDEX IF NOT EXISTS idx_corrections_created ON corrections(created_at);
"""

_COLUMNS = ("id", "created_at", "text_sha256", "text", "predicted_category", "confidence",
            "needs_human_review", "predicted_urgent", "urgency_score", "final_category",
            "is_correction", "final_urgent", "agent_id", "comment", "model_version")


class InvalidCategoryError(ValueError):
    """La catégorie finale n'appartient pas aux catégories du modèle."""


class CorrectionStore:
    def __init__(self, db_path: Path, valid_categories: list[str], model_version: str):
        self.db_path = Path(db_path)
        self.valid_categories = set(valid_categories)
        self.model_version = model_version
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as con:
            con.execute("PRAGMA journal_mode=WAL")
            con.executescript(_SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        con = sqlite3.connect(self.db_path, timeout=10)
        con.row_factory = sqlite3.Row
        try:
            with con:  # commit ou rollback
                yield con
        finally:
            con.close()

    def add(self, prediction: Prediction, final_category: str, final_urgent: bool | None = None,
            agent_id: str | None = None, comment: str | None = None) -> dict:
        """Enregistre la décision d'un agent sur une prédiction déjà calculée par le serveur."""
        if final_category not in self.valid_categories:
            raise InvalidCategoryError(
                f"Catégorie inconnue : {final_category!r}. Voir GET /categories.")
        comment_clean = anonymize_text(comment.strip())[0] if comment and comment.strip() else None
        row = {
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "text_sha256": hashlib.sha256(prediction.anonymized_text.encode("utf-8")).hexdigest(),
            "text": prediction.anonymized_text,
            "predicted_category": prediction.category,
            "confidence": prediction.confidence,
            "needs_human_review": int(prediction.needs_human_review),
            "predicted_urgent": int(prediction.urgency.urgent),
            "urgency_score": prediction.urgency.score,
            "final_category": final_category,
            "is_correction": int(final_category != prediction.category),
            "final_urgent": None if final_urgent is None else int(final_urgent),
            "agent_id": agent_id.strip() if agent_id and agent_id.strip() else None,
            "comment": comment_clean,
            "model_version": self.model_version,
        }
        names = list(row)
        with self._connect() as con:
            cur = con.execute(
                f"INSERT INTO corrections ({', '.join(names)}) VALUES ({', '.join(':' + n for n in names)})", row)
            row["id"] = cur.lastrowid
        return row

    def recent(self, limit: int = 50, offset: int = 0, only_corrections: bool = False) -> list[dict]:
        where = "WHERE is_correction = 1" if only_corrections else ""
        with self._connect() as con:
            rows = con.execute(
                f"SELECT {', '.join(_COLUMNS)} FROM corrections {where} ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset)).fetchall()
        return [dict(r) for r in rows]

    def stats(self) -> dict:
        with self._connect() as con:
            total, n_corr = con.execute(
                "SELECT COUNT(*), COALESCE(SUM(is_correction), 0) FROM corrections").fetchone()
            confusions = con.execute(
                "SELECT predicted_category, final_category, COUNT(*) AS n FROM corrections "
                "WHERE is_correction = 1 GROUP BY 1, 2 ORDER BY n DESC, 1, 2 LIMIT 10").fetchall()
            n_urg_fb, n_urg_dis = con.execute(
                "SELECT COUNT(final_urgent), COALESCE(SUM(final_urgent != predicted_urgent), 0) "
                "FROM corrections WHERE final_urgent IS NOT NULL").fetchone()
            review_total, review_corr = con.execute(
                "SELECT COUNT(*), COALESCE(SUM(is_correction), 0) FROM corrections "
                "WHERE needs_human_review = 1").fetchone()
        return {
            "total": total,
            "validations": total - n_corr,
            "corrections": n_corr,
            "correction_rate": round(n_corr / total, 4) if total else None,
            "correction_rate_low_confidence": round(review_corr / review_total, 4) if review_total else None,
            "top_confusions": [
                {"predicted": r["predicted_category"], "final": r["final_category"], "count": r["n"]}
                for r in confusions],
            "urgency_feedback": n_urg_fb,
            "urgency_disagreements": n_urg_dis,
        }

    def export_rows(self, latest_only: bool = True) -> list[dict]:
        """Lignes prêtes pour un réentraînement : `text` + `final_category` (+ métadonnées).

        `latest_only=True` ne garde, pour un même texte, que la décision la plus récente.
        """
        query = f"SELECT {', '.join(_COLUMNS)} FROM corrections"
        if latest_only:
            query += " WHERE id IN (SELECT MAX(id) FROM corrections GROUP BY text_sha256)"
        query += " ORDER BY id"
        with self._connect() as con:
            return [dict(r) for r in con.execute(query).fetchall()]

    @staticmethod
    def export_columns() -> tuple[str, ...]:
        return _COLUMNS
