"""Partie 4 - Schémas pydantic des requêtes et réponses de l'API."""
from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from backend.config import MAX_COMMENT_CHARS, MAX_TEXT_CHARS, MIN_TEXT_CHARS

ComplaintText = Annotated[str, StringConstraints(
    strip_whitespace=True, min_length=MIN_TEXT_CHARS, max_length=MAX_TEXT_CHARS)]


class PredictRequest(BaseModel):
    text: ComplaintText = Field(description="Texte de la réclamation (anglais, comme le corpus CFPB).")

    model_config = {"json_schema_extra": {"examples": [
        {"text": "A debt collector keeps calling my workplace and threatens to sue me over a debt I never owed."}]}}


class CategoryScore(BaseModel):
    category: str
    confidence: float


class UrgencyReasonOut(BaseModel):
    rule: str
    weight: int
    match: str = Field(description="Extrait du texte ayant déclenché la règle (pour vérification par l'agent).")
    description: str


class PredictResponse(BaseModel):
    category: str = Field(description="Catégorie la plus probable.")
    confidence: float = Field(ge=0, le=1, description="Probabilité de la catégorie (predict_proba, non calibrée).")
    needs_human_review: bool = Field(description="Vrai si confidence < confidence_threshold.")
    confidence_threshold: float
    top_categories: list[CategoryScore] = Field(description="Les 3 catégories les plus probables, la première incluse.")
    urgent: bool
    urgency_score: int
    urgency_threshold: int
    urgency_reasons: list[UrgencyReasonOut]
    model_version: str


class CorrectionRequest(BaseModel):
    text: ComplaintText = Field(description="Le même texte que celui envoyé à /predict.")
    final_category: str = Field(description="Catégorie retenue par l'agent (identique à la proposition = validation).")
    final_urgent: bool | None = Field(
        default=None, description="Avis de l'agent sur l'urgence réelle ; omis si pas d'avis.")
    agent_id: str | None = Field(default=None, max_length=64)
    comment: str | None = Field(default=None, max_length=MAX_COMMENT_CHARS)


class CorrectionResponse(BaseModel):
    id: int
    created_at: str
    predicted_category: str
    confidence: float
    final_category: str
    is_correction: bool = Field(description="Vrai si l'agent a changé la catégorie proposée.")
    predicted_urgent: bool
    final_urgent: bool | None
    model_version: str


class CorrectionRecord(CorrectionResponse):
    text: str = Field(description="Texte anonymisé.")
    text_sha256: str
    needs_human_review: bool
    urgency_score: int
    agent_id: str | None
    comment: str | None


class ConfusionCount(BaseModel):
    predicted: str
    final: str
    count: int


class CorrectionStats(BaseModel):
    total: int
    validations: int
    corrections: int
    correction_rate: float | None
    correction_rate_low_confidence: float | None = Field(
        description="Part de corrections parmi les réclamations signalées needs_human_review.")
    top_confusions: list[ConfusionCount]
    urgency_feedback: int
    urgency_disagreements: int


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_version: str
    model_name: str | None
    confidence_threshold: float
    n_categories: int
    sklearn_version: str
    trained_with_sklearn: str | None
    sklearn_version_mismatch: bool


class CategoryInfo(BaseModel):
    category: str
    description: str | None
