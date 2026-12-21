# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** G2  ·  **Membres :** RMAILI AMIRA  ·  **Date :** 21/12/2026  heure : 11:58

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```text
Avant implémentation : 27 ou 28 échecs selon l'état du workflow CI.
Résultat final : 133 tests passés.
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Le seuil le moins cher sera plus bas que 0,3 : une panne ratée coûte beaucoup plus qu'une fausse alerte. Il faut donc baisser le seuil pour accepter plus d'alertes afin de réduire les pannes ratées.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil):
    vp = fp = fn = vn = 0
    for vrai, probabilite in zip(y_vrai, proba):
        alerte = probabilite >= seuil
        if alerte and vrai == 1: vp += 1
        elif alerte: fp += 1
        elif vrai == 1: fn += 1
        else: vn += 1
    return {"vp": vp, "fp": fp, "fn": fn, "vn": vn}

def metriques(m):
    rappel = m["vp"] / (m["vp"] + m["fn"]) if m["vp"] + m["fn"] else 0.0
    precision = m["vp"] / (m["vp"] + m["fp"]) if m["vp"] + m["fp"] else 0.0
    f1 = 2 * rappel * precision / (rappel + precision) if rappel + precision else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}

def cout(m, cout_panne, cout_alerte):
    return m["fn"] * cout_panne + m["fp"] * cout_alerte

def meilleur_seuil(lignes):
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))

def seuil_theorique(cout_panne, cout_alerte):
    return cout_alerte / (cout_alerte + cout_panne)
```

Sortie de `python -m maintai.evaluation` :

```text
seuil  VP  FP  FN  VN rappel précision F1 coût (DH)
0.05 132 229 4 635 0.971 0.366 0.531 383500
0.10 125 163 11 701 0.919 0.434 0.590 354500
0.15 119 119 17 745 0.875 0.500 0.636 348500 <- le moins cher
0.20 114 96 22 768 0.838 0.543 0.659 364000
0.25 108 78 28 786 0.794 0.581 0.671 397000
0.30 102 62 34 802 0.750 0.622 0.680 433000
0.35 98 53 38 811 0.721 0.649 0.683 459500
Seuil théorique : 0.130 ; seuil mesuré le moins cher : 0.15
```

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | 0,35 | 0,15 |
| rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Le meilleur F1 pondère rappel et précision à poids égal. Ici, une panne ratée coûte 10 000 DH contre 1 500 DH pour une fausse alerte ; le coût métier privilégie donc davantage le rappel.

## 3. Sprint 2 : expliquer le modèle

Sortie de `python -m maintai.explain` :

```text
Coefficients : temperature_c=1.370, vibration_mm_s=2.164, load_pct=1.248, runtime_hours=0.718
Permutation : temperature_c=0.171, vibration_mm_s=0.519, load_pct=0.162, runtime_hours=0.055
Base : -3.728
vibration_mm_s +3.125
temperature_c +1.733
load_pct +1.313
runtime_hours +0.619
Logit = 3.062 -> probabilité 0.9553
```

L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?

Les deux méthodes placent vibration_mm_s en tête, puis temperature_c. Ceci correspond aux règles synthétiques du jeu de données : vibration et température sont les principales sources de risque, suivies de charge et heures.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model):
    clf = model.named_steps["clf"]
    return {f: round(float(c), 3) for f, c in zip(FEATURES, clf.coef_[0])}

def contributions(model, releve):
    clf = model.named_steps["clf"]
    scaler = model.named_steps["scale"]
    z = scaler.transform(pd.DataFrame([releve])[FEATURES])[0]
    valeurs = {f: float(c * v) for f, c, v in zip(FEATURES, clf.coef_[0], z)}
    valeurs = dict(sorted(valeurs.items(), key=lambda item: abs(item[1]), reverse=True))
    base = float(clf.intercept_[0])
    logit = base + sum(valeurs.values())
    probabilite = 1 / (1 + math.exp(-logit))
    return {"base": round(base, 3), "contributions": {f: round(v, 3) for f, v in valeurs.items()}, "logit": round(logit, 3), "probabilite": round(probabilite, 4)}

@router.post("/explain", response_model=ExplicationOut)
def explain(reading):
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(status_code=503, detail="Modèle non chargé")
    return ExplicationOut(**contributions(predictor.model, reading.model_dump()))
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```json
{"base":-3.728,"contributions":{"vibration_mm_s":3.125,"temperature_c":1.733,"load_pct":1.313,"runtime_hours":0.619},"logit":3.062,"probabilite":0.9553}
```

Je dirais au chef d'équipe : « Cette machine est à 95,53 % de risque ; la vibration contribue le plus, suivie de la température, de la charge et des heures de fonctionnement. »

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    normal = proba(model, NORMAL)
    augmente = {**NORMAL, variable: NORMAL[variable] + HAUSSES[variable]}
    assert proba(model, augmente) > normal

def test_l_ordre_des_champs_ne_change_rien(model):
    inverse = dict(reversed(list(NORMAL.items())))
    assert proba(model, inverse) == pytest.approx(proba(model, NORMAL))

def test_une_machine_tres_usee_declenche_une_alerte(model):
    usée = {"temperature_c":85.0, "vibration_mm_s":9.0, "load_pct":95.0, "runtime_hours":19000}
    assert proba(model, usée) >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | test_data.py |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | test_train.py, test_evaluation.py, test_comportement.py, test_explain.py |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | test_api.py, test_assistant_api.py, test_explain_api.py, test_security.py |
| client et interface (le client Python, l'application Streamlit) | test_client.py, test_cli.py, test_ui.py |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | test_rag.py, test_securite_rag.py, test_answer.py, test_llm.py |
| livraison (paquet, Docker, CI, fiche du modèle) | test_package.py, test_docker.py, test_ci.py, test_model_card.py |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : oui.

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

Le dépôt local contient les modifications de la version 1.0.0. La publication GHCR et le tag distant nécessitent les droits GitHub et ne peuvent pas être créés sans dépôt distant configuré dans cet environnement.

## 5. Décision : l'ADR 009 « le seuil par le coût »

Copiez `docs/adr/000-modele.md` en `docs/adr/009-seuil-par-le-cout.md`. Les coûts retenus, le seuil choisi, ce qu'il coûte et ce qu'il change pour l'atelier (nombre d'alertes, pannes encore ratées).

## 6. Questions de compréhension

1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?
   Non : la baseline a un rappel de 0 alors que MaintAI atteint 0,875. L'exactitude cache complètement les pannes détectées.
2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?
   Au seuil 0,5, coût 622 000 DH, rappel 0,574 et précision 0,736. Le seuil 0,15 coûte 348 500 DH et rappelle davantage de pannes.
3. Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?
   Une forêt additionne des votes ou sorties d'arbres non linéaires ; elle n'a pas une base logit unique et des coefficients linéaires vérifiables directement.
4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?
   Le modèle a changé ses limites, ses probabilités ou ses directions hors des attentes métier, même si ses fonctions unitaires restent correctes.

## 7. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?), tag :

À finaliser par la commande Git du dépôt distant : branche tp10, commit TP10, pull request tp10 vers main, CI verte, tag v1.0.0 et publication GHCR.

## 8. Ce qui reste flou

Il reste à vérifier les droits GitHub, l'adresse déployée du projet final et l'intégration sur une machine propre. Les commandes Docker/compose doivent être répétées sur cette machine.
