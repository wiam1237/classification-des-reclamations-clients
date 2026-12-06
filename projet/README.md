# Classification intelligente des réclamations clients : Groupe G2

**État :** Partie 1 (Données) et Partie 2 (Prétraitement et baselines) terminées.
Parties 3 (modèle ML), 4 (API FastAPI) et 5 (interface Streamlit) à venir.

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

## Pour les membres 3 et 4

- **Membre 3 (modèle)** : réutiliser la même fonction de prétraitement, par exemple
  ```python
  from sklearn.feature_extraction.text import TfidfVectorizer
  from src.preprocessing import preprocess
  TfidfVectorizer(preprocessor=preprocess)
  ```
  Charger les données avec `src.baseline.load_split()` (même split que les baselines).
  Objectif : **F1 macro ≥ 0,80** sur le jeu de test commun **et au moins +10 points** par rapport
  à la baseline à règles (0,5846, soit ≥ 0,685).
- **Membre 4 (API)** : appliquer au texte reçu `src.data_prep.anonymize_text`, puis `preprocess`,
  comme pour les données d'entraînement (sinon e-mails, numéros et noms arrivent bruts dans le modèle).

## À venir

| Partie | Membre | Fichiers prévus |
|---|---|---|
| 3 : Modèle ML (TF-IDF + LogisticRegression / LinearSVC) | 3 | `src/train.py`, `models/` (modèle `joblib`, métriques ; non versionné), `reports/model_evaluation.md`, notebook d'entraînement, tests |
| 4 : API backend (FastAPI) | 4 | `backend/` (`/health`, `/predict` → catégorie + score + indicateur d'urgence), tests de l'API |
| 5 : Interface (Streamlit) | 5 | `frontend/` (saisie d'une réclamation, catégorie proposée, validation ou correction par l'agent) |

À décider par le groupe : les **catégories critiques** (rappel ≥ 0,85 visé dans `docs/etude-de-conception.md`)
parmi les catégories CFPB.
