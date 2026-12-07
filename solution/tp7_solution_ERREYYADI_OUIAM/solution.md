# Exercices · Séance 9 (TP7) · Intégrer, déployer, surveiller

**Groupe :** G2  ·  **Membre :** ERREYYADI Ouiam  ·  **Date :** 07/12/2026  ·  **Dossier :** `solution/tp7_solution_ERREYYADI_OUIAM/`

> Pour chaque exercice : (a) prédiction écrite **avant** d'exécuter, jamais corrigée ensuite ;
> (b) sorties réelles collées brutes ; (c) écart avec la prédiction, et explication.
> Les étapes qui demandent un push, un tag, un `docker push` ou une pull request n'ont pas
> été faites : elles portent la mention « non poussé : à faire avec le groupe ».

**Organisation.** Les exercices ont été faits dans une copie de travail du projet TP7 (le dossier
`solution/` sur notre PC). Ce dossier du dépôt ne contient que ce compte rendu : le code ajouté ou
modifié (`maintai/drift.py`, `maintai/monitoring.py`, `maintai/api/main.py`, `maintai/api/schemas.py`,
`maintai/__init__.py`, `tests/test_api.py`, `tests/test_monitoring.py` et le `ci.yml` avec le test de
fumée) est recopié dans les sections des exercices 3 à 6.

Dans les sorties ci-dessous, `solution/` désigne cette copie de travail.

## Mise en place

Dernière ligne de `python -m pytest` dans la copie de travail (avant tout exercice) :

```
============= 1 failed, 49 passed, 4 warnings in 85.17s (0:01:25) =============
```

L'échec `tests/test_ci.py::test_workflow_works_in_the_project_folder` est attendu : le `ci.yml` de la racine vise `tp/TP7`, pas `solution/`.

Docker :

```
Docker version 29.2.1, build a5c7197
Docker Compose version v5.0.2
```

Fichiers d'exercices : `S9_exercices_fichiers.zip` était absent au début de la séance ; il a été ajouté ensuite et dézippé dans `solution/` pour les exercices 1 et 8.

---

## Exercice 1 · La CI en panne

### Prédiction

Première note : Je ferai ma prédiction quand le zip sera là, en lisant les variantes avant de les tester.

> A : working-directory TP/tp7 (mauvaise casse) -> toutes les étapes run échouent
> ("No such file or directory") -> test_workflow_works_in_the_project_folder.
> B : le job image n'a plus needs: test -> les deux jobs démarrent en même temps, la PR
> semble normale -> test_image_is_built_only_after_green_tests.
> C : if refs/heads/v au lieu de refs/tags/v -> la publication est toujours sautée, run
> vert -> test_image_is_published_only_for_version_tags_without_a_written_password.
> D : une tabulation avant "- run: python -m pytest" -> YAML invalide, "Invalid workflow
> file" -> tous les tests qui lisent le workflow échouent.
> (c) B et C laissent une PR d'apparence normale ; la plus dangereuse un jour de tag v*
> est B : l'image est publiée même si les tests échouent.

### Sorties

Fichiers : `S9_exercices_fichiers.zip` dézippé dans `solution/` :

```
solution/
  incident.jsonl
  variantes
  variantes/ci_A.yml
  variantes/ci_B.yml
  variantes/ci_C.yml
  variantes/ci_D.yml
```

**Les lignes fausses**, trouvées en comparant les variantes entre elles (seules les lignes qui diffèrent sont gardées ; `<TAB>` marque la tabulation de la variante D) :

```
=========== ci_A.yml : lignes propres
@@ -16 +16 @@
-    working-directory: TP/TP7          # le projet est dans ce dossier du dépôt
+    working-directory: TP/tp7          # le projet est dans ce dossier du dépôt
=========== ci_B.yml : lignes propres
@@ -42 +41,0 @@
-    needs: test                        # seulement si les tests sont verts
=========== ci_C.yml : lignes propres
@@ -51 +51 @@
-        if: startsWith(github.ref, 'refs/tags/v')
+        if: startsWith(github.ref, 'refs/heads/v')
=========== ci_D.yml : lignes propres
@@ -33 +33 @@
-      - run: python -m pytest                  # 6. les tests : un seul échec et la CI est rouge
+<TAB>- run: python -m pytest                  # 6. les tests : un seul échec et la CI est rouge
```

**Chaque variante copiée à la place de `.github/workflows/ci.yml`**, puis `python -m pytest tests/test_ci.py` depuis `solution/`, puis `git restore .github/workflows/ci.yml` :

```
=================== variante A : $ python -m pytest tests/test_ci.py
E           AssertionError: assert 'TP/tp7' == 'solution'
E             - solution
E             + TP/tp7
FAILED tests/test_ci.py::test_workflow_works_in_the_project_folder - Assertio...
========================= 1 failed, 5 passed in 1.17s =========================
=================== variante B : $ python -m pytest tests/test_ci.py
E           AssertionError: assert 'TP/TP7' == 'solution'
E             - solution
E             + TP/TP7
E       KeyError: 'needs'
FAILED tests/test_ci.py::test_workflow_works_in_the_project_folder - Assertio...
FAILED tests/test_ci.py::test_image_is_built_only_after_green_tests - KeyErro...
========================= 2 failed, 4 passed in 1.31s =========================
=================== variante C : $ python -m pytest tests/test_ci.py
E           AssertionError: assert 'TP/TP7' == 'solution'
E             - solution
E             + TP/TP7
E       assert 'refs/tags/v' in "startsWith(github.ref, 'refs/heads/v')"
FAILED tests/test_ci.py::test_workflow_works_in_the_project_folder - Assertio...
FAILED tests/test_ci.py::test_image_is_published_only_for_version_tags_without_a_written_password
========================= 2 failed, 4 passed in 1.92s =========================
=================== variante D : $ python -m pytest tests/test_ci.py
E       yaml.scanner.ScannerError: while scanning for the next token
E       found character '\t' that cannot start any token
E         in "<unicode string>", line 33, column 1:
E           	- run: python -m pytest         ...
E           ^
FAILED tests/test_ci.py::test_workflow_runs_on_push_and_pull_request - yaml.s...
FAILED tests/test_ci.py::test_workflow_works_in_the_project_folder - yaml.sca...
FAILED tests/test_ci.py::test_workflow_lints_tests_and_builds_the_image - yam...
FAILED tests/test_ci.py::test_image_is_built_only_after_green_tests - yaml.sc...
FAILED tests/test_ci.py::test_image_is_published_only_for_version_tags_without_a_written_password
========================= 5 failed, 1 passed in 2.95s =========================
=== git status .github :
(vide = non modifié)
```

**Attention : `test_workflow_works_in_the_project_folder` échoue pour les quatre variantes, en plus de leur vraie erreur.** Les variantes sont écrites pour un dépôt où le projet est dans `TP/TP7` (`working-directory: TP/TP7`, `cache-dependency-path: TP/TP7/requirements.txt`), alors que notre dépôt utilise `tp/TP7`. Et ici, lancé depuis `solution/`, ce test attend même `solution`. Pour A, cet échec **est** la vraie erreur ; pour B, C et D, c'est un échec en plus, à ne pas confondre avec l'erreur de la variante.

| Variante | Ligne fausse | Onglet Actions (attendu, non vérifié sur GitHub) | Test de `test_ci.py` qui échoue (mesuré) |
|---|---|---|---|
| A | l. 16 : `working-directory: TP/tp7` (mauvaise casse : Linux distingue `tp7` et `TP7`) | Job `test` rouge dès la première étape `run:` (« No such file or directory » : le dossier n'existe pas), les suivantes sont sautées ; job `image` sauté (`needs: test`) | `test_workflow_works_in_the_project_folder` (`'TP/tp7' == 'solution'`) |
| B | l. 41-42 : la ligne `needs: test` du job `image` a disparu | Les deux jobs démarrent **en même temps** ; si le code compile, les deux sont verts : la PR a l'air normale | `test_image_is_built_only_after_green_tests` (`KeyError: 'needs'`) + l'échec de dossier |
| C | l. 51 : `if: startsWith(github.ref, 'refs/heads/v')` au lieu de `refs/tags/v` | Tout est vert ; l'étape « Publier l'image » est **sautée**, sur une PR comme sur un tag `v*` (un tag a une référence `refs/tags/…`, jamais `refs/heads/…`) | `test_image_is_published_only_for_version_tags_without_a_written_password` + l'échec de dossier |
| D | l. 33 : une **tabulation** avant `- run: python -m pytest` (YAML n'accepte que des espaces) | Aucun job ne démarre : « Invalid workflow file », avec la ligne 33 | 5 tests sur 6 (tous ceux qui lisent le workflow : `ScannerError`, ligne 33, colonne 1) ; seul `test_deploy_compose_pulls_the_published_image` passe, car il lit `deploy/compose.yaml` |

« Pousser une variante avec une pull request » : **non poussé, à faire avec le groupe.** La colonne « Onglet Actions » est donc notre lecture des fichiers, pas une observation.

### Écart et explication

- **Notre prédiction est juste pour les quatre variantes** : les quatre lignes fausses sont celles que nous avions repérées, et chaque test annoncé échoue bien.
- **Écarts de détail** :
  - **D** : « tous les tests qui lisent le workflow échouent » est exact, mais il y a un test qui ne le lit pas : `test_deploy_compose_pulls_the_published_image` passe (5 échecs, 1 réussite).
  - **B, C et D** : nous n'avions pas prévu que `test_workflow_works_in_the_project_folder` échouerait **aussi** pour B, C et D. Ce n'est pas leur erreur : c'est le chemin `TP/TP7` des variantes, différent de `tp/TP7` dans notre dépôt (et de `solution` ici). Pour la même raison, sur **notre** dépôt GitHub, les quatre variantes échoueraient probablement déjà à l'étape `setup-python`, dont le `cache-dependency-path: TP/TP7/requirements.txt` ne trouverait aucun fichier : à vérifier avec le groupe en poussant une variante.
  - **A** : « toutes les étapes run échouent » : en pratique la **première** étape `run:` échoue et GitHub saute les suivantes ; le résultat visible est le même (job rouge).
- **(c) Deux erreurs laissent la PR d'apparence normale : B et C.** Sur une pull request, B fait tourner les deux jobs en parallèle et les deux sont verts ; C saute la publication, ce qui est de toute façon le comportement normal sur une PR. Rien ne se voit avant un tag.
- **(c) La plus dangereuse le jour d'un tag `v*` : B.** Sans `needs: test`, le job `image` n'attend plus les tests : il construit **et publie** l'image sur ghcr.io même si un test échoue, et une image cassée peut partir en production. C est gênante (la version n'est jamais publiée, on s'en aperçoit quand le déploiement ne trouve pas l'image) mais elle ne publie rien de faux. A et D sont bruyantes : la CI est rouge, ou ne démarre même pas, et personne ne fusionne.

## Exercice 2 · Combien de relevés chauds pour l'alarme ?

### Prédiction

> écart = 1,5k / (50 + k) ; alarme si > 0,5, donc k > 25 : plus petit k = 26.
> Avec 500 relevés normaux : k > 250.

### Sorties

Mise en place : API lancée en local depuis `solution/` (`MAINTAI_API_KEY=demo123`, `python -m uvicorn maintai.api.main:app --port 8000`). Le journal `logs/predictions.jsonl` est supprimé avant chaque essai. Données d'entraînement (`data/sensors.csv`, 5000 relevés) : moyenne de `temperature_c` = 59,80 °C, écart-type = 9,995 °C.

Avec k = 26 puis k = 25 (k − 1) :

```
=================== 50 normaux, k = 26
$ python -m maintai.simulate --key demo123 --n 50
50 relevés envoyés à http://localhost:8000 : 10 alertes
$ python -m maintai.simulate --key demo123 --n 26 --hotter 15 --seed 2
26 relevés envoyés à http://localhost:8000 : 7 alertes
$ python -m maintai.drift
76 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.52   DÉRIVE
  vibration_mm_s   écart  0.00   ok
  load_pct         écart  0.13   ok
  runtime_hours    écart  0.02   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
(code de sortie : 1)
[détail] moyenne des 50 normaux = 59.64 °C ; moyenne des 26 chauds = 75.21 °C ; moyenne globale = 64.97 °C
=================== 50 normaux, k = 25
$ python -m maintai.simulate --key demo123 --n 50
50 relevés envoyés à http://localhost:8000 : 10 alertes
$ python -m maintai.simulate --key demo123 --n 25 --hotter 15 --seed 2
25 relevés envoyés à http://localhost:8000 : 12 alertes
$ python -m maintai.drift
75 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.49   ok
  vibration_mm_s   écart  0.01   ok
  load_pct         écart  0.12   ok
  runtime_hours    écart  0.08   ok
Pas de dérive.
(code de sortie : 0)
[détail] moyenne des 50 normaux = 59.64 °C ; moyenne des 25 chauds = 74.91 °C ; moyenne globale = 64.73 °C
```

(La ligne `[détail]` vient d'un petit script pandas qui lit `logs/predictions.jsonl` après `drift` ; elle ne fait pas partie de la sortie de `drift`.)

Cas de 500 relevés normaux (`--n 500`), avec la valeur prédite par la formule (251) et la valeur juste en dessous :

```
=================== 500 normaux, k = 251
$ python -m maintai.simulate --key demo123 --n 500
500 relevés envoyés à http://localhost:8000 : 66 alertes
$ python -m maintai.simulate --key demo123 --n 251 --hotter 15 --seed 2
251 relevés envoyés à http://localhost:8000 : 91 alertes
$ python -m maintai.drift
751 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.49   ok
  vibration_mm_s   écart  0.07   ok
  load_pct         écart  0.00   ok
  runtime_hours    écart  0.05   ok
Pas de dérive.
(code de sortie : 0)
[détail] moyenne des 500 normaux = 59.64 °C ; moyenne des 251 chauds = 74.87 °C ; moyenne globale = 64.73 °C
=================== 500 normaux, k = 250
$ python -m maintai.simulate --key demo123 --n 500
500 relevés envoyés à http://localhost:8000 : 66 alertes
$ python -m maintai.simulate --key demo123 --n 250 --hotter 15 --seed 2
250 relevés envoyés à http://localhost:8000 : 87 alertes
$ python -m maintai.drift
750 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.49   ok
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.00   ok
  runtime_hours    écart  0.05   ok
Pas de dérive.
(code de sortie : 0)
[détail] moyenne des 500 normaux = 59.64 °C ; moyenne des 250 chauds = 74.88 °C ; moyenne globale = 64.72 °C
```

k = 251 ne suffisant pas, recherche du vrai seuil (mêmes commandes, seules les deux premières lignes de `drift` sont gardées) :

```
=== 500 normaux + 255 chauds
755 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.50   ok
(code : 0)
=== 500 normaux + 256 chauds
756 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.50   ok
(code : 0)
=== 500 normaux + 257 chauds
757 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.50   ok
(code : 0)
=== 500 normaux + 258 chauds
758 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.50   DÉRIVE
(code : 1)
=== 500 normaux + 260 chauds
760 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.50   DÉRIVE
(code : 1)
```

| Relevés normaux | k prédit (formule) | k mesuré (plus petit qui déclenche) | k − 1 |
|---|---|---|---|
| 50 | 26 | **26** (écart 0,52, code 1) | 25 : écart 0,49, code 0 |
| 500 | 251 | **258** (écart 0,50, code 1) | 257 : écart 0,50 affiché, code 0 |

### Écart et explication

- **50 relevés normaux : la prédiction est juste.** La formule donne 1,5 × 26 / 76 = 0,513 > 0,5, et pour k = 25, 37,5 / 75 = 0,500, ce qui n'est pas strictement supérieur à 0,5. La mesure confirme : 0,52 (alarme) pour k = 26, 0,49 (pas d'alarme) pour k = 25.
- **D'où vient l'écart entre formule et mesure (0,513 contre 0,52, 0,500 contre 0,49) ?** La formule suppose que les relevés normaux valent en moyenne exactement 59,8 °C, les chauds exactement 74,8 °C, et que l'écart-type vaut 10. En réalité, ce sont des **échantillons tirés au hasard** : les 50 normaux (graine 1) font 59,64 °C, les chauds (graine 2) entre 74,87 et 75,21 °C selon k, et l'écart-type d'entraînement est 9,995. Chaque petit morceau d'échantillon pousse l'écart d'un ou deux centièmes, ce qui suffit à basculer autour d'une limite comme 0,5.
- **500 relevés normaux : la prédiction (k > 250) est fausse de 7.** Il en faut 258, pas 251. Le biais des relevés normaux (59,64 °C, soit 0,16 °C ou environ 0,016 écart-type sous la moyenne d'entraînement) est le même dans les deux cas, mais chaque relevé chaud ajouté fait monter l'écart d'environ 0,013 avec 50 normaux contre environ 0,0013 avec 500 : il faut donc environ 1 relevé de plus pour le compenser dans le premier cas, et une dizaine dans le second (258 au lieu de 251). (Avec les moyennes réelles : (500 × 59,64 + k × 74,88) / (500 + k) doit dépasser 59,80 + 0,5 × 9,995 = 64,80, d'où k > 256 environ, cohérent avec les 258 mesurés.) Entre 255 et 257, l'écart affiché est 0,50 mais le code de sortie reste 0 : l'affichage est arrondi, la comparaison se fait sur la valeur exacte.
- **Conclusion.** `drift` compare la moyenne de **tout** le journal : plus il y a d'historique normal, plus il faut de relevés anormaux pour déclencher l'alarme. Avec 50 relevés normaux, 26 relevés chauds suffisent ; avec 500, il en faut 258, soit plus d'un tiers du journal. Une machine qui tourne depuis longtemps sans problème mettrait donc très longtemps à déclencher l'alarme : il faut regarder une **fenêtre récente** (exercice 3) plutôt que tout le journal.

## Exercice 3 · Une fenêtre récente

### Prédiction

> tout le journal < --last 100 < --last 50 < --last 30 (plus la fenêtre est
> petite, plus la part de relevés chauds est grande).

### Sorties

**Code ajouté** dans `maintai/drift.py` (fonction `main`) :

```python
    p.add_argument("--last", type=int, default=None, metavar="N",
                   help="ne comparer que les N derniers relevés reçus (par défaut : tout le journal)")
    ...
    current = load_predictions(settings.predictions_log)
    if args.last is not None:
        if args.last < 1:
            p.error("--last doit être un entier positif")
        current = current.tail(args.last)       # le journal est dans l'ordre d'arrivée
```

La fenêtre est appliquée **avant** la règle des 30 relevés minimum (`MIN_ROWS`) : `--last 20` répond donc « il en faut au moins 30 pour juger ».

**Test ajouté** dans `tests/test_monitoring.py` :

```python
def test_drift_last_only_looks_at_the_most_recent_readings(settings_env, capsys):
    log = settings_env / "logs" / "predictions.jsonl"
    log.parent.mkdir(exist_ok=True)
    normal = make_dataset(200, seed=1)
    hot = make_dataset(40, seed=2)
    hot["temperature_c"] += 15                          # les 40 derniers relevés : 15 °C de plus
    lines = normal.to_json(orient="records", lines=True) + hot.to_json(orient="records", lines=True)
    log.write_text(lines, encoding="utf-8")
    assert drift_main() == 0                            # dilués dans 240 relevés : pas d'alarme
    assert capsys.readouterr().out.startswith("240 relevés reçus")
    assert drift_main(["--last", "40"]) == 1            # seuls les 40 derniers : alarme
    assert capsys.readouterr().out.startswith("40 relevés reçus")
    log.unlink()
```

(Le texte affiché est vérifié séparément après chaque appel : « 40 relevés reçus » est contenu dans « 240 relevés reçus », un seul `in` sur toute la sortie aurait laissé passer une option `--last` sans effet.)

```
$ python -m pytest tests/test_monitoring.py -v
tests/test_monitoring.py::test_each_request_is_logged_with_its_status_and_duration PASSED [ 14%]
tests/test_monitoring.py::test_stats_count_requests_and_server_errors PASSED [ 28%]
tests/test_monitoring.py::test_each_prediction_is_written_to_the_log PASSED [ 42%]
tests/test_monitoring.py::test_mean_shift_is_zero_on_the_same_data PASSED [ 57%]
tests/test_monitoring.py::test_hotter_machines_drift_on_temperature_only PASSED [ 71%]
tests/test_monitoring.py::test_drift_command_exit_code PASSED            [ 85%]
tests/test_monitoring.py::test_drift_last_only_looks_at_the_most_recent_readings PASSED [100%]
================== 7 passed, 3 warnings in 68.75s (0:01:08) ===================
$ python -m pytest
============ 1 failed, 50 passed, 4 warnings in 130.33s (0:02:10) =============
$ python -m pytest -q tests/test_ci.py
FAILED tests/test_ci.py::test_workflow_works_in_the_project_folder - Assertio...
1 failed, 5 passed in 1.00s
```

Le seul échec reste `test_workflow_works_in_the_project_folder` (attendu : le `ci.yml` vise `tp/TP7`) ; il y a un test de plus qu'à la mise en place (50 passés au lieu de 49).

**Mesures** (journal vidé, API locale, 200 relevés normaux puis 40 relevés chauds, comme dans le test) :

```
$ python -m maintai.simulate --key demo123 --n 200
200 relevés envoyés à http://localhost:8000 : 26 alertes
$ python -m maintai.simulate --key demo123 --n 40 --hotter 15 --seed 2
40 relevés envoyés à http://localhost:8000 : 13 alertes
$ python -m maintai.drift 
240 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.21   ok
  vibration_mm_s   écart  0.02   ok
  load_pct         écart  0.10   ok
  runtime_hours    écart  0.04   ok
Pas de dérive.
(code de sortie : 0)
$ python -m maintai.drift --last 100
100 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.59   DÉRIVE
  vibration_mm_s   écart  0.00   ok
  load_pct         écart  0.16   ok
  runtime_hours    écart  0.07   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
(code de sortie : 1)
$ python -m maintai.drift --last 50
50 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.19   DÉRIVE
  vibration_mm_s   écart  0.15   ok
  load_pct         écart  0.17   ok
  runtime_hours    écart  0.13   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
(code de sortie : 1)
$ python -m maintai.drift --last 30
30 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.53   DÉRIVE
  vibration_mm_s   écart  0.07   ok
  load_pct         écart  0.05   ok
  runtime_hours    écart  0.09   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
(code de sortie : 1)
```

| Fenêtre | Relevés chauds / total | Écart prévu (1,5 × part chaude) | Écart mesuré (`temperature_c`) | Alarme |
|---|---|---|---|---|
| tout le journal | 40 / 240 | 0,25 | **0,21** | non (code 0) |
| `--last 100` | 40 / 100 | 0,60 | **0,59** | oui (code 1) |
| `--last 50` | 40 / 50 | 1,20 | **1,19** | oui (code 1) |
| `--last 30` | 30 / 30 | 1,50 | **1,53** | oui (code 1) |

### Écart et explication

- **Le classement prédit est exactement celui mesuré** : 0,21 < 0,59 < 1,19 < 1,53. Plus la fenêtre est petite, plus la part de relevés chauds est grande, et l'écart suit presque la formule 1,5 × (part de relevés chauds). Le petit écart sur tout le journal (0,21 au lieu de 0,25) vient, comme à l'exercice 2, des relevés normaux un peu plus froids que la moyenne d'entraînement.
- **Ce qu'on paie avec une petite fenêtre** : les variables qui n'ont **pas** changé bougent davantage. `vibration_mm_s` passe de 0,02 (240 relevés) à 0,15 (50 relevés), `runtime_hours` de 0,04 à 0,13 : la moyenne de 30 ou 50 relevés est plus bruitée (son écart-type vaut environ σ/√N : 0,18 σ pour N = 30, 0,06 σ pour N = 240). Ici le bruit reste loin de 0,5, mais il s'en rapproche à mesure que N diminue.

**(c) Une machine envoie un relevé par minute : quel N ?**

**Notre choix : N = 60, soit la dernière heure.**

- **Argument pour une petite fenêtre : la réactivité.** Avec N = 60, une machine passée à +15 °C déclenche l'alarme dès que plus d'un tiers de la fenêtre est chaud (1,5 × 21/60 ≈ 0,53), soit environ **21 minutes** après le début du problème. Sur tout le journal, après une semaine de fonctionnement normal (10 080 relevés), il faudrait k > 10 080 / 2 (1,5 k / (10 080 + k) > 0,5), soit plus de 5 000 minutes chaudes, environ **3 jours et demi** : l'alarme arriverait après la panne.
- **Argument pour une grande fenêtre : la stabilité.** Une petite fenêtre suit chaque à-coup : avec N = 30, la moyenne d'un fonctionnement normal fluctue déjà de ±0,18 σ par simple hasard, et un démarrage à froid ou un pic de charge d'une demi-heure suffirait à déclencher une fausse alarme. Elle ne peut pas non plus descendre sous 30 relevés (`MIN_ROWS`). Une grande fenêtre ne réagit qu'aux changements qui durent.
- N = 60 est un compromis : au-dessus du minimum de 30, bruit de l'ordre de 0,13 σ (loin de la limite 0,5), et une alarme en une vingtaine de minutes. Si l'on préférait éviter toute fausse alarme liée aux cycles de la journée, on irait vers 240 (4 heures), au prix d'environ 80 minutes de délai.

## Exercice 4 · Quelle version tourne ?

### Prédiction

> test_health échouera, car il compare la réponse exacte et la clé version
> est en plus. Après le retour à v0.5.0 : {"status": "ok", "model_loaded": true},
> sans version.

Note : lors d'une première tentative, test_health avait déjà été lancé avant cette prédiction.

### Sorties

**1. Le champ `version` dans `GET /health`** (`maintai/api/schemas.py` et `maintai/api/main.py`) :

```python
class HealthOut(BaseModel):
    status: str
    model_loaded: bool
    version: str                       # la version du code qui tourne (maintai.__version__)
```

```python
@app.get("/health", response_model=HealthOut)
def health() -> HealthOut:
    return HealthOut(status="ok", model_loaded=state.get("predictor") is not None, version=__version__)
```

`python -m pytest` juste après (version encore à 0.5.0) :

```
_________________________________ test_health _________________________________
>       assert r.json() == {"status": "ok", "model_loaded": True}
E       AssertionError: assert {'status': 'o...ion': '0.5.0'} == {'status': 'o...loaded': True}
E         
E         Omitting 2 identical items, use -vv to show
E         Left contains 1 more item:
E         {'version': '0.5.0'}
E         Use -v to get more diff
FAILED tests/test_api.py::test_health - AssertionError: assert {'status': 'o....
FAILED tests/test_ci.py::test_workflow_works_in_the_project_folder - Assertio...
================== 2 failed, 49 passed in 126.39s (0:02:06) ===================
```

**Décision : on garde le champ et on change le test.** Le test est corrigé dans `tests/test_api.py` :

```python
from maintai import __version__
...
def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    # Le contrat complet de /health ; la version vient du code, pour ne pas modifier ce test à chaque version
    assert r.json() == {"status": "ok", "model_loaded": True, "version": __version__}
```

**2. `__version__ = "0.5.2"`** dans `maintai/__init__.py`. Un second test échoue alors, parce que la version déclarée par le paquet installé (lue dans `__version__` au moment du `pip install -e .`) est restée à 0.5.0 :

```
FAILED tests/test_ci.py::test_workflow_works_in_the_project_folder - Assertio...
FAILED tests/test_package.py::test_installed_version_matches_the_code - Asser...
================== 2 failed, 49 passed in 120.93s (0:02:00) ===================
$ ruff check maintai tests ui
All checks passed!
```

Après `python -m pip install -e .` (réinstallation, pas de modification de code) :

```
Version: 0.5.2
Editable project location: C:\Users\pc\Desktop\classification-des-reclamations-clients\solution
$ python -m pytest -q tests/test_package.py
2 passed in 0.40s
```

`tests/test_api.py` seul : `7 passed in 81.60s (0:01:21)`. `ruff check maintai tests ui` : `All checks passed!`.

**3. Docker, en local uniquement** (aucun `docker push`, aucun tag Git ; non poussé : à faire avec le groupe). L'API locale des exercices 2 et 3 a été arrêtée pour libérer le port 8000.

```
$ docker build -t maintai:0.5.0 tp/TP7
#11 unpacking to docker.io/library/maintai:0.5.0
#11 unpacking to docker.io/library/maintai:0.5.0 26.7s done
#11 DONE 138.5s
$ docker build -t maintai:0.5.2 solution
#11 unpacking to docker.io/library/maintai:0.5.2
#11 unpacking to docker.io/library/maintai:0.5.2 0.2s done
#11 DONE 1.1s
$ docker images maintai
REPOSITORY   TAG       IMAGE ID       CREATED         SIZE
maintai      0.5.2     773d828c47c8   3 seconds ago   1.13GB
maintai      0.5.0     95742775c912   2 minutes ago   1.13GB
maintai      0.4.0     9d8099398736   2 weeks ago     1.13GB
```

Déploiement avec le fichier prévu pour ça, `deploy/compose.yaml` (l'image est choisie par `MAINTAI_IMAGE`), lancé depuis `solution/` pour utiliser ses `models/`, `data/`, `logs/` et `.env` :

```
$ MAINTAI_IMAGE=maintai:0.5.2 docker compose -p maintai-exos -f deploy/compose.yaml --project-directory . up -d
 Network maintai-exos_default Created 
 Container maintai-exos-api-1 Started 
 Container maintai-exos-ui-1 Started 
$ curl -s http://localhost:8000/health
{"status":"ok","model_loaded":true,"version":"0.5.2"}
$ docker compose ps
NAME                 IMAGE           COMMAND                  SERVICE   CREATED          STATUS         PORTS
maintai-exos-api-1   maintai:0.5.2   "uvicorn maintai.api…"   api       10 seconds ago   Up 8 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
maintai-exos-ui-1    maintai:0.5.2   "python -m streamlit…"   ui        9 seconds ago    Up 7 seconds   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

Retour arrière : on change seulement l'image, et on relance.

```
$ MAINTAI_IMAGE=maintai:0.5.0 docker compose -p maintai-exos -f deploy/compose.yaml --project-directory . up -d
 Container maintai-exos-api-1 Recreated 
 Container maintai-exos-ui-1 Recreated 
 Container maintai-exos-api-1 Started 
 Container maintai-exos-ui-1 Started 
$ curl -s http://localhost:8000/health
{"status":"ok","model_loaded":true}
$ docker compose ps
NAME                 IMAGE           COMMAND                  SERVICE   CREATED          STATUS         PORTS
maintai-exos-api-1   maintai:0.5.0   "uvicorn maintai.api…"   api       12 seconds ago   Up 8 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
maintai-exos-ui-1    maintai:0.5.0   "python -m streamlit…"   ui        10 seconds ago   Up 7 seconds   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

(Sorties de `up -d` abrégées : seules les lignes de création et de démarrage sont gardées.)

### Écart et explication

- **Les deux prédictions sont justes.** `test_health` échoue parce qu'il compare la réponse **entière** avec `==` : la clé `version` en plus suffit (« Left contains 1 more item: {'version': '0.5.0'} »). Après le retour arrière, `/health` répond `{"status":"ok","model_loaded":true}`, sans `version` : l'image 0.5.0 a été construite depuis `tp/TP7`, dont le code ne connaît pas ce champ. Son **absence** est d'ailleurs l'information : on sait qu'on tourne sur une version antérieure à 0.5.2.
- **Ce que nous n'avions pas prévu : l'échec de `test_installed_version_matches_the_code`.** Ce test compare deux versions : celle **lue dans le code** (`maintai.__version__`, passé à 0.5.2) et celle des **métadonnées du paquet installé** (`importlib.metadata.version("maintai")`). Les métadonnées sont écrites une seule fois, au moment du `pip install -e .` (dans `pyproject.toml`, `version = {attr = "maintai.__version__"}`) : elles disaient encore 0.5.0. Il faut donc **réinstaller le paquet** (`python -m pip install -e .`) après chaque changement de version ; ensuite le test passe (`2 passed`). C'est exactement le genre d'écart (« quelle version tourne vraiment ? ») que le champ `version` de `/health` sert à rendre visible.
- **(c) Changer le test ou renoncer au champ ? On change le test.** Ajouter un champ ne casse aucun client : un client JSON lit les clés qu'il connaît et ignore les autres. Le test était trop strict sur ce point, mais sa stricte égalité a un intérêt : elle oblige à décider consciemment de tout changement du contrat de `/health`. On la garde donc, avec la version lue dans le code (`__version__`) pour ne pas devoir modifier le test à chaque version. Renoncer au champ, ce serait renoncer à savoir quelle version tourne : la question de l'exercice.
- **(c) Quel client casserait si l'on renommait `status` ?** Nous avons cherché dans le code ce qui lit la réponse de `/health` :
  - `web/index.html` (TP2) n'appelle pas `/health` : il n'appelle que `/v1/predict`, et le seul `status` qu'il lit est `resp.status`, le **code HTTP** de la réponse, pas le champ JSON. Il ne casserait pas.
  - `maintai/client.py` (TP3) a une méthode `health()` qui fait `r.raise_for_status()` puis `return r.json()` : elle ne lit pas `status` elle-même, elle rend le dictionnaire tel quel. C'est donc **le client TP3** qui serait touché : tout code qui fait `api.health()["status"]` (un script de surveillance, l'interface, un test) lèverait une `KeyError` après le renommage. Aucun appelant de `health()` n'existe aujourd'hui dans `solution/`, mais c'est l'interface publique offerte aux utilisateurs du client.
  - Dans le dépôt, le seul code qui lit vraiment le champ `status` est `test_health`, qui échouerait aussi. Renommer un champ est un changement **incompatible** (il demanderait une version majeure ou une période où les deux noms coexistent) ; ajouter un champ ne l'est pas.

## Exercice 5 · Un test de fumée pour l'image

### Prédiction

> un mauvais module dans le CMD du Dockerfile (maintai.main:app) ; un paquet
> absent de requirements-docker.txt (ou un modèle mal monté : model_loaded false).

### Sorties

**1. L'étape ajoutée au job `image`, juste après `docker build`.** Elle se trouvait dans `ci_exercice5.yml`, dans la copie de travail : c'est une copie du `ci.yml` de la racine avec le test de fumée ; le `.github/workflows/ci.yml` du dépôt a été restauré (`git restore`) et n'est pas modifié. Non poussé : le run GitHub Actions est à faire avec le groupe.

```diff
       - uses: actions/checkout@v5
       - run: docker build -t maintai:ci .
+      - uses: actions/download-artifact@v8     # le modèle et les données produits par le job test
+        with:
+          name: maintai-modele
+          path: tp/TP7
+      - name: Test de fumée de l'image
+        run: |
+          docker run -d --name smoke -p 8000:8000 -e MAINTAI_API_KEY=smoke \
+            -v "$PWD/models:/app/models:ro" -v "$PWD/data:/app/data:ro" maintai:ci
+          for i in $(seq 1 30); do
+            curl -sf http://localhost:8000/health && break
+            sleep 1
+          done
+          echo
+          curl -sf http://localhost:8000/health | tee health.json
+          echo
+          grep -q '"model_loaded":true' health.json
+          curl -sf -X POST http://localhost:8000/v1/predict \
+            -H "X-API-Key: smoke" -H "Content-Type: application/json" \
+            -d '{"temperature_c": 60.0, "vibration_mm_s": 2.0, "load_pct": 50.0, "runtime_hours": 5000}'
+          echo
+      - name: Journal du conteneur (si le test de fumée échoue)
+        if: failure()
+        run: docker logs smoke
       - name: Publier l'image (tags v* seulement)
```

Le job `test` envoie `tp/TP7/models/` et `tp/TP7/data/sensors.csv` dans l'artefact (dossier commun : `tp/TP7`) ; les retélécharger dans `tp/TP7` les remet donc à leur place, et `$PWD` vaut `tp/TP7` grâce à `defaults.run.working-directory`. L'étape est placée **avant** la publication : une image qui ne démarre pas n'est jamais poussée sur ghcr.io. Les étapes de `run:` s'exécutent avec `bash -e` : le `grep -q` ou le `curl -f` qui échoue arrête l'étape, et la CI devient rouge.

Le fichier se lit toujours :

```
$ python -m pytest -q tests/test_ci.py
FAILED tests/test_ci.py::test_workflow_works_in_the_project_folder - Assertio...
1 failed, 5 passed in 0.98s
```

(seul l'échec habituel : le `ci.yml` vise `tp/TP7`, pas `solution/`.)

**Répétition locale du même script** (image `maintai:0.5.2`, dossiers de `solution/`), avant de compter sur GitHub. Premier essai, avec `$PWD` de Git Bash (`/c/Users/...`) :

```
36eed1f0deae22474c4a46b71cd6356a7e33ce7cf9c72669b22de67b1cc116df
{"status":"ok","model_loaded":false,"version":"0.5.2"}
{"status":"ok","model_loaded":false,"version":"0.5.2"}
(code de sortie : 1)
```

Le test de fumée a fait son travail : le service répond, mais **sans modèle**. Sous Windows, Docker n'a pas monté le chemin `/c/Users/...` fourni par Git Bash ; le `grep -q '"model_loaded":true'` échoue et arrête tout. (Sur le runner Linux de GitHub, `$PWD` est un chemin Linux normal.) Second essai avec le chemin Windows (`pwd -W`) :

```
34d3572e7dac01d6bdd20816465e54b7c55a07b9877c7f03ff301034b04ee38d
{"status":"ok","model_loaded":true,"version":"0.5.2"}
{"status":"ok","model_loaded":true,"version":"0.5.2"}
{"failure_probability":0.0027,"alert":false,"threshold":0.3,"model_version":"2026-11-30T10:58:15Z"}
(code de sortie : 0)
```

Chronométrage d'une répétition (du `docker run` à la réponse de la prédiction) :

```
test de fumée OK (essais /health : 7)
durée : 9.7 s
```

**3. Image cassée : `maintai.main:app` au lieu de `maintai.api.main:app`** dans le `Dockerfile` de la copie de travail.

```
CMD ["uvicorn", "maintai.main:app", "--host", "0.0.0.0", "--port", "8000"]
$ python -m pytest
FAILED tests/test_ci.py::test_workflow_works_in_the_project_folder - Assertio...
================== 1 failed, 50 passed in 103.07s (0:01:43) ===================
$ docker build -t maintai:smoke solution
#11 naming to docker.io/library/maintai:smoke done
#11 unpacking to docker.io/library/maintai:smoke 0.0s done
#11 DONE 0.3s
$ docker run --rm -p 8001:8000 maintai:smoke
ERROR:    Error loading ASGI app. Could not import module "maintai.main".
(code de sortie : 3)
```

pytest reste vert (seul l'échec habituel), la construction réussit, et l'image meurt dès son lancement. Dockerfile restauré ensuite (copie de l'original), puis vérifié :

```
25:CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
identique au Dockerfile de tp/TP7
image maintai:smoke supprimée
```

### Écart et explication

- **(a) Deux erreurs que les tests laissent passer** — nos deux prédictions se sont produites pour de vrai :
  1. **Un mauvais module dans le `CMD` du Dockerfile** (`maintai.main:app`) : 50 tests verts, `docker build` réussi, mais le conteneur s'arrête aussitôt avec `Could not import module "maintai.main"`.
  2. **Un modèle mal monté** : l'API démarre et `/health` répond `200`, mais avec `"model_loaded":false` ; chaque prédiction échouerait. Nous l'avons rencontré sans le vouloir, avec un chemin de volume que Docker n'a pas compris.
  Un paquet absent de `requirements-docker.txt` (notre autre prédiction) entre dans la même famille : les tests tournent avec `requirements.txt` sur le runner, pas dans l'image. Nous ne l'avons pas provoqué.
- **(c) Pourquoi pytest ne voit-il rien ?** pytest teste le **code Python** dans le venv du PC ou du runner : il importe `maintai.api.main` directement et ne lit jamais le Dockerfile pour l'exécuter. Le `CMD`, les bibliothèques installées dans l'image, les dossiers montés et les variables d'environnement n'existent qu'au **lancement du conteneur**. Seul un test qui lance l'image, comme celui-ci, peut les vérifier.
- **(c) Ce que coûte l'étape** : sur notre PC, environ **10 s** (9,7 s mesurées, 7 essais de `/health` avant la réponse), plus le téléchargement de l'artefact, à mesurer sur GitHub. Au pire, si l'API ne répond jamais, la boucle ajoute 30 s avant l'échec. Il y a aussi un coût en maintenance : un script de plus à faire évoluer avec l'API (la route, la clé, le format du relevé).
- **(c) Cela vaut-il la peine ? Oui.** Pour une dizaine de secondes, l'étape protège exactement ce que la CI publie : sans elle, une image qui ne démarre pas pourrait être publiée sur ghcr.io le jour d'un tag `v*`, et on ne le découvrirait qu'au déploiement, en production. Et elle a déjà servi une fois : la répétition locale a détecté un modèle non monté.

## Exercice 6 · La requête la plus lente

### Prédiction

> le maximum sera loin de la moyenne ; la plus lente sera la première requête
> (chargement des modules).

### Sorties

**Code ajouté** dans `maintai/monitoring.py` (`RequestStats`) :

```python
        self.max_ms = 0.0            # la requête la plus lente depuis le démarrage
    ...
        self.max_ms = max(self.max_ms, ms)
    ...
            "max_latency_ms": round(self.max_ms, 1),
```

`/stats` renvoie `stats.summary()` : le champ y apparaît sans autre changement.

**Tests ajoutés** dans `tests/test_monitoring.py` :

```python
def test_stats_report_the_slowest_request():
    stats = RequestStats()
    for ms in (2, 3, 40, 2.5):
        stats.record(200, ms)
    summary = stats.summary()
    assert summary["mean_latency_ms"] == 11.9           # (2 + 3 + 40 + 2,5) / 4 = 11,875
    assert summary["max_latency_ms"] == 40              # une seule requête lente tire la moyenne vers le haut


def test_stats_endpoint_shows_the_max_latency(client):
    summary = client.get("/stats").json()
    assert summary["max_latency_ms"] >= summary["mean_latency_ms"]
```

```
$ python -m pytest -v tests/test_monitoring.py
tests/test_monitoring.py::test_stats_report_the_slowest_request PASSED   [ 33%]
tests/test_monitoring.py::test_stats_endpoint_shows_the_max_latency PASSED [ 44%]
======================== 9 passed in 70.78s (0:01:10) =========================
$ python -m pytest
FAILED tests/test_ci.py::test_workflow_works_in_the_project_folder - Assertio...
================== 1 failed, 52 passed in 115.79s (0:01:55) ===================
$ ruff check maintai tests ui
All checks passed!
```

**Mesure** : API relancée depuis `solution/` (`MAINTAI_API_KEY=demo123`, `python -m uvicorn maintai.api.main:app --port 8000`). On attend que le port soit ouvert **sans** envoyer de requête, pour que `/stats` ne compte que les 100 prédictions.

```
port 8000 à l'écoute après ~8 s (aucune requête envoyée avant simulate)
$ python -m maintai.simulate --key demo123 --n 100
100 relevés envoyés à http://localhost:8000 : 9 alertes
$ curl -s http://localhost:8000/stats
{"requests":100,"errors":0,"mean_latency_ms":18.1,"max_latency_ms":66.1,"by_status":{"200":100}}
```

Les 5 premières lignes `POST /v1/predict ... ms` du journal de l'API :

```
2026-12-07 15:28:43,890 INFO POST /v1/predict 200 66.1 ms
2026-12-07 15:28:43,925 INFO POST /v1/predict 200 25.9 ms
2026-12-07 15:28:43,977 INFO POST /v1/predict 200 42.5 ms
2026-12-07 15:28:44,028 INFO POST /v1/predict 200 39.9 ms
2026-12-07 15:28:44,051 INFO POST /v1/predict 200 16.7 ms
```

Tri des 100 lignes du journal (durée en ms, numéro de la requête) :

```
--- 5 plus lentes (ms, n° de requête)
66.1 1
49.7 89
46.0 83
42.5 3
39.9 4
--- 5 plus rapides
8.4 57
8.5 59
8.7 56
8.8 58
8.8 70
médiane = 15.1 ms ; p95 (95e valeur sur 100) = 34.2 ms ; moyenne sans la 1re = 17.6 ms
```

### Écart et explication

- **Le maximum est loin de la moyenne : prédiction juste.** 66,1 ms contre 18,1 ms, soit environ **3,7 fois** la moyenne ; la plus rapide prend 8,4 ms, donc la plus lente est presque **8 fois** plus longue. La médiane (15,1 ms) est même sous la moyenne : quelques requêtes lentes tirent la moyenne vers le haut, comme dans le test (une requête à 40 ms fait passer la moyenne de 2,5 à 11,9 ms).
- **La plus lente est la première : prédiction juste.** La requête n° 1 prend 66,1 ms, et les n° 3 et 4 sont aussi dans les 5 plus lentes : le service « chauffe » pendant les premières requêtes. Le modèle est pourtant chargé **au démarrage** (`lifespan`), pas à la première requête : ce n'est donc pas le chargement du modèle, plutôt tout ce qui se prépare au premier passage (premier appel du code de prédiction et de validation, ouverture du journal `predictions.jsonl`, premiers échanges réseau). Nous n'avons pas mesuré ces étapes séparément. **Ce que nous n'avions pas prévu** : la première n'est pas la seule lente. Les n° 89 (49,7 ms) et 83 (46,0 ms), en plein milieu, sont presque aussi lentes, sans cause visible dans le journal (le PC fait autre chose en même temps : antivirus, autres programmes). Même sans la première, la moyenne reste à 17,6 ms.
- **(c) Lequel des deux chiffres montre « parfois c'est lent » ?** Le **maximum**. La moyenne (18,1 ms) dit « en général, c'est rapide » et noie les requêtes lentes ; le maximum (66,1 ms) montre qu'au moins un client a attendu presque 4 fois plus.
- **(c) Pourquoi préfère-t-on un centile (p95) ?** Le maximum ne dépend que d'**une seule** requête : ici, la toute première, un cas qui ne se reproduit plus après. Une seule requête bizarre suffit à le faire exploser, et il ne peut que monter depuis le démarrage. Le p95 (34,2 ms ici, d'après le journal) dit : « 95 % des requêtes prennent moins de 34,2 ms ; 5 % des clients attendent plus ». Il est stable face à une requête isolée, mais il bouge si les lenteurs deviennent fréquentes : c'est ce qu'on veut surveiller.
- **(c) Que faut-il garder pour le calculer ?** **Toutes les durées** (ou au moins celles d'une fenêtre récente, comme `--last N` à l'exercice 3), pas seulement des compteurs. `RequestStats` ne garde aujourd'hui que le nombre de requêtes, la somme et le maximum : de quoi calculer une moyenne et un maximum, mais pas un centile, qui demande de **trier** les valeurs. On peut garder les N dernières durées en mémoire (une liste de taille fixe), ou relire le journal comme nous l'avons fait ici ; pour de très gros volumes, on garde un histogramme (le nombre de requêtes par tranche de durée), comme le fait Prometheus.


## Exercice 7 · Préproduction, puis production (trois PC)

### Prédiction

> je m'attends à un .env ou un models/ absent sur le serveur, ou un port déjà
> utilisé.

### Sorties

Rédaction seulement : l'exercice demande trois PC (production en v0.5.0, préproduction avec la nouvelle version, un troisième pour vérifier). **Non appliqué : à faire avec le groupe.** Dans les commandes, `PREPROD` et `PROD` sont les adresses IP des deux PC, et `<clé>` la valeur de `MAINTAI_API_KEY` dans leur `.env`.

**(a) Deux problèmes que la préproduction révèle et que la CI ne voit pas**

1. **La machine elle-même n'est pas prête** : le `.env` manque ou contient une autre clé, ou les dossiers `models/` et `data/` (l'artefact de la CI) ne sont pas copiés à côté de `deploy/compose.yaml`. L'API démarre quand même, mais `/health` répond `"model_loaded": false`, ou toutes les prédictions répondent `401`. La CI ne le voit pas : elle construit l'image et la teste avec **son** modèle et **sa** clé, pas avec les fichiers du serveur. (Nous avons eu exactement ce symptôme à l'exercice 5 avec un volume mal monté.)
2. **Le réseau entre les machines** : le port 8000 est déjà pris sur le PC (une ancienne API, un autre service), ou le pare-feu de Windows bloque les connexions entrantes, ou l'image publiée sur ghcr.io est privée et `docker compose pull` échoue sans `docker login`. Depuis le PC lui-même, `localhost` peut répondre alors que le troisième PC n'y arrive pas. La CI ne le voit pas : tout s'y passe sur une seule machine, en `localhost`.

**(b) Quatre critères mesurables.** Les critères 2 à 4 sont lancés **depuis le troisième PC** (celui qui vérifie) : ils testent aussi l'accès par le réseau.

| # | Commande | Résultat attendu |
|---|---|---|
| 1 | Sur le PC de préproduction : `docker compose ps` | Les services `api` et `ui` sont `Up`, avec l'image de la nouvelle version (colonne `IMAGE` : `ghcr.io/…/maintai:v0.5.2`), et le port `0.0.0.0:8000->8000/tcp`. |
| 2 | `curl -s http://PREPROD:8000/health` | `{"status":"ok","model_loaded":true,"version":"0.5.2"}` : la bonne version tourne et le modèle est chargé. |
| 3 | `curl -s -X POST http://PREPROD:8000/v1/predict -H "X-API-Key: <clé>" -H "Content-Type: application/json" -d '{"temperature_c": 60.0, "vibration_mm_s": 2.0, "load_pct": 50.0, "runtime_hours": 5000}'` | Code `200`, avec `failure_probability`, `alert`, `threshold` et `model_version`. La même commande sans la clé doit répondre `401`. |
| 4 | `python -m maintai.simulate --url http://PREPROD:8000 --key <clé> --n 100`, puis `curl -s http://PREPROD:8000/stats` | `"errors": 0`, `"by_status": {"200": 100}`, et `"max_latency_ms"` sous 500 ms (seuil à fixer par le groupe ; sur notre PC, en local, le maximum était de 66,1 ms et la moyenne de 18,1 ms à l'exercice 6). |

**Règle de décision** : on passe en production **seulement si les quatre critères sont remplis**. Sur le PC de production, on change `MAINTAI_IMAGE` dans le `.env` pour la nouvelle version, puis `docker compose up -d`, et on relance les critères 2 et 3 sur `PROD`. Si un seul critère échoue en préproduction, la production reste en v0.5.0 et on corrige la préproduction. Si un critère échoue après le passage, retour arrière : `MAINTAI_IMAGE` revient à v0.5.0, puis `docker compose up -d` (testé en local à l'exercice 4).

**Non réalisé : à faire avec le groupe (trois PC).**

### Écart et explication

- **Notre prédiction** (un `.env` ou un `models/` absent sur le serveur, ou un port déjà utilisé) correspond aux deux problèmes retenus en (a). Ce sont les mêmes familles de pannes : la configuration de la machine, et le réseau. Elles ne pourront être confirmées qu'avec les trois PC.
- **(c) La production a-t-elle été interrompue ? Non.** Toute la vérification se fait sur **un autre PC** (la préproduction), pendant que la production continue de servir v0.5.0. La bascule se fait ensuite sur le PC de production en changeant seulement `MAINTAI_IMAGE` dans son `.env`, puis `docker compose up -d` : pas de reconstruction, pas de copie de code. Seul instant sensible : `up -d` **recrée** les conteneurs (« Container maintai-exos-api-1 Recreated » à l'exercice 4), et l'API ne répond pas pendant son redémarrage. Nous n'avons pas mesuré cette durée ; pour la supprimer, il faudrait deux instances derrière un répartiteur de charge.
- **(c) Si le passage en production devenait automatique, ce serait quel « CD » ?** Le **déploiement continu** (*Continuous Deployment*) : chaque version qui passe la CI **et** les critères de préproduction part en production sans intervention humaine. Aujourd'hui, nous faisons de la **livraison continue** (*Continuous Delivery*) : la CI produit à chaque tag une image prête à déployer sur ghcr.io, mais un humain décide du passage en production.

## Exercice 8 · Enquête sur un incident

### Prédiction

> usure (température horaire qui monte progressivement) ; capteur défaillant
> (saut brutal sur une seule variable, les autres normales) ; changement d'usage
> la nuit (load_pct moyen plus haut la nuit).

### Sorties

`incident.jsonl` (300 relevés, un toutes les 5 minutes, du 24/11/2026 06:00 au 25/11/2026 06:55 UTC) a été copié sous le nom `predictions.jsonl` dans un dossier temporaire, et `MAINTAI_LOG_DIR` pointe vers ce dossier : le journal de l'API (`logs/` de la copie de travail) n'est pas touché.

```
MAINTAI_LOG_DIR=<dossier temporaire contenant predictions.jsonl>
$ python -m maintai.drift
300 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.04   ok
  vibration_mm_s   écart  0.66   DÉRIVE
  load_pct         écart  0.00   ok
  runtime_hours    écart  0.00   ok
Dérive sur : vibration_mm_s. Vérifiez les capteurs, puis réentraînez si besoin.
(code de sortie : 1)
$ python -m maintai.drift --last 60
60 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.11   ok
  vibration_mm_s   écart  1.75   DÉRIVE
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.11   ok
Dérive sur : vibration_mm_s. Vérifiez les capteurs, puis réentraînez si besoin.
(code de sortie : 1)
$ python -m maintai.drift --last 30
30 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.05   ok
  vibration_mm_s   écart  1.77   DÉRIVE
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.09   ok
Dérive sur : vibration_mm_s. Vérifiez les capteurs, puis réentraînez si besoin.
(code de sortie : 1)
```

**pandas, heure par heure** (`df.resample("1h", on="time")` : nombre de relevés, moyenne de chaque variable, part d'alertes) :

```
Entraînement : {'temperature_c': (np.float64(59.8), np.float64(10.0)), 'vibration_mm_s': (np.float64(3.0), np.float64(2.13)), 'load_pct': (np.float64(60.39), np.float64(23.4)), 'runtime_hours': (np.float64(10001.38), np.float64(5774.72))}
Période : 2026-11-24 06:00:00+00:00 -> 2026-11-25 06:55:00+00:00 | 300 relevés | 91 alertes au total
                           releves  temperature_c  vibration_mm_s  load_pct  runtime_hours  part_alertes
time
2026-11-24 06:00:00+00:00       12           61.8            2.69      55.8        12374.0          0.17
2026-11-24 07:00:00+00:00       12           59.3            3.32      63.3        12305.0          0.17
2026-11-24 08:00:00+00:00       12           55.7            3.00      70.8        10032.0          0.17
2026-11-24 09:00:00+00:00       12           58.2            3.51      51.4         8210.0          0.08
2026-11-24 10:00:00+00:00       12           62.0            2.79      64.6         9217.0          0.17
2026-11-24 11:00:00+00:00       12           61.4            2.87      61.9         8797.0          0.17
2026-11-24 12:00:00+00:00       12           62.3            3.25      64.2         9313.0          0.08
2026-11-24 13:00:00+00:00       12           61.8            2.66      61.1         8942.0          0.17
2026-11-24 14:00:00+00:00       12           58.7            2.61      52.6         8790.0          0.08
2026-11-24 15:00:00+00:00       12           62.4            2.77      58.1        11071.0          0.08
2026-11-24 16:00:00+00:00       12           58.1            2.64      67.1         9112.0          0.17
2026-11-24 17:00:00+00:00       12           61.1            2.02      47.1        12415.0          0.17
2026-11-24 18:00:00+00:00       12           59.8            3.78      50.9         8945.0          0.17
2026-11-24 19:00:00+00:00       12           63.8            3.73      55.6        10443.0          0.17
2026-11-24 20:00:00+00:00       12           60.3            4.08      67.5         7847.0          0.33
2026-11-24 21:00:00+00:00       12           56.4            6.59      66.0         7378.0          0.50
2026-11-24 22:00:00+00:00       12           59.8            6.36      60.3         7937.0          0.58
2026-11-24 23:00:00+00:00       12           61.1            6.25      64.4        11550.0          0.50
2026-11-25 00:00:00+00:00       12           57.5            5.56      68.9        10108.0          0.33
2026-11-25 01:00:00+00:00       12           59.5            5.82      58.4        11706.0          0.50
2026-11-25 02:00:00+00:00       12           61.8            6.57      68.0        10230.0          0.58
2026-11-25 03:00:00+00:00       12           64.6            6.09      57.2        10654.0          0.50
2026-11-25 04:00:00+00:00       12           58.5            7.05      55.4        10127.0          0.67
2026-11-25 05:00:00+00:00       12           62.3            6.27      54.0        10379.0          0.42
2026-11-25 06:00:00+00:00       12           57.1            7.62      65.5        11667.0          0.67
```

**Forme du changement**, relevé par relevé autour du saut, puis comparaison avant / après 20:30 :

```
 time  temperature_c  vibration_mm_s  load_pct  alert
19:30           65.6            1.71      37.4  False
19:35           65.4            1.84      53.6  False
19:40           62.0            2.31      39.0  False
19:45           61.7            2.45      89.4  False
19:50           45.0            9.96      42.3   True
19:55           58.3            3.14      33.0  False
20:00           52.5            0.25      83.7  False
20:05           61.3            0.83      80.9  False
20:10           55.3           10.83      88.2   True
20:15           66.2            5.65      74.2   True
20:20           68.2            7.17      53.3   True
20:25           63.1            0.16      58.0  False
20:30           63.2            2.88      64.4  False
20:35           60.9            5.35      67.7  False
20:40           55.5            5.40      95.6   True
20:45           58.4            1.29      41.2  False
20:50           55.0            4.52      81.5  False
20:55           63.9            4.57      21.4  False
21:00           60.1            7.41      35.2  False
21:05           65.8            4.75      95.6   True
21:10           46.7            5.99      40.1  False
21:15           68.9            5.00      60.9   True
21:20           52.4            7.06      93.3   True
21:25           52.7           10.50      72.4   True
avant 20:30 : 174 relevés | vibration moyenne 3.01, écart-type 2.00, min 0.16 | température 60.5 | charge 59.4 | part d'alertes 0.16
après 20:30 : 126 relevés | vibration moyenne 6.30, écart-type 2.64, min 1.29 | température 59.8 | charge 61.8 | part d'alertes 0.51
après le saut, 1re moitié : vibration 5.79 ; 2de moitié : 6.82
```

### Écart et explication

**Ce que montrent les chiffres.** Les alertes passent de 8 à 17 % par heure pendant la journée à 33 à 67 % la nuit (16 % avant 20:30, 51 % après). Une seule variable bouge : la **vibration**, qui passe d'environ 3,0 mm/s (la moyenne d'entraînement) à environ 6,3 mm/s, soit + 1,5 écart-type. `drift` le voit sur tout le journal (0,66), et bien plus nettement sur une fenêtre récente (1,75 avec `--last 60`, 1,77 avec `--last 30`) : c'est l'exercice 3 appliqué à un vrai cas.

**Nos trois explications, confrontées aux chiffres :**

- **Usure (« température horaire qui monte progressivement »)** : **non confirmée par la température.** Elle reste entre 55,7 et 64,6 °C heure par heure, autour de la moyenne d'entraînement (60,5 °C avant, 59,8 °C après), sans aucune montée.
- **Capteur défaillant (« saut brutal sur une seule variable, les autres normales »)** : **c'est celle que les chiffres confirment.** Une seule variable change (la vibration), la température, la charge et les heures de fonctionnement restent normales (`drift` : 0,04, 0,00 et 0,00), et le changement est rapide : la moyenne horaire, entre 2,0 et 3,5 mm/s de 6 h à 17 h, passe à 6,59 mm/s à 21 h, puis reste sur un palier.
- **Changement d'usage la nuit (« load_pct moyen plus haut la nuit »)** : **écartée.** La charge moyenne vaut 59,4 % avant et 61,8 % après, et les moyennes horaires de nuit (54 à 69 %) sont dans la même plage que celles de jour (47 à 71 %).

**Usure ou capteur ? Plutôt le capteur (ou sa fixation)**, avec une réserve :

- **Argument tiré de la forme du changement** : une usure fait monter la vibration **progressivement**, sur des jours ou des semaines. Ici, la vibration est stable toute la journée, puis double en 2 à 3 heures (3,78 à 18 h, 4,08 à 20 h, 6,59 à 21 h) et forme un **palier**. C'est la forme d'un événement : un capteur qui se desserre, un câble abîmé, un choc. **Réserve** : le palier n'est pas parfaitement plat (5,79 mm/s sur la première moitié de la nuit, 6,82 sur la seconde), ce qui reste compatible avec un défaut mécanique qui commence.
- **Argument tiré des autres capteurs** : une vraie dégradation mécanique assez forte pour doubler la vibration (roulement, balourd) s'accompagne en général d'un échauffement par frottement. Or la température ne bouge pas (60,5 puis 59,8 °C), et la charge non plus : rien d'autre que le capteur de vibration ne « voit » un problème.
- **Nuance importante** : la vibration remonte encore en fin de journal (7,05 mm/s à 04 h, 7,62 mm/s à 06 h), ce qui ne ressemble pas à un simple décalage figé du capteur. Surtout, un **défaut mécanique brutal** (une fixation de la machine qui se desserre, un balourd après la perte d'une pièce) ferait lui aussi monter **la vibration seule**, d'un coup, sans échauffement immédiat. La forme du changement et les autres capteurs rendent donc le capteur **plus probable**, mais ils ne permettent pas d'exclure un défaut mécanique.
- Les données seules ne permettent pas de trancher définitivement : il faut **vérifier le capteur et mesurer la vibration avec un appareil portable** avant de conclure.

**Note pour la maintenance (5 lignes) :**

> 1. **Quoi** : depuis la nuit du 24 au 25/11/2026, la vibration mesurée sur la machine a doublé (environ 3,0 → 6,3 mm/s en moyenne) et les alertes de MaintAI sont passées de 16 % à 51 % des relevés.
> 2. **Quand** : changement rapide entre 18 h et 21 h (UTC) le 24/11, puis palier toute la nuit, encore présent le 25/11 à 06:55.
> 3. **Quel capteur** : uniquement la vibration (`vibration_mm_s`) ; température (environ 60 °C), charge (environ 60 %) et heures de fonctionnement sont normales.
> 4. **Quoi vérifier, avant de conclure** : (a) le capteur de vibration, sa fixation et son câble ; **et** (b) la vibration réelle, mesurée avec un vibromètre portable à côté du capteur, car elle remonte encore en fin de nuit (7,6 mm/s à 06 h) et un défaut mécanique brutal (fixation desserrée, balourd) donnerait le même signal.
> 5. **Action** : si le vibromètre mesure environ 3 mm/s, réparer ou remplacer le capteur, sans arrêter la machine ; s'il confirme environ 6 mm/s, planifier une inspection mécanique (fixations de la machine, équilibrage, roulements). Dans les deux cas, ne pas réentraîner le modèle sur ces données.