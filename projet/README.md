# Classification intelligente des réclamations clients : Groupe G2

Ce dépôt contient pour l'instant la **Partie 1 (Membre 1 - Données et préparation)**.

## Lancer la préparation des données

```bash
python -m venv .venv && source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements.txt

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

## Livrables de la Partie 1

| Fichier | Rôle |
|---|---|
| `src/data_prep.py` | Chargement, validation, anonymisation, nettoyage, déduplication, split |
| `src/eda.py` | Tableaux, graphiques et rapport EDA |
| `notebooks/01_data_exploration.ipynb` | Exploration et nettoyage commentés |
| `data/processed/complaints_clean.csv` | Dataset propre : `complaint_id, text, category, language` |
| `data/processed/split.csv` | Split train/test stratifié 80/20 (graine 42) partagé par le groupe |
| `reports/eda_report.md` + `reports/figures/` | Rapport d'analyse exploratoire |
| `reports/cleaning_log.json` | Journal chiffré de chaque étape (lignes avant/après) |
| `reports/label_conflicts.csv` | Textes identiques avec étiquettes différentes (supprimés) |
| `docs/data_dictionary.md`, `docs/categories.md` | Dictionnaire de données et catégories |
| `tests/test_data_prep.py` | Tests unitaires |

## Pour les membres 2 et 3
- Lire `complaints_clean.csv` et `split.csv`, puis fusionner sur `complaint_id`.
- Le texte est déjà anonymisé et nettoyé **sans** mise en minuscules ni suppression de mots :
  c'est `src/preprocessing.py` (Membre 2) qui s'en charge, une seule fois, pour l'entraînement et l'API.
