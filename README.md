# Classification intelligente des réclamations clients — Groupe G2

Dépôt du groupe G2 (EMSI, Intelligence Artificielle & Data Science). Il contient :

- **`projet/`** — le projet de groupe : une application qui reçoit le texte d'une réclamation client,
  prédit sa catégorie, estime la confiance, détecte l'urgence et laisse un conseiller valider ou corriger.
- **`tp/`** — les travaux pratiques du cours (TP0 à TP7), rendus individuellement par chaque membre.

## Membres du groupe

Ouiam ERREYYADI · Wiam RAOUB · Amira RMAILI  · Sanaa KASTASS  · Imane ELOUALI

## Le projet (`projet/`)

Données : CFPB Consumer Complaint Database (réclamations en anglais, 9 catégories de produits financiers,
16 481 réclamations après nettoyage). Détails, commandes et résultats : **[projet/README.md](projet/README.md)**.

| Partie | Responsabilité | État |
|---|---|---|
| 1 — Données | Collecte, exploration, nettoyage, anonymisation, split train/test | ✅ Terminée |
| 2 — NLP et baselines | Prétraitement partagé, baselines majoritaire et mots-clés | ✅ Terminée |
| 3 — Machine Learning | TF-IDF + LogisticRegression / LinearSVC, évaluation | ⏳ À venir |
| 4 — Backend | API FastAPI : prédiction, confiance, urgence, corrections | ⏳ À venir |
| 5 — Frontend | Interface Streamlit pour le conseiller | ⏳ À venir |

Résultats de référence sur le jeu de test commun (3 297 réclamations) :

| Baseline | Accuracy | F1 macro |
|---|---|---|
| Majoritaire | 0,278 | 0,048 |
| Mots-clés | 0,699 | 0,585 |

Objectif du modèle ML : F1 macro ≥ 0,80.

### Démarrage rapide

```bash
cd projet
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m src.baseline
```

## Organisation du dépôt

```
.
├── projet/          # projet de groupe (données, code, notebooks, rapports, docs)
│   ├── data/        # dataset nettoyé et split train/test (data/raw/ non versionné)
│   ├── docs/        # étude de conception, dictionnaire de données, catégories
│   ├── notebooks/   # 01 exploration, 02 prétraitement et baselines
│   ├── reports/     # rapports EDA et résultats des baselines
│   ├── src/         # data_prep, eda, make_sample, preprocessing, baseline, patch_clean
│   └── tests/       # tests unitaires
├── tp/              # travaux pratiques du cours (tp0 à TP7)
└── .github/         # intégration continue (TP7)
```

## Règles de travail

- Une branche par fonctionnalité, puis une Pull Request vers `main`.
- Ne jamais committer d'environnement virtuel, de données brutes ou de données personnelles.
- Faire `git pull origin main` avant de commencer à travailler.
