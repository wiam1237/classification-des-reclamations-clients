# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** G2 · **Membre :** Elouali Imane · **Date :** 21/12/2026

## 1. Mise en place (dans TP/TP10)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```text
27 failed, 106 passed
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Je prédis que le seuil le moins cher sera plus bas que 0,3. Une panne ratée coûte 10 000 DH, contre 1 500 DH pour une fausse alerte : manquer une panne est donc beaucoup plus cher qu'une inspection inutile. Il faut donc baisser le seuil pour déclencher davantage d'alertes et réduire les pannes ratées, quitte à accepter plus de fausses alertes.

**Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :**

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """Les quatre cases : vrais positifs, faux positifs, faux négatifs, vrais négatifs."""
    m = {"vp": 0, "fp": 0, "fn": 0, "vn": 0}
    for y, p in zip(y_vrai, proba):
        alerte = p >= seuil
        if alerte and y == 1:
            m["vp"] += 1
        elif alerte:
            m["fp"] += 1
        elif y == 1:
            m["fn"] += 1
        else:
            m["vn"] += 1
    return m


def metriques(m: dict) -> dict:
    """Rappel, précision et F1 à partir de la matrice ; 0 quand la division est impossible."""
    vp, fp, fn = m["vp"], m["fp"], m["fn"]
    rappel = vp / (vp + fn) if vp + fn else 0.0
    precision = vp / (vp + fp) if vp + fp else 0.0
    f1 = 2 * rappel * precision / (rappel + precision) if rappel + precision else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    # p × cout_panne > (1 - p) × cout_alerte  <=>  p > cout_alerte / (cout_alerte + cout_panne)
    return cout_alerte / (cout_alerte + cout_panne)
```

**Sortie de `python -m maintai.evaluation` :**

```text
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
|---|---:|---:|---:|
| Seuil | 0,30 | 0,35 | 0,15 |
| Rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| Coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

**Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?**

Le F1 donne le même poids au rappel et à la précision, donc aux deux erreurs. Pour l'atelier, une panne ratée coûte 10 000 DH et une fausse alerte 1 500 DH, soit 6,7 fois moins. En passant de 0,35 à 0,15, on ajoute 66 fausses alertes (+99 000 DH) mais on évite 21 pannes ratées (−210 000 DH) : on gagne 111 000 DH, alors que le F1 baisse de 0,683 à 0,636.

## 3. Sprint 2 : expliquer le modèle

**Sortie de `python -m maintai.explain` :**

```text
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

**L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?**

Avant d'exécuter `python -m maintai.explain`, j'avais prédit l'ordre suivant : vibration, température, charge, heures de fonctionnement. J'attendais que la vibration arrive en tête, car son coefficient dans la règle de génération est 0,6, puis la température, la charge et enfin les heures. Cette prédiction est juste : les coefficients standardisés donnent le même ordre, et l'importance par permutation place également la vibration en premier.

L'ordre est le même avec les deux méthodes : vibration, température, charge, heures. Il suit la règle de `dataset.py`, à condition de multiplier chaque coefficient par l'écart-type de sa variable :

| Variable | Coefficient de la règle | Écart-type | Produit |
|---|---:|---:|---:|
| vibration | 0,6 | 2,13 | 1,28 |
| température | 0,08 | 10,0 | 0,80 |
| charge | 0,03 | 23,4 | 0,70 |
| heures | 0,00008 | 5 775 | 0,46 |

Les coefficients bruts seuls ne se comparent pas, car les unités sont différentes. Température et charge sont proches dans les trois mesures. La permutation creuse l'écart en faveur de la vibration (0,519 contre 0,171).

**Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :**

```python
def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    clf = model.named_steps["clf"]
    return {f: round(float(c), 3) for f, c in zip(FEATURES, clf.coef_[0])}


def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    clf = model.named_steps["clf"]
    z = model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    contrib = {f: float(c * v) for f, c, v in zip(FEATURES, clf.coef_[0], z)}
    base = float(clf.intercept_[0])
    logit = base + sum(contrib.values())     # sur les valeurs exactes : on n'arrondit qu'à la fin
    triees = sorted(contrib.items(), key=lambda kv: abs(kv[1]), reverse=True)
    return {
        "base": round(base, 3),
        "contributions": {f: round(v, 3) for f, v in triees},
        "logit": round(logit, 3),
        "probabilite": round(1 / (1 + math.exp(-logit)), 4),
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
    return ExplicationOut(**contributions(predictor.model, reading.model_dump()))
```

**Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :**

Relevé : `{"temperature_c": 78.0, "vibration_mm_s": 4.2, "load_pct": 70.0, "runtime_hours": 12000}`

```json
{
  "probabilite": 0.673,
  "base": -3.728,
  "contributions": {
    "temperature_c": 2.487,
    "vibration_mm_s": 1.203,
    "load_pct": 0.514,
    "runtime_hours": 0.246
  }
}
```

Vérification : −3,728 + 2,487 + 1,203 + 0,514 + 0,246 = 0,722, soit une probabilité de 0,673, la même que `/v1/predict`.

Au chef d'équipe : « Le modèle estime à 67 % le risque de panne de cette machine, surtout parce qu'elle est à 78 °C, et ensuite parce qu'elle vibre un peu plus que d'habitude : commencez l'inspection par l'échauffement, sans conclure que c'est la cause. »

La vibration compte le plus en général, mais pour cette machine c'est la température : c'est l'intérêt d'une explication locale.

Le même appel avec le relevé de l'énoncé (72,5 °C, 6,1 mm/s, 85 %, 15 000 h), fait avec `curl` et la clé d'API dans l'en-tête `X-API-Key`, a renvoyé exactement les valeurs de `python -m maintai.explain` (probabilité 0,9553) ; le journal du serveur indique `POST /v1/explain 200`.

## 4. Sprint 3 : tester le comportement, documenter, livrer

**Vos tests de `tests/test_comportement.py` :**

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

**Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :**

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | `test_data.py` |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py`, `test_evaluation.py`, `test_explain.py`, `test_comportement.py`, `test_tracking.py` (suivi des entraînements), `test_monitoring.py` (dérive) |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | `test_api.py`, `test_security.py`, `test_explain_api.py`, `test_assistant_api.py`, `test_monitoring.py` (journal, `/stats`) |
| client et interface (le client Python, l'application Streamlit) | `test_client.py`, `test_ui.py`, `test_cli.py` (ligne de commande) |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | `test_llm.py`, `test_rag.py`, `test_answer.py`, `test_securite_rag.py`, `test_assistant_api.py` |
| livraison (paquet, Docker, CI, fiche du modèle) | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py` |

**La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) :** oui. Les 5 tests de la fiche réussissent (`5 passed in 0.07s`).

**Packaging :** oui, les 2 tests de `test_package.py` réussissent (`2 passed`) et la commande `maintai-predict --help` fonctionne.

**Dernière ligne de `python -m pytest` :**

```text
133 passed, 4 warnings in 46.68s
```

**Le tag `v1.0.0` et l'image publiée sur ghcr.io (lien) :**

Non disponibles pour le moment : aucun remote Git ni tag n'est configuré dans cet environnement. Après avoir poussé une branche sur GitHub, créer le tag `v1.0.0`, puis remplacer cette ligne par les liens vers le tag et vers `ghcr.io/<compte>/maintai:v1.0.0`.

## 5. Décision : l'ADR 009 « le seuil par le coût »

L'ADR est dans `docs/adr/009-seuil-par-le-cout.md` (copie de `docs/adr/000-modele.md`). En résumé, pour 1 000 relevés :

- **Coûts retenus :** 10 000 DH la panne ratée, 1 500 DH la fausse alerte.
- **Seuil choisi :** 0,15, proche du seuil théorique (0,130). Coût : 348 500 DH (17 × 10 000 + 119 × 1 500) au lieu de 433 000 DH à 0,30.
- **Pour l'atelier :** 238 alertes au lieu de 164, dont une sur deux est fausse, et 17 pannes ratées au lieu de 34.
- **Adoption :** `python -m maintai.train --threshold 0.15` (modèle obtenu : rappel 0,875, précision 0,500, exactitude 0,864).

## 6. Questions de compréhension

**1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?**

Non. « Jamais de panne » obtient 0,864 parce que 864 relevés de test sur 1 000 sont sains, mais il rate les 136 pannes (1 360 000 DH). Au seuil 0,15, MaintAI voit 119 pannes sur 136 et les erreurs coûtent 348 500 DH. Ses 119 fausses alertes compensent exactement ses 119 pannes trouvées, d'où la même exactitude. Quand la panne est rare, cette mesure trompe.

**2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?**

0,5 n'est le bon seuil que si les deux erreurs coûtent pareil. Ici, à 0,5, on rate 58 pannes sur 136 (rappel 0,574) et on paie 622 000 DH, contre 17 pannes ratées et 348 500 DH à 0,15 : 273 500 DH de plus pour 1 000 relevés. Il faut alerter dès que p dépasse 1 500 / (1 500 + 10 000) = 0,13.

**3. Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?**

Une régression logistique est une somme sur le logit : chaque variable y ajoute coefficient × valeur, quelles que soient les autres. Une forêt n'a pas de coefficients : c'est une moyenne d'arbres faits de seuils, où l'effet d'une variable dépend des autres (interactions). On peut quand même calculer des valeurs SHAP, mais avec un autre algorithme (TreeSHAP), qui fait la moyenne de l'effet d'une variable sur tous les ordres d'ajout possibles.

**4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?**

Le code n'a pas changé, mais le modèle appris, si. La cause est probablement dans les données d'entraînement : unité modifiée, étiquettes inversées, colonnes mal remplies, trop peu de pannes, dérive. Le modèle a pu apprendre une relation absurde, par exemple « plus de vibration, moins de risque ». Il ne faut pas livrer : on compare les données (`data_md5` dans MLflow) et les coefficients avec le run précédent, on corrige, puis on réentraîne.

## 7. Le rendu Git

À compléter après `git init`, le push sur GitHub et l'ouverture de la pull request (au moment de la rédaction, le dossier n'est pas encore un dépôt Git) :

- Branche :
- Commits :
- Lien de la pull request :
- État de la CI :
- Tag :

## 8. Ce qui reste flou

- La publication GitHub/GHCR dépend des liens, droits d'accès et identifiants du compte, qui ne sont pas configurés dans cet environnement.
- Les données actuelles sont synthétiques : il reste à vérifier si les relations entre variables et pannes seront les mêmes sur de vraies données d'atelier.
- Il faut confirmer que les équipes peuvent absorber les fausses alertes du seuil 0,15 (238 alertes pour 1 000 relevés, dont la moitié sont fausses) ; sinon, un seuil plus élevé pourrait être préféré malgré son coût économique supérieur.
- Relancer `python -m maintai.train` sans `--threshold 0.15` réentraîne avec le seuil par défaut (0,30) et écrase le modèle adopté : le rappel retombe à 0,75 et le test de qualité minimale (rappel ≥ 0,85) échoue. Il faut toujours passer le seuil retenu.
- Le seuil théorique (0,130) suppose des probabilités bien calibrées ; le seuil mesuré (0,15) vient d'une grille à pas de 0,05. Je ne sais pas encore si un seuil entre 0,10 et 0,15 serait un peu moins cher, ni comment vérifier la calibration du modèle.