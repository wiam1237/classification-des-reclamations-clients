"""Partie 4 - API backend FastAPI : prédiction, confiance, urgence, corrections des agents.

Lancer (depuis projet/) :   uvicorn backend.main:app --reload
Documentation interactive : http://127.0.0.1:8000/docs   (détail : docs/api_endpoints.md)
"""
from __future__ import annotations

import csv
import io
import json
import logging
import secrets
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response

from backend.config import ROOT, Settings, load_settings
from backend.corrections import CorrectionStore, InvalidCategoryError
from backend.prediction import Predictor, UnusableTextError
from backend.schemas import (CategoryInfo, CategoryScore, CorrectionRecord, CorrectionRequest, CorrectionResponse,
                             CorrectionStats, HealthResponse, PredictRequest, PredictResponse, UrgencyReasonOut)

log = logging.getLogger("backend")

DESCRIPTIONS_PATH = ROOT / "data" / "category_descriptions.json"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Chargement unique au démarrage ; si le modèle manque, l'API ne démarre pas (échec explicite).
        predictor = Predictor(settings.model_path, settings.model_card_path, settings.confidence_threshold)
        app.state.predictor = predictor
        app.state.store = CorrectionStore(settings.corrections_db, predictor.labels, predictor.model_version)
        descriptions = {}
        if DESCRIPTIONS_PATH.is_file():
            descriptions = json.loads(DESCRIPTIONS_PATH.read_text(encoding="utf-8"))
        app.state.descriptions = descriptions
        log.info("Modèle %s chargé (%d catégories, seuil %.2f)", predictor.model_version,
                 len(predictor.labels), predictor.threshold)
        yield

    app = FastAPI(
        title="Classification des réclamations clients : API",
        version="1.0.0",
        description="Prédit la catégorie d'une réclamation, son score de confiance et son urgence ; "
                    "enregistre les validations et corrections des conseillers.",
        lifespan=lifespan,
    )

    def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
        if settings.api_key and not (x_api_key and secrets.compare_digest(x_api_key, settings.api_key)):
            raise HTTPException(status_code=401, detail="Clé API absente ou invalide (en-tête X-API-Key).")

    protected = [Depends(require_api_key)]

    @app.exception_handler(UnusableTextError)
    async def unusable_text_handler(_: Request, exc: UnusableTextError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    # ---------------------------------------------------------------- santé et référentiel
    @app.get("/health", response_model=HealthResponse, tags=["Service"])
    def health(request: Request) -> HealthResponse:
        p: Predictor = request.app.state.predictor
        return HealthResponse(
            status="ok", model_loaded=True, model_version=p.model_version,
            model_name=p.card.get("chosen_model"), confidence_threshold=p.threshold,
            n_categories=len(p.labels), sklearn_version=p.sklearn_version,
            trained_with_sklearn=p.trained_with_sklearn, sklearn_version_mismatch=p.sklearn_mismatch)

    @app.get("/categories", response_model=list[CategoryInfo], tags=["Service"], dependencies=protected)
    def categories(request: Request) -> list[CategoryInfo]:
        descriptions = request.app.state.descriptions
        return [CategoryInfo(category=c, description=descriptions.get(c))
                for c in sorted(request.app.state.predictor.labels)]

    # ---------------------------------------------------------------- prédiction
    @app.post("/predict", response_model=PredictResponse, tags=["Prédiction"], dependencies=protected)
    def predict(body: PredictRequest, request: Request) -> PredictResponse:
        p: Predictor = request.app.state.predictor
        result = p.analyze(body.text)
        # Journal sans le texte : uniquement des métadonnées (données personnelles).
        log.info("predict category=%r confidence=%.3f review=%s urgent=%s",
                 result.category, result.confidence, result.needs_human_review, result.urgency.urgent)
        return PredictResponse(
            category=result.category,
            confidence=result.confidence,
            needs_human_review=result.needs_human_review,
            confidence_threshold=result.confidence_threshold,
            top_categories=[CategoryScore(category=c, confidence=s) for c, s in result.top_categories],
            urgent=result.urgency.urgent,
            urgency_score=result.urgency.score,
            urgency_threshold=result.urgency.threshold,
            urgency_reasons=[UrgencyReasonOut(rule=r.rule, weight=r.weight, match=r.match,
                                              description=r.description) for r in result.urgency.reasons],
            model_version=p.model_version,
        )

    # ---------------------------------------------------------------- corrections
    @app.post("/corrections", response_model=CorrectionResponse, status_code=201,
              tags=["Corrections"], dependencies=protected)
    def add_correction(body: CorrectionRequest, request: Request) -> CorrectionResponse:
        p: Predictor = request.app.state.predictor
        # La prédiction est recalculée côté serveur : l'historique ne dépend pas de ce que le client affirme.
        prediction = p.analyze(body.text)
        try:
            row = request.app.state.store.add(
                prediction, body.final_category, body.final_urgent, body.agent_id, body.comment)
        except InvalidCategoryError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        log.info("correction id=%s %r -> %r", row["id"], row["predicted_category"], row["final_category"])
        return _to_response(row, CorrectionResponse)

    @app.get("/corrections", response_model=list[CorrectionRecord], tags=["Corrections"], dependencies=protected)
    def list_corrections(request: Request, limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0),
                         only_corrections: bool = Query(False, description="Exclure les simples validations.")):
        rows = request.app.state.store.recent(limit, offset, only_corrections)
        return [_to_response(r, CorrectionRecord) for r in rows]

    @app.get("/corrections/stats", response_model=CorrectionStats, tags=["Corrections"], dependencies=protected)
    def correction_stats(request: Request) -> dict:
        return request.app.state.store.stats()

    @app.get("/corrections/export.csv", tags=["Corrections"], dependencies=protected,
             response_class=Response, responses={200: {"content": {"text/csv": {}}}})
    def export_corrections(request: Request, latest_only: bool = Query(
            True, description="Garder une seule ligne (la plus récente) par texte.")) -> Response:
        store: CorrectionStore = request.app.state.store
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=store.export_columns())
        writer.writeheader()
        writer.writerows(store.export_rows(latest_only))
        return Response(buffer.getvalue(), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": 'attachment; filename="corrections.csv"'})

    return app


def _to_response(row: dict, model):
    data = dict(row)
    for key in ("is_correction", "predicted_urgent", "needs_human_review"):
        if key in data:
            data[key] = bool(data[key])
    if data.get("final_urgent") is not None:
        data["final_urgent"] = bool(data["final_urgent"])
    return model(**{k: v for k, v in data.items() if k in model.model_fields})


app = create_app()
