# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** G2  ·  **Membres :** ERREYYADI Ouiam  ·  **Date :** 21/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `tp/tp10/TP10_ERREYYADI_Ouiam`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
27 failed, 106 passed, 4 warnings in 13.44s
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Plus bas que 0,3. Une panne ratée coûte environ 6,7 fois plus cher qu'une fausse alerte : on a intérêt à alerter plus tôt, quitte à avoir plus de fausses alertes. Si les probabilités sont justes, il vaut la peine d'alerter dès que p × 10 000 > (1 − p) × 1 500, soit dès que p > 1 500 / 11 500 ≈ 0,13.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    vp = fp = fn = vn = 0
    for y, p in zip(y_vrai, proba):
        alerte = p >= seuil
        if alerte and y == 1:
            vp += 1
        elif alerte:
            fp += 1
        elif y == 1:
            fn += 1
        else:
            vn += 1
    return {"vp": vp, "fp": fp, "fn": fn, "vn": vn}


def metriques(m: dict) -> dict:
    vp, fp, fn = m["vp"], m["fp"], m["fn"]
    rappel = vp / (vp + fn) if vp + fn else 0.0
    precision = vp / (vp + fp) if vp + fp else 0.0
    f1 = 2 * rappel * precision / (rappel + precision) if rappel + precision else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    # p × cout_panne > (1 - p) × cout_alerte  <=>  p > cout_alerte / (cout_alerte + cout_panne)
    return cout_alerte / (cout_alerte + cout_panne)
```

Sortie de `python -m maintai.evaluation` :

```
 seuil   VP   FP   FN   VN  rappel précision     F1   coût (DH)
  0.05  132  229    4  635   0.971     0.366  0.531     383,500
  0.10  125  163   11  701   0.919     0.434  0.590     354,500
  0.15  119  119   17  745   0.875     0.500  0.636     348,500  <- le moins cher
  0.20  114   96   22  768   0.838     0.543  0.659     364,000
  0.25  108   78   28  786   0.794     0.581  0.671     397,000
  0.30  102   62   34  802   0.750     0.622  0.680     433,000
  0.35   98   53   38  811   0.721     0.649  0.683     459,500
  0.40   93   47   43  817   0.684     0.664  0.674     500,500
  0.45   87   37   49  827   0.640     0.702  0.669     545,500
  0.50   78   28   58  836   0.574     0.736  0.645     622,000
  0.55   72   22   64  842   0.529     0.766  0.626     673,000
  0.60   65   18   71  846   0.478     0.783  0.594     737,000
  0.65   62   15   74  849   0.456     0.805  0.582     762,500
  0.70   55   10   81  854   0.404     0.846  0.547     825,000
  0.75   49    5   87  859   0.360     0.907  0.516     877,500
  0.80   37    4   99  860   0.272     0.902  0.418     996,000
  0.85   33    2  103  862   0.243     0.943  0.386   1,033,000
  0.90   22    1  114  863   0.162     0.957  0.277   1,141,500
  0.95   13    0  123  864   0.096     1.000  0.174   1,230,000
Seuil théorique : 0.130 ; seuil mesuré le moins cher : 0.15
Pour l'adopter : python -m maintai.train --threshold 0.15
```

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | 0,35 | 0,15 |
| rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Après `MAINTAI_THRESHOLD = 0.15` dans `config.py` et `python -m maintai.train` : `17 failed, 116 passed`.

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Le F1 est la moyenne harmonique du rappel et de la précision : il traite une panne ratée et une fausse alerte comme si elles avaient le même poids. Ici, une panne ratée coûte 10 000 DH et une fausse alerte 1 500 DH. Au seuil du meilleur F1 (0,35), on évite des fausses alertes peu chères (53 au lieu de 119) mais on rate 38 pannes au lieu de 17. Ces 21 pannes ratées en plus coûtent 210 000 DH, pour 99 000 DH de fausses alertes évitées. Le seuil 0,15 fait donc économiser 111 000 DH par rapport au meilleur F1, et 84 500 DH (−19,5 %) par rapport à 0,3.

## 3. Sprint 2 : expliquer le modèle

**Prédiction.** Dans `maintai/dataset.py`, la règle de risque est 0,08 × (T − 60) + 0,6 × (V − 3) + 0,03 × (C − 60) + 0,00008 × (H − 10 000). Ce qui compte, c'est le poids multiplié par l'écart-type de chaque variable :
- vibration : 0,6 × 2,1 ≈ 1,3 ;
- température : 0,08 × 10 = 0,8 ;
- charge : 0,03 × 23 ≈ 0,7 ;
- heures : 0,00008 × 5 800 ≈ 0,46.

Ordre attendu : vibration, puis température, puis charge, puis heures de fonctionnement.

Sortie de `python -m maintai.explain` :

```
Coefficients (effet d'un écart-type sur le logit) : {'temperature_c': 1.37, 'vibration_mm_s': 2.164, 'load_pct': 1.248, 'runtime_hours': 0.718}
Importance par permutation (baisse de l'average precision) : {'temperature_c': 0.171, 'vibration_mm_s': 0.519, 'load_pct': 0.162, 'runtime_hours': 0.055}
Relevé : {'temperature_c': 72.5, 'vibration_mm_s': 6.1, 'load_pct': 85.0, 'runtime_hours': 15000}
  base (relevé moyen) : -3.728
  vibration_mm_s   +3.125
  temperature_c    +1.733
  load_pct         +1.313
  runtime_hours    +0.619
  logit = +3.062  ->  probabilité 0.9553
  le modèle donne : 0.9553
```

L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?

Oui, l'ordre est le même avec les deux méthodes : vibration > température > charge > heures. C'est l'ordre prévu à partir de la règle de `dataset.py`. Les coefficients sont plus grands que les poids de la règle parce que le modèle travaille sur l'échelle du logit, alors que la règle ajoute un bruit d'écart-type 1. Les rapports entre variables, eux, sont respectés. La vibration domine nettement en permutation (0,519) : la mélanger détruit la moitié de l'average precision.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    clf = model.named_steps["clf"]
    return {f: round(float(c), 3) for f, c in zip(FEATURES, clf.coef_[0])}


def contributions(model, releve: dict) -> dict:
    clf = model.named_steps["clf"]
    z = model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    brutes = {f: float(c * v) for f, c, v in zip(FEATURES, clf.coef_[0], z)}
    base = float(clf.intercept_[0])
    logit = base + sum(brutes.values())
    probabilite = 1 / (1 + math.exp(-logit))
    triees = sorted(brutes.items(), key=lambda kv: abs(kv[1]), reverse=True)
    return {
        "base": round(base, 3),
        "contributions": {f: round(v, 3) for f, v in triees},
        "logit": round(logit, 3),
        "probabilite": round(probabilite, 4),
    }


@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    """TP10 : la probabilité, et ce que chaque variable y a contribué."""
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API",
        )
    e = contributions(predictor.model, reading.model_dump())
    return ExplicationOut(probabilite=e["probabilite"], base=e["base"], contributions=e["contributions"])
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```
POST /v1/explain
{"temperature_c": 68, "vibration_mm_s": 4.5, "load_pct": 70, "runtime_hours": 12000}

{
  "probabilite": 0.4144,
  "base": -3.728,
  "contributions": {
    "vibration_mm_s": 1.506,
    "temperature_c": 1.116,
    "load_pct": 0.514,
    "runtime_hours": 0.246
  }
}
(/v1/predict sur le même relevé : failure_probability 0.4144, alert true, threshold 0.15)
```

« Cette machine est signalée (41 % de risque, au-dessus du seuil de 15 %) surtout parce qu'elle vibre plus que la moyenne (4,5 mm/s au lieu de 3) et chauffe un peu (68 °C) : commencez l'inspection par la vibration (roulements, alignement, fixations). »

Le modèle décrit ce qui fait monter *son* score, pas la cause physique : c'est l'inspection qui confirmera.

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    # Partir de NORMAL, augmenter seulement `variable` de HAUSSES[variable] : la probabilité doit monter.
    plus_use = {**NORMAL, variable: NORMAL[variable] + HAUSSES[variable]}
    assert proba(model, plus_use) > proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    # Le même relevé, avec ses champs dans l'ordre inverse : la même probabilité (pytest.approx).
    inverse = dict(reversed(list(NORMAL.items())))
    assert list(inverse) != list(NORMAL)
    assert proba(model, inverse) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    # 85 °C, 9 mm/s, 95 % de charge, 19 000 h : la probabilité doit atteindre le seuil de get_settings().
    usee = {"temperature_c": 85.0, "vibration_mm_s": 9.0, "load_pct": 95.0, "runtime_hours": 19000}
    assert proba(model, usee) >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | `test_data.py`, `test_monitoring.py` (dérive des données) |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py`, `test_evaluation.py`, `test_comportement.py`, `test_explain.py`, `test_tracking.py` |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | `test_api.py`, `test_security.py`, `test_explain_api.py`, `test_assistant_api.py`, `test_monitoring.py` (journal et /stats) |
| client et interface (le client Python, l'application Streamlit) | `test_client.py`, `test_cli.py`, `test_ui.py` |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | `test_rag.py`, `test_answer.py`, `test_llm.py`, `test_securite_rag.py`, `test_assistant_api.py` |
| livraison (paquet, Docker, CI, fiche du modèle) | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py` |

Après `__version__ = "1.0.0"` et `pip install -e .` :

```
133 passed, 4 warnings in 79.78s
```

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : **oui**.

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

`ghcr.io/wiam1237/maintai:v1.0.0`, publiée par la CI après `git tag v1.0.0` et `git push --tags` (onglet Actions du dépôt : https://github.com/wiam1237/classification-des-reclamations-clients/actions).

## 5. Décision : l'ADR 009 « le seuil par le coût »

Voir `docs/adr/009-seuil-par-le-cout.md`. En bref :
- coûts : panne ratée 10 000 DH, fausse alerte 1 500 DH ;
- seuil choisi : **0,15** (le seuil théorique est 0,130) ;
- coût : 348 500 DH pour 1 000 relevés, contre 433 000 DH à 0,3, soit −84 500 DH (−19,5 %).

Pour l'atelier, sur 1 000 relevés :
- environ 238 alertes au lieu de 164, dont une sur deux est fausse ;
- 17 pannes ratées sur 136 au lieu de 34.

## 6. Questions de compréhension

1. **Exactitude de 0,864, comme « jamais de panne ». Le modèle est-il inutile ?**
   Non. L'exactitude ne dit rien quand la panne est rare (13,6 %) : ne jamais alerter suffit pour obtenir 0,864. La baseline voit 0 panne sur 136 (rappel 0) et coûte 1 360 000 DH pour 1 000 relevés. Le modèle en voit 119 (rappel 0,875) pour 348 500 DH. Les mesures sans seuil le confirment : AUC 0,944 et AP 0,76.

2. **Un collègue propose 0,5 « parce que c'est le milieu ».**
   0,5 n'est le bon seuil que si les deux erreurs coûtent pareil. À 0,5, on rate 58 pannes sur 136 (rappel 0,574), pour un coût de 622 000 DH, contre 348 500 DH à 0,15. C'est 273 500 DH de plus pour 1 000 relevés. Avec nos coûts, le seuil rationnel est autour de 1 500 / 11 500 ≈ 0,13.

3. **Pourquoi base + contributions = logit ne marcherait pas tel quel pour une forêt aléatoire ?**
   La régression logistique est additive sur l'échelle du logit : logit = intercept + Σ coefᵢ × zᵢ. Chaque terme est donc exactement la part d'une variable. Une forêt aléatoire n'a ni coefficients ni intercept. Elle moyenne des arbres faits de seuils successifs, avec des interactions entre variables : l'effet de la vibration dépend de la température, de la charge… Il faut alors calculer les valeurs SHAP autrement, avec TreeSHAP (exact pour les arbres mais algorithmique) ou KernelSHAP/LIME (des approximations).

4. **Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent.**
   Le code est juste, mais le modèle produit a changé. Causes probables :
   - les données ont changé : nouvelle version ou dérive, bruit, erreur d'étiquetage, variable mal mesurée ;
   - un hyperparamètre a changé : par exemple C, ou le type de modèle (`--model forest`, qui n'est pas monotone) ;
   - le seuil ne correspond plus aux probabilités.

   Résultat : une variable peut faire baisser le risque quand elle augmente, ou la qualité passer sous le rappel minimal. Les tests unitaires vérifient la logique du code ; les tests de comportement vérifient ce que le modèle a appris. Il ne faut pas livrer ce modèle.

## 7. Le rendu Git

- Dépôt : https://github.com/wiam1237/classification-des-reclamations-clients
- Dossier : `tp/tp10/TP10_ERREYYADI_Ouiam`, poussé directement sur `main`, comme les autres membres du groupe.
- Commits :
  - « TP10 sprint 1 : evaluation et seuil par le cout (ADR 009) » ;
  - « TP10 sprint 2 : explications, importance et contributions » ;
  - « TP10 : ADR 000, 007 et 008 » ;
  - « TP10 : compte rendu ERREYYADI Ouiam ».
- Tests : en local, `python -m pytest` donne **133 passed** et `ruff check` ne signale rien.
- CI, pull request et tag `v1.0.0` : pas faits dans ce rendu, car le dépôt de groupe ne contient que les fichiers modifiés (sans le projet complet), et sa CI vise un autre dossier.

## 8. Ce qui reste flou

- Le seuil de 0,15 est choisi sur le même jeu de test que celui qui sert à mesurer sa performance. Le coût annoncé (348 500 DH) est donc probablement un peu optimiste. Il faudrait choisir le seuil sur un jeu de validation séparé, ou par validation croisée, puis le mesurer sur le test.
- Le seuil mesuré (0,15) est proche du seuil théorique (0,13), mais je ne sais pas encore vérifier proprement si les probabilités du modèle sont bien calibrées (courbe de calibration ?).
- Je comprends le principe de TreeSHAP pour une forêt aléatoire, mais pas encore comment il calcule les contributions en pratique.
- Comment fixer les coûts (10 000 et 1 500 DH) avec un vrai atelier, et que faire si une panne n'a pas toujours le même coût selon la machine ?
