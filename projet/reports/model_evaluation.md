# Évaluation du modèle (Partie 3)

Classification des réclamations CFPB (9 catégories). Split commun `data/processed/split.csv`, stratifié 80/20, graine **42** (13184 train / 3297 test). Le test n'a servi ni au choix des hyperparamètres ni au choix du modèle ni au seuil de confiance.

scikit-learn **1.8.0**. Prétraitement : `src.preprocessing.preprocess` (sans suppression des mots vides), appliqué une seule fois par le `TfidfVectorizer` du pipeline.

## Protocole

- Grille, pour chaque modèle : n-grammes [(1, 1), (1, 2)], min_df [3, 5], max_df [0.9, 0.95], C [0.5, 1.0, 4.0].
- 3 plis stratifiés (`StratifiedKFold`, graine 42), score F1 macro.
- `class_weight='balanced'` fixé à cause du déséquilibre (rapport EDA : 31,8:1).
- `sublinear_tf=True` fixé. Mots vides conservés (résultat de la partie 2, et IDF).

## Choix du modèle

Régression logistique retenue : F1 macro CV 0.7384, LinearSVC 0.7396. L'écart est inférieur à 0.01, et predict_proba fournit un score de confiance sans calibration supplémentaire.

| Modèle | F1 macro (CV, train) | F1 macro (test) | Accuracy (test) | Temps d'entraînement final |
|---|---:|---:|---:|---:|
| logistic_regression **retenu** | 0,7384 | 0,7589 | 0,8089 | 3.6 s |
| linear_svc | 0,7396 | 0,7526 | 0,8256 | 4.4 s |

Paramètres du modèle retenu : `{"C": 1.0, "max_df": 0.95, "min_df": 3, "ngram_range": [1, 1]}`.

Les deux finalistes sont mesurés une fois sur le test pour ce tableau. Cette mesure ne modifie pas le choix, qui reste celui de la validation croisée. Temps d'entraînement du pipeline sauvegardé : 3.6 s.

LinearSVC a une accuracy de test plus élevée (0,8256 contre 0,8089), mais un F1 macro plus bas : le rappel de « Debt or credit management » y est de 0,1379. La métrique du projet est le F1 macro, et le modèle avait déjà été choisi sur la validation croisée.

Score de confiance : `predict_proba` (probabilité de la classe prédite). La régression logistique multinominale fournit cette probabilité directement.

## Comparaison aux baselines (même jeu de test)

| Modèle | F1 macro | Accuracy |
|---|---:|---:|
| Majoritaire | 0,0483 | 0,2778 |
| Mots-clés (simple) | 0,5846 | 0,6991 |
| logistic_regression | 0,7589 | 0,8089 |

Écart avec la baseline à règles : **0,1743** (objectif : au moins +0,10).

## Rappel par catégorie (modèle retenu, test)

Les catégories « fraude » et « facturation » de l'étude de conception ne sont pas dans le dataset. Le groupe n'a pas figé de liste de catégories critiques (`docs/choix_de_conception.md`). Le critère « rappel ≥ 0,85 sur les catégories critiques » n'est donc **pas tranché**. Le rappel de chaque classe est ci-dessous. Trois catégories sont marquées « à surveiller » uniquement parce que leur définition mentionne fraude, opération non autorisée ou fonds bloqués.

| Catégorie | Précision | Rappel | F1 | Effectif test |
|---|---:|---:|---:|---:|
| Credit card or prepaid card *(à surveiller)* | 0,8634 | 0,8002 | 0,8306 | 916 |
| Checking or savings account *(à surveiller)* | 0,7462 | 0,7880 | 0,7665 | 500 |
| Debt collection | 0,8058 | 0,8178 | 0,8118 | 472 |
| Mortgage | 0,9468 | 0,9350 | 0,9409 | 400 |
| Money transfer, virtual currency, or money service *(à surveiller)* | 0,7364 | 0,7580 | 0,7471 | 376 |
| Vehicle loan or lease | 0,7743 | 0,7866 | 0,7804 | 253 |
| Student loan | 0,9223 | 0,8990 | 0,9105 | 198 |
| Payday loan, title loan, personal loan, or advance loan | 0,5815 | 0,6993 | 0,6350 | 153 |
| Debt or credit management | 0,4400 | 0,3793 | 0,4074 | 29 |

## Seuil de confiance (pour la revue humaine, partie 4)

Seuil recommandé : **0,45**. Plus petit seuil avec exactitude des prédictions auto-acceptées ≥ 90% et couverture ≥ 50% (probabilités hors-pli du train).
Sur le train hors-pli : couverture 0,6974, exactitude des dossiers auto-acceptés 0,9011.
En dessous de ce seuil, `needs_human_review` devrait valoir vrai. Le seuil n'a pas été ajusté sur le test. Détail : `reports/confidence_threshold.csv`.

## Critères d'acceptation

| Critère | Objectif | Mesure | Atteint |
|---|---|---|---|
| F1 macro sur le test | ≥ 0,80 | 0,7589 | non |
| Écart vs mots-clés | ≥ +0,10 | 0,1743 | oui |
| Rappel ≥ 0,85 sur les catégories critiques | si la liste existe | liste non définie par le groupe | non applicable |

Le F1 macro reste sous 0,80. Le chiffre n'est pas ajusté. La validation croisée était déjà autour de 0,74 : ce n'est pas un accident du jeu de test. « Debt or credit management » (29 textes dans le test, F1 bas) et « Payday loan, title loan, personal loan, or advance loan » tirent la moyenne macro vers le bas. Pistes qui ne relisent pas le test : plus de textes sur ces deux classes, ou la colonne Issue, qui n'est pas dans le fichier propre.

Rappel le plus bas parmi les trois catégories à surveiller : **0,7580** (Money transfer, virtual currency, or money service). Ce chiffre n'est pas un critère officiel.

## Rechargement

```python
import joblib
pipe = joblib.load("models/classifier_pipeline.joblib")
pipe.predict(["The escrow payment on my mortgage went up"])
pipe.predict_proba(["The escrow payment on my mortgage went up"]).max()
```

Le texte passé à `predict` est le texte brut (anonymisé), pas un texte déjà nettoyé : le vectoriseur appelle `preprocess`.
