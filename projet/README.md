# Classification intelligente des réclamations clients : Groupe G2

**État :** Parties 1 (Données), 2 (Prétraitement et baselines), 3 (modèle ML) et 4 (API FastAPI) terminées.
Partie 5 (interface Streamlit) à venir.

## Installation et tests

```bash
python -m venv .venv && source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python -m unittest discover -s tests -v                # tous les tests du projet
```

## Partie 1 : Données et préparation (Membre 1)

```bash
# 1) Déposer le vrai dataset dans data/raw/ (non versionné), puis :
python -m src.data_prep --input data/raw/VOTRE_FICHIER.csv \
    --text-col "NOM_COLONNE_TEXTE" --label-col "NOM_COLONNE_CATEGORIE" \
    --source "Nom + URL du dataset" --license "Licence vérifiée"

# 2) Tests
python -m unittest tests.test_data_prep -v

# 3) Notebook d'exploration
jupyter notebook notebooks/01_data_exploration.ipynb
```

Options utiles : `--min-class-count 10` (catégories rares supprimées), `--min-chars 10`,
`--label-map map.json` (fusion explicite de libellés, ex. `{"Credit card": "Carte bancaire"}`),
`--id-col`, `--sep ";"`, `--seed 42`.

> Les sorties présentes dans `data/processed/`, `reports/` et `docs/` ont été générées sur le vrai
> échantillon CFPB (`data/raw/complaints_sample.csv`, 16 995 lignes → 16 481 propres, 9 catégories).
> Choix et limites : voir `docs/choix_de_conception.md`. `sample_synthetic_TEST_ONLY.csv` est un jeu fictif de test du code.

### Livrables de la Partie 1

| Fichier | Rôle |
|---|---|
| `src/data_prep.py` | Chargement, validation, anonymisation, nettoyage, déduplication, split |
| `src/eda.py` | Tableaux, graphiques et rapport EDA |
| `src/patch_clean.py` | Correctif d'anonymisation appliqué au fichier propre sans le brut (voir `docs/choix_de_conception.md`) |
| `notebooks/01_data_exploration.ipynb` | Exploration et nettoyage commentés |
| `data/processed/complaints_clean.csv` | Dataset propre : `complaint_id, text, category, language` |
| `data/processed/split.csv` | Split train/test stratifié 80/20 (graine 42) partagé par le groupe |
| `reports/eda_report.md` + `reports/figures/` | Rapport d'analyse exploratoire |
| `reports/cleaning_log.json` | Journal chiffré de chaque étape (lignes avant/après) |
| `reports/label_conflicts.csv` | Textes identiques avec étiquettes différentes (supprimés) |
| `docs/data_dictionary.md`, `docs/categories.md` | Dictionnaire de données et catégories |
| `tests/test_data_prep.py` | Tests unitaires |

Le texte de `complaints_clean.csv` est déjà anonymisé et nettoyé **sans** mise en minuscules ni
suppression de mots : c'est `src/preprocessing.py` (Partie 2) qui s'en charge.

## Partie 2 : Prétraitement et baselines (Membre 2)

```bash
python -m src.baseline                       # évalue les baselines sur le jeu de test commun
python -m unittest tests.test_baseline -v
jupyter notebook notebooks/02_preprocessing_baseline.ipynb
```

| Fichier | Rôle |
|---|---|
| `src/preprocessing.py` | `preprocess()` partagé entraînement + API : minuscules, jetons `[MASQUE]`/`[DATE]`… et masques « XXXX » supprimés, chiffres et ponctuation retirés, négations conservées ; variante `preprocess_with_stopwords()` (mots vides anglais, sauf négations) |
| `src/baseline.py` | Baseline majoritaire et baseline par mots-clés (cas « aucun mot-clé » et égalités traités explicitement), évaluation |
| `tests/test_baseline.py` | Tests unitaires du prétraitement et des baselines |
| `notebooks/02_preprocessing_baseline.ipynb` | Comparaison des deux prétraitements, dictionnaire de mots-clés et ses limites, analyse des résultats |
| `reports/baseline_results.csv` | Métriques globales par baseline |
| `reports/baseline_per_class.csv` | Précision, rappel et F1 par catégorie |
| `reports/baseline_confusion_*.csv` | Matrices de confusion (une par baseline) |
| `reports/baseline_confusion.png` | Matrice de confusion normalisée de la baseline mots-clés (générée par le notebook 02) |

Résultats sur le jeu de test commun (3 297 réclamations, `reports/baseline_results.csv`) :

| Baseline | Accuracy | F1 macro | Rappel macro | Rappel le plus faible |
|---|---|---|---|---|
| Majoritaire | 0.2778 | 0.0483 | 0.1111 | 0.0 (Checking or savings account) |
| Mots-clés (simple) | 0.6991 | **0.5846** | 0.5703 | 0.0 (Debt or credit management) |
| Mots-clés (sans mots vides) | 0.6849 | 0.5756 | 0.5572 | 0.0 (Debt or credit management) |

La classe majoritaire et l'ordre de départage sont appris sur le train uniquement ; le test n'a pas servi au réglage.

## Partie 3 : Machine learning et évaluation (Membre 3)

```bash
python -m src.train
python -m unittest tests.test_train -v
jupyter notebook notebooks/03_model_training.ipynb
```

| Fichier | Rôle |
|---|---|
| `src/train.py` | Grille TF-IDF + LogisticRegression / LinearSVC, validation croisée sur le train, choix, seuil, sauvegarde |
| `notebooks/03_model_training.ipynb` | Même protocole, lecture des résultats |
| `models/classifier_pipeline.joblib` | Pipeline complet : `preprocess` + TF-IDF + régression logistique |
| `models/model_card.json` | Version de scikit-learn, paramètres, seuil de confiance |
| `reports/model_evaluation.md` | Choix du modèle, comparaison aux baselines, critères d'acceptation |
| `reports/confusion_matrix.png` | Matrice de confusion du modèle retenu, sur le test |
| `reports/model_cv_results.csv`, `model_test_metrics.csv`, `model_per_class.csv` | Détail chiffré |
| `tests/test_train.py` | Choix du modèle, seuil, rechargement joblib |

Le réglage et le choix se font sur le train (validation croisée, graine 42). Le test commun n'est lu qu'ensuite. Résultat du pipeline retenu (régression logistique, unigrammes, `C=1`, `min_df=3`, `max_df=0,95`) :

| | F1 macro | Accuracy |
|---|---:|---:|
| Régression logistique (test) | 0,7589 | 0,8089 |
| LinearSVC, non retenu (test) | 0,7526 | 0,8256 |
| Baseline mots-clés | 0,5846 | 0,6991 |

L'écart avec les mots-clés est de **+0,174** (objectif +0,10 : atteint). Le F1 macro **0,759** reste sous l'objectif 0,80. Le détail et le rappel par classe sont dans `reports/model_evaluation.md`.

Score de confiance : `predict_proba`. Seuil de revue humaine, estimé sur le train hors-pli et **pas** sur le test : **0,45** (`models/model_card.json`). En dessous, la partie 4 devrait renvoyer `needs_human_review: true`.

## Partie 4 : API backend et système de décision (Membre 4)

```bash
uvicorn backend.main:app --reload            # http://127.0.0.1:8000/docs
python -m unittest tests.test_api -v
```

| Fichier | Rôle |
|---|---|
| `backend/main.py` | API FastAPI : `/health`, `/categories`, `/predict`, `/corrections`, statistiques et export CSV |
| `backend/prediction.py` | Anonymisation, prédiction et seuil de revue humaine ; charge le pipeline au démarrage |
| `backend/urgency.py` | Règles explicables de détection d'urgence |
| `backend/corrections.py` | Validations/corrections des agents stockées dans SQLite |
| `backend/schemas.py`, `backend/config.py` | Schémas d'API et configuration par variables d'environnement |
| `docs/api_endpoints.md` | Documentation des routes, règles d'urgence et limites |
| `tests/test_api.py` | Tests du backend et des routes |

Le modèle utilise scikit-learn 1.8.0. `/predict` renvoie une catégorie, un score de confiance non calibré,
un indicateur de revue humaine et une estimation heuristique de l'urgence. Les textes enregistrés dans
les corrections sont anonymisés.

## À venir

| Partie | Membre | Fichiers prévus |
|---|---|---|
| 5 : Interface (Streamlit) | 5 | `frontend/` (saisie d'une réclamation, catégorie proposée, validation ou correction par l'agent) |

À décider par le groupe : les **catégories critiques** (rappel ≥ 0,85 visé dans `docs/etude-de-conception.md`)
parmi les catégories CFPB.
