# Documentation de l'API (Partie 4)

API FastAPI du projet « Classification des réclamations clients ». Elle reçoit le texte d'une réclamation,
renvoie la catégorie proposée, un score de confiance et un indicateur d'urgence, et enregistre les
validations et corrections des conseillers.

Documentation interactive générée automatiquement : `http://127.0.0.1:8000/docs` (Swagger) et `/redoc`.

## Lancer l'API

```bash
cd projet
pip install -r requirements.txt
uvicorn backend.main:app --reload          # http://127.0.0.1:8000
python -m unittest tests.test_api -v       # tests de la partie 4
```

Le modèle `models/classifier_pipeline.joblib` est chargé **une seule fois au démarrage**. S'il est absent
ou illisible, l'API ne démarre pas (message explicite : lancer `python -m src.train`).

> **Version de scikit-learn.** Le modèle a été entraîné avec scikit-learn **1.8.0** (`models/model_card.json`).
> Avec une autre version, joblib émet un avertissement et les résultats ne sont pas garantis.
> `GET /health` expose `sklearn_version_mismatch` ; installer `scikit-learn==1.8.0` pour l'API.

### Variables d'environnement (toutes facultatives)

| Variable | Rôle | Défaut |
|---|---|---|
| `MODEL_PATH` | Pipeline joblib | `models/classifier_pipeline.joblib` |
| `MODEL_CARD_PATH` | Fiche du modèle | `models/model_card.json` |
| `CONFIDENCE_THRESHOLD` | Seuil de revue humaine (0 à 1) | valeur de la fiche : **0,45** |
| `CORRECTIONS_DB` | Base SQLite des corrections | `data/corrections/corrections.db` |
| `API_KEY` | Si définie, l'en-tête `X-API-Key` est exigé partout sauf sur `/health` | aucune (API ouverte) |

## Fonctionnement d'une prédiction

```
texte brut ──► anonymisation (src.data_prep.anonymize_text)
                 ├─► pipeline joblib : preprocess + TF-IDF + régression logistique ──► predict_proba
                 │       confiance = probabilité de la classe prédite ; needs_human_review si < seuil
                 └─► règles d'urgence (backend/urgency.py)
```

- Le texte est **anonymisé avant toute analyse** (e-mails, téléphones, numéros, noms avec titre...), comme à l'entraînement.
- Le texte n'est jamais renvoyé par `/predict` et jamais écrit dans les journaux.
- Un texte sans aucun mot exploitable après nettoyage (par exemple uniquement des masques `XXXX` et des chiffres) est refusé (422) plutôt que classé au hasard.

## Endpoints

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/health` | État du service et du modèle |
| GET | `/categories` | Les 9 catégories et leur description |
| POST | `/predict` | Catégorie, confiance, urgence d'une réclamation |
| POST | `/corrections` | Enregistre la validation ou la correction d'un agent |
| GET | `/corrections` | Historique (le plus récent d'abord) |
| GET | `/corrections/stats` | Taux de correction, confusions les plus fréquentes |
| GET | `/corrections/export.csv` | Export pour un futur réentraînement |

### `GET /health`

```json
{"status": "ok", "model_loaded": true, "model_version": "00cdf011781e", "model_name": "logistic_regression",
 "confidence_threshold": 0.45, "n_categories": 9, "sklearn_version": "1.8.0",
 "trained_with_sklearn": "1.8.0", "sklearn_version_mismatch": false}
```

`model_version` = 12 premiers caractères du SHA-256 du fichier joblib (identifie le modèle qui a produit une prédiction).

### `GET /categories`

Liste triée `[{"category": "Debt collection", "description": "Recouvrement de dettes : ..."}, ...]`.
Les libellés sont ceux du dataset (`docs/categories.md`) ; ce sont les seules valeurs acceptées par `/corrections`.

### `POST /predict`

Requête : `{"text": "..."}`. Le texte est « strippé » ; 10 à 50 000 caractères (sinon 422).

```json
{
  "category": "Checking or savings account",
  "confidence": 0.6272,
  "needs_human_review": false,
  "confidence_threshold": 0.45,
  "top_categories": [
    {"category": "Checking or savings account", "confidence": 0.6272},
    {"category": "Money transfer, virtual currency, or money service", "confidence": 0.1808},
    {"category": "Credit card or prepaid card", "confidence": 0.0857}
  ],
  "urgent": true,
  "urgency_score": 5,
  "urgency_threshold": 3,
  "urgency_reasons": [
    {"rule": "unauthorized_activity", "weight": 3, "match": "unauthorized transactions",
     "description": "Opération ou accès non autorisé / frauduleux"},
    {"rule": "blocked_funds", "weight": 2, "match": "account is frozen",
     "description": "Fonds ou compte bloqués"}
  ],
  "model_version": "00cdf011781e"
}
```

| Champ | Signification |
|---|---|
| `category`, `confidence` | Catégorie la plus probable et sa probabilité (`predict_proba`, **non calibrée**) |
| `needs_human_review` | `true` si `confidence < confidence_threshold` : l'agent doit trancher, ne pas auto-accepter |
| `top_categories` | Les 3 meilleures catégories, pour proposer une alternative à l'agent |
| `urgent` | `true` si `urgency_score >= urgency_threshold` |
| `urgency_reasons` | Règles déclenchées, avec l'extrait du texte, pour que l'agent vérifie |

`needs_human_review` et `urgent` sont **indépendants** : une réclamation peut être urgente et bien classée, ou ambiguë et non urgente.

Erreurs : `422` texte absent, trop court/long, ou sans mot exploitable ; `401` clé API invalide (si `API_KEY` définie).

### `POST /corrections`

Enregistre la décision d'un agent : validation (même catégorie que la proposition) ou correction.

```json
{"text": "<le même texte que pour /predict>", "final_category": "Debt collection",
 "final_urgent": false, "agent_id": "agent-3", "comment": "Client confirms third-party collector"}
```

`final_urgent`, `agent_id` et `comment` sont facultatifs. Réponse `201` :

```json
{"id": 12, "created_at": "2026-12-18T20:29:55+00:00", "predicted_category": "Debt or credit management",
 "confidence": 0.41, "final_category": "Debt collection", "is_correction": true,
 "predicted_urgent": false, "final_urgent": false, "model_version": "00cdf011781e"}
```

- **La prédiction est recalculée par le serveur** à partir du texte : l'historique ne dépend pas de ce que le client déclare.
- `is_correction` vaut `true` quand `final_category` diffère de la proposition. Les validations sont aussi enregistrées (elles donnent le taux d'acceptation).
- `final_urgent` : l'avis de l'agent sur l'urgence **réelle**. C'est la seule vérité terrain disponible pour valider un jour les règles d'urgence.
- `final_category` inconnue (par exemple « Fraud ») : `422`.
- **Données personnelles** : seul le texte anonymisé est stocké, et le commentaire est anonymisé aussi.

### `GET /corrections`

Paramètres : `limit` (1 à 500, défaut 50), `offset`, `only_corrections` (exclut les validations). Renvoie les lignes avec le texte anonymisé.

### `GET /corrections/stats`

```json
{"total": 120, "validations": 96, "corrections": 24, "correction_rate": 0.2,
 "correction_rate_low_confidence": 0.46,
 "top_confusions": [{"predicted": "Debt or credit management", "final": "Debt collection", "count": 5}],
 "urgency_feedback": 40, "urgency_disagreements": 6}
```

`correction_rate_low_confidence` : part de corrections parmi les réclamations signalées `needs_human_review`. Si ce taux n'est pas nettement
supérieur au taux global, le seuil de 0,45 ne sert à rien et doit être réexaminé.

### `GET /corrections/export.csv`

Fichier CSV (colonnes : `id, created_at, text_sha256, text, predicted_category, confidence, needs_human_review,
predicted_urgent, urgency_score, final_category, is_correction, final_urgent, agent_id, comment, model_version`).
Paramètre `latest_only` (défaut `true`) : une seule ligne par texte, la décision la plus récente.
Pour réentraîner : utiliser les colonnes `text` et `final_category`.

## Règles d'urgence (`backend/urgency.py`)

Le corpus est en anglais, les règles aussi. Chaque règle a un poids et compte **une fois** ; la réclamation est urgente si la somme atteint **3**.

| Poids | Règles |
|---|---|
| 3 (suffit seul) | usurpation d'identité · opération non autorisée ou frauduleuse · compte piraté · saisie immobilière / expulsion · reprise du véhicule · saisie sur salaire · action en justice ou arrestation · détresse financière déclarée |
| 2 (ne suffit pas seul) | fraude ou arnaque · vol · fonds ou compte bloqués · menace de poursuites · harcèlement / appels abusifs |
| 1 | demande d'urgence explicite (« urgent », « immediate attention », « asap »...) |

Exemples : « foreclosure » seul => urgent ; « fraud » seul => non urgent ; « scam » + « funds frozen » => urgent.

### Limites à connaître

- **Heuristiques non validées** : le dataset ne contient aucune étiquette « urgent / non urgent ». Les poids ont été réglés à la main en lisant des
  exemples du corpus (le mot « fraud » figure dans ~20 % des réclamations, « immediately » dans ~13 % : les marquer toutes noierait les vraies urgences).
  Sur les 16 481 réclamations d'entraînement, **21,3 %** sont marquées urgentes. Ce taux décrit le corpus, pas la production : les réclamations CFPB sont
  déjà des cas graves.
- Pas de gestion de la négation (« no indication of fraud » déclenche encore la règle fraude) ni du temps (« foreclosure five years ago »).
- Aucune mesure de précision ni de rappel n'est possible sans étiquettes. Les avis `final_urgent` des agents (`/corrections/stats`) permettront de les mesurer.
- Les catégories critiques (rappel ≥ 0,85 visé par l'étude de conception) ne sont toujours pas définies par le groupe ; l'urgence ne s'appuie donc pas dessus.

## Limites du modèle à répercuter dans l'interface

- F1 macro de test **0,759** (objectif 0,80 non atteint) ; « Debt or credit management » (rappel 0,38) et « Payday loan... » (rappel 0,70) sont les plus faibles.
- `confidence` n'est **pas calibrée** : 0,6 ne signifie pas « 60 % de chances d'avoir raison ». Le seuil 0,45 vise une exactitude ≥ 90 % sur les dossiers
  auto-acceptés, estimée sur le train hors-pli (`reports/confidence_threshold.csv`), pas sur des données de production.
- Les textes doivent être en anglais, comme le corpus d'entraînement.
