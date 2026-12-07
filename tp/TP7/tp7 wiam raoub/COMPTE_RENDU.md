# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Membre :** Wiam RAOUB  ·  **Date :** 07/12/2026

> Ce document présente les étapes réalisées, les résultats obtenus et les décisions prises lors du TP7.

---

## 1. Mise en place (dans `tp/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml`, à la racine du dépôt. Le projet est dans `tp/TP7` (minuscule pour `tp` : `working-directory: tp/TP7` dans `ci.yml`, la casse compte sur le runner Linux).

Dernière ligne de `python -m pytest` après la mise en place :

```
8 failed, 42 passed, 4 warnings in 94.53s (0:01:34)
```

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
# A chaque tag v* (v0.5.0, v0.5.1...) : l'image est en plus publiee sur ghcr.io.

name: ci

on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:

defaults:
  run:
    working-directory: tp/TP7

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: tp/TP7/requirements.txt
      - run: pip install -r requirements.txt
      - run: pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      - run: python -m pytest
      - uses: actions/upload-artifact@v6
        with:
          name: maintai-modele
          path: |
            tp/TP7/models/
            tp/TP7/data/sensors.csv

  image:
    needs: test
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t maintai:ci .
      - name: Publier l'image (tags v* seulement)
        if: startsWith(github.ref, 'refs/tags/v')
        run: |
          IMAGE=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/maintai:${GITHUB_REF_NAME}
          echo "${{ secrets.GITHUB_TOKEN }}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
          docker tag maintai:ci "$IMAGE"
          docker push "$IMAGE"
          echo "Image publiee : $IMAGE"
```

Le premier run de la pull request :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | https://github.com/wiam1237/classification-des-reclamations-clients/actions/runs/46395897600 (pull request #9, commit `71921bb`) |
| durée | 1 min 32 s (10:00:34 → 10:02:06 UTC) |
| étape en échec | `python -m pytest` (job `test`) ; avant elle, installation, `pip install -e .`, `ruff check`, `maintai.dataset` et `maintai.train` sont vertes |
| étapes et job « skipped » | l'étape `actions/upload-artifact` (pas de modèle publié) et tout le job `image`, qui dépend de `test` (`needs: test`) |
| tests en échec (journal de l'étape rouge) | les 5 tests de `tests/test_monitoring.py` (sprint 2) : `test_each_request_is_logged_with_its_status_and_duration`, `test_stats_count_requests_and_server_errors`, `test_each_prediction_is_written_to_the_log`, `test_hotter_machines_drift_on_temperature_only`, `test_drift_command_exit_code` |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

Rien : aucun run ne démarre. GitHub ne lit les workflows que dans `.github/workflows/` à la racine du dépôt ; un `.github` placé dans un sous-dossier est un dossier ordinaire.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Parce que `main` doit toujours passer les tests : fusionner du rouge y introduit du code cassé que tout le groupe récupère, et un tag posé ensuite publierait une image non testée.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
api-1  | 2026-11-30 11:05:42,271 INFO POST /v1/predict 200 40.7 ms
api-1  | 2026-11-30 11:06:03,265 INFO POST /v1/predict 200 28.3 ms
api-1  | 2026-11-30 11:06:39,120 INFO GET /stats 200 22.5 ms
```

Réponse de `GET /stats` après vos essais :

```
{"requests":100,"errors":0,"mean_latency_ms":65.3,"by_status":{"200":100}}
```

(100 prédictions ; la requête `/stats` elle-même est comptée après sa réponse, elle n'apparaît donc pas encore.)

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `simulate --key demo123` | 50 relevés ; temperature_c 0.02, vibration_mm_s 0.06, load_pct 0.02, runtime_hours 0.12 : « Pas de dérive. » | 0 |
| puis plus chauds | `simulate --key demo123 --hotter 15 --seed 2` | 100 relevés ; **temperature_c 0.76 DÉRIVE**, vibration_mm_s 0.03, load_pct 0.04, runtime_hours 0.13 | 1 |

Le run de la pull request après le sprint 2 : lien, durée, résultat.

Premier essai : https://github.com/wiam1237/classification-des-reclamations-clients/actions/runs/46402403603 (commit `c211e8f`), 1 min 01 s, **rouge** : l'étape `ruff check` échoue (commentaires `# noqa: F401` devenus inutiles sur `import time` et sur l'import de `maintai.monitoring`, règles RUF100 et I001) ; pytest et le job `image` sont « skipped ». Correction : suppression des deux `# noqa` ; sur mon PC, `ruff check` → « All checks passed! » et `pytest` → 49 passed, 1 failed (le seul échec, `test_workflow_works_in_the_project_folder`, vient de la casse du dossier `tp7` sous Windows ; il passe sur GitHub). Run suivant, après le push de la correction (commit `bb7cd17`, suppression des `# noqa`) : la CI repasse au **vert** ; par exemple https://github.com/wiam1237/classification-des-reclamations-clients/actions/runs/46413250842 (commit `a8351cc`), 2 min 23 s (11:52:19 → 11:54:42 UTC), jobs `test` et `image` verts, artefact `maintai-modele` produit.

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

Tag `v0.5.0` posé sur `main` (commit `d782f4c`, fusion de la pull request #9) ; run du tag : https://github.com/wiam1237/classification-des-reclamations-clients/actions/runs/46415298481 **vert** en 2 min 47 s (12:05:44 → 12:08:31 UTC) : job `test` vert en 1 min 40 s avec l'artefact `maintai-modele`, puis job `image` vert, étape « Publier l'image » réussie. Nom de l'image, construit par `ci.yml` (propriétaire du dépôt en minuscules + nom du tag) :

```
ghcr.io/wiam1237/maintai:v0.5.0
```

Sur le PC de déploiement (prénom du membre : Wiam), sortie de `docker compose ps` :

```
NAME                    IMAGE                             COMMAND                  SERVICE   CREATED          STATUS          PORTS
test-containers-api-1   ghcr.io/wiam1237/maintai:v0.5.0   "uvicorn maintai.api…"   api       34 seconds ago   Up 32 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
test-containers-ui-1    ghcr.io/wiam1237/maintai:v0.5.0   "python -m streamlit…"   ui        34 seconds ago   Up 31 seconds   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

Dossier de déploiement : `Desktop\Test-CONTAINERS`, qui ne contient que `compose.yaml` et `.env.example` (copiés de `deploy/`), le `.env` et l'artefact `maintai-modele` dézippé (`models/`, `data/`). L'image (≈ 3 min de téléchargement) est tirée de ghcr.io, sans build. Depuis ce PC : `curl http://localhost:8000/health` → `{"status":"ok","model_loaded":true}`.

Incident rencontré : `Bind for 0.0.0.0:8000 failed: port is already allocated`, car les conteneurs du sprint 2 (`tp7-api-1`, `tp7-ui-1`) tournaient encore ; résolu par `docker stop tp7-api-1 tp7-ui-1`, puis `docker compose down` et `docker compose up -d` pour recréer l'API avec sa redirection de port.

Je ne disposais que d'un seul PC : les essais ont été faits depuis le PC de déploiement lui-même, en passant par son adresse réseau (192.168.1.37) et non par `localhost`, comme le ferait un autre PC du même Wi-Fi.

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://localhost:8000/health` | `{"status":"ok","model_loaded":true}` ; via `192.168.1.37`, l'API a répondu aux 50 requêtes de `simulate` |
| l'interface Streamlit | `http://192.168.1.37:8501` | conteneur `ui` démarré, port 8501 publié (`0.0.0.0:8501->8501/tcp`) ; pas de second PC pour l'ouvrir |
| `simulate --url ... --hotter 15` | `http://192.168.1.37:8000` (adresse réseau du PC de déploiement) | « 50 relevés envoyés à http://192.168.1.37:8000 : 16 alertes » |

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
50 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.48   DÉRIVE
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.12   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

Au sprint 2, le journal contenait d'abord 50 relevés normaux puis 50 relevés chauds : la moyenne des 100 relevés n'était décalée que d'environ +7,5 °C. Sur le PC de déploiement, le journal est neuf et ne contient que les relevés chauds : la moyenne est décalée de +15 °C, l'écart (en écarts-types) est donc environ deux fois plus grand : **1,48** ici contre **0,76** au sprint 2.

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `ghcr.io/wiam1237/maintai:v0.5.0` | 0.5.0 (image en service) | ≈ 3 min (premier téléchargement de l'image) |
| version 2 | `ghcr.io/wiam1237/maintai:v0.5.1` | non réalisé : le tag `v0.5.1` n'a pas été publié faute de temps | — |
| retour arrière | `ghcr.io/wiam1237/maintai:v0.5.0` | non réalisé (dépend de la version 2) | — |

Procédure qui serait suivie : passer `__version__` à `"0.5.1"` dans `maintai/__init__.py`, fusionner, taguer `v0.5.1` ; puis modifier la ligne `MAINTAI_IMAGE` du `.env`, puis `docker compose up -d` ; la version affichée dans `/docs` doit passer de 0.5.0 à 0.5.1, puis revenir à 0.5.0.

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut : Docker Desktop, le dossier `deploy` (`compose.yaml`, `.env` écrit à la main avec `MAINTAI_IMAGE` et la clé), et l'artefact `maintai-modele` dézippé (`models/` et `data/`). Il n'y a **pas** : Python, le code source, Git, les tests, ni de build : l'image est tirée de ghcr.io.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

Une page au plus. Complétez le tableau avec la démonstration et vos lectures.

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | PC des membres, runners GitHub, n'importe quel PC avec Docker | Cluster Kubernetes (sur site ou cloud) | Cloud Microsoft Azure (espace de travail Azure ML) |
| Ce qu'il faut installer ou payer | Outils libres ; GitHub gratuit pour un dépôt public | Kubernetes + Kubeflow à installer et administrer ; coût des machines du cluster | Abonnement Azure, paiement à l'usage (calcul, stockage, points de terminaison) |
| Suivi des expériences | MLflow (paramètres, métriques, modèles) ; DVC pour les données | Kubeflow Pipelines (métadonnées, artefacts) ; Katib pour les hyperparamètres | Intégré (jobs, métriques, registre de modèles ; compatible MLflow) |
| Pipeline d'entraînement planifié | À la main ou par une tâche planifiée GitHub Actions (`schedule`) | Kubeflow Pipelines, planifiables (récurrences) | Pipelines Azure ML avec planifications |
| Mise en service du modèle | Image Docker publiée sur ghcr.io, `docker compose` sur un PC | KServe sur Kubernetes (montée en charge automatique) | Points de terminaison en ligne / batch gérés |
| Surveillance | `/health`, `/stats`, journal des prédictions, `maintai.drift` écrits à la main | Prometheus/Grafana à ajouter ; outils de dérive tiers | Azure Monitor / Application Insights, surveillance de modèle intégrée |
| Quand ça vaut la complexité | Petite équipe, un modèle, peu de trafic : c'est notre cas | Beaucoup de modèles et d'entraînements lourds, équipe capable d'opérer Kubernetes | Organisation déjà sur Azure, besoin de service géré, de sécurité et de conformité sans administrer d'infrastructure |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Notre chaîne actuelle : un seul modèle, quelques relevés, aucun budget cloud ; elle couvre déjà tests, suivi, publication et retour arrière. Nous changerions d'avis si MaintAI devait servir de nombreux sites en continu (montée en charge, haute disponibilité), réentraîner régulièrement plusieurs modèles, ou si l'entreprise utilisait déjà Azure : Azure ML pour un service géré, Kubeflow seulement si une équipe sait déjà opérer Kubernetes.

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

L'image est construite et publiée sur ghcr.io par GitHub Actions pour chaque tag `v*`, après des tests verts, et le modèle arrive par l'artefact `maintai-modele` du même run. Pour revenir en arrière, on remet l'ancien tag dans `MAINTAI_IMAGE` du `.env` et on relance `docker compose up -d`.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   Elle vérifie, sur une machine neuve, que le projet s'installe, respecte le style (ruff), que le modèle s'entraîne, que les tests passent et que l'image se construit. Elle ne vérifie pas ce que les tests ne couvrent pas, ni la qualité réelle des prédictions en service, ni le déploiement, ni la dérive des données réelles.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Un tag est une décision explicite de livrer une version : chaque image publiée correspond à une version nommée, testée et traçable, et on peut y revenir. Publier à chaque push remplirait le registre d'images intermédiaires sans signification.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   Du jeton `secrets.GITHUB_TOKEN`, créé automatiquement par GitHub pour chaque run et valable uniquement pendant ce run ; `permissions: packages: write` l'autorise à publier.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   Le troisième, la surveillance du modèle : le journal des prédictions et `python -m maintai.drift`, qui montrent que les entrées ne ressemblent plus aux données d'entraînement. `/health` ne dit que « le service répond » ; `/stats` ne voit que les codes et les durées.

## 8. Le rendu Git

- Lien de la pull request : https://github.com/wiam1237/classification-des-reclamations-clients/pull/9 (`tp7` → `main`, « TP7 : starter »), **fusionnée** (commit `d782f4c`)
- La CI est verte sur la pull request : oui (runs verts depuis le commit `bb7cd17`, par exemple https://github.com/wiam1237/classification-des-reclamations-clients/actions/runs/46413250842)
- Mes fichiers : `tp/TP7/TP7_ERREYYADI_OUIAM/` (compte rendu, ADR 006, copies de `main.py` et `drift.py`)
- Le tag `tp7` existe sur GitHub : non (il sera posé après la fusion de la pull request verte)
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? non (ils sont dans `tp/TP7/.gitignore`)

## 9. Ce qui reste flou

La casse des dossiers : sous Windows, `tp/tp7` et `tp/TP7` sont le même dossier, alors que sur le runner Linux de GitHub ce sont deux chemins différents ; un `working-directory` mal écrit ne se voit donc que sur GitHub. Et le lien entre l'image publiée et le modèle : ils arrivent séparément (ghcr.io et l'artefact), comment être sûr qu'on ne mélange pas deux versions ?