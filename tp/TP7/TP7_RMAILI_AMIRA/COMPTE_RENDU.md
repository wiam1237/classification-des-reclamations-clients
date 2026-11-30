# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :**2 ·  **Membres :** rmaili amira , ·  **Date :** 30/11/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP7.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
>
> Les passages « À COMPLÉTER » dépendent d'étapes pas encore faites (déploiement chez un camarade, dérive sur le PC). Ne rien inventer : coller les vraies sorties.

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml`, à la racine du dépôt (GitHub ne lit les workflows qu'à cet endroit). Le projet est dans le dossier `tp/TP7` : la casse compte sur la machine Linux de GitHub, donc `working-directory` vaut `tp/TP7` (et non `TP/TP7`).

Dernière ligne de `python -m pytest` après la mise en place :

```
============= 9 failed, 41 passed, 6 warnings in 63.65s (0:01:03) =============
```

(9 échecs et non 8 : le test `test_workflow_works_in_the_project_folder` attend `tp/TP7` dans `ci.yml`, qui contenait encore `TP/TP7`. Corrigé ensuite.)

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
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

Le premier run de la pull request (celui où seul le sprint 1 est fait) :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | https://github.com/wiam1237/classification-des-reclamations-clients/pull/9 (run à retrouver dans l'onglet Actions, À COMPLÉTER avec le lien exact) |
| durée | 1 min 29 s |
| étape en échec | `Run python -m pytest` (les étapes avant, dont `ruff check`, sont vertes) |
| étapes et job « skipped » | étape `Run actions/upload-artifact@v6` et `Post Run actions/setup-python@v6` ; job `image` entier (il dépend de `test` via `needs`) |
| tests en échec (journal de l'étape rouge) | `5 failed, 45 passed` : `test_each_request_is_logged_with_its_status_and_duration`, `test_stats_count_requests_and_server_errors`, `test_each_prediction_is_written_to_the_log`, `test_hotter_machines_drift_on_temperature_only`, `test_drift_command_exit_code` (tous dans `tests/test_monitoring.py`) |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

L'onglet Actions reste vide : aucun run n'apparaît. GitHub ne cherche les workflows que dans `.github/workflows/` à la **racine** du dépôt ; un fichier rangé dans un sous-dossier est ignoré.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Un run rouge signifie qu'une étape a échoué (style, entraînement ou tests). Fusionner enverrait sur `main` du code qui ne passe pas les tests, alors que `main` doit toujours rester testé et déployable. Le job `image` ne s'est d'ailleurs même pas exécuté.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
(À COMPLÉTER : coller 3 lignes, du type « INFO POST /v1/predict 200 2.8 ms »)
```

Réponse de `GET /stats` après vos essais :

```
(À COMPLÉTER : coller la réponse de curl.exe http://localhost:8000/stats)
```

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `simulate --key ...` | (À COMPLÉTER) | (À COMPLÉTER, attendu 0) |
| puis plus chauds | `simulate --key ... --hotter 15 --seed 2` | (À COMPLÉTER : écart de `temperature_c`, « DÉRIVE ») | (À COMPLÉTER, attendu 1) |

Sous PowerShell, le code de sortie se lit avec `echo $LASTEXITCODE`.

Le run de la pull request après le sprint 2 : lien, durée, résultat.

(À COMPLÉTER une fois le run vert : lien, durée, « 50 passed ».)

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
ghcr.io/wiam1237/maintai:v0.5.0   (À VÉRIFIER dans le journal du run du tag)
```

Sur le PC de déploiement (prénom du membre : … À COMPLÉTER), sortie de `docker compose ps` :

```
(À COMPLÉTER)
```

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://<IP>:8000/health` | (À COMPLÉTER) |
| l'interface Streamlit | `http://<IP>:8501` | (À COMPLÉTER) |
| `simulate --url ... --hotter 15` | | (À COMPLÉTER) |

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
(À COMPLÉTER)
```

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

Au sprint 2, le journal des prédictions de mon PC contenait 50 relevés normaux puis 50 relevés chauds : la moyenne du mélange n'était décalée que de moitié environ. Sur le PC de déploiement, le journal est neuf et ne contient que les relevés chauds envoyés, donc la moyenne est entièrement décalée et l'écart est à peu près le double. (À vérifier avec vos chiffres.)

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `ghcr.io/wiam1237/maintai:v0.5.0` | 0.5.0 | (À COMPLÉTER) |
| version 2 | `ghcr.io/wiam1237/maintai:v0.5.1` | 0.5.1 | (À COMPLÉTER) |
| retour arrière | `ghcr.io/wiam1237/maintai:v0.5.0` | 0.5.0 | (À COMPLÉTER, de l'ordre de quelques secondes) |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut Docker Desktop, un dossier avec `compose.yaml`, un `.env` écrit à la main (`MAINTAI_IMAGE`, `MAINTAI_API_KEY`) et le modèle produit par le même run (artefact `maintai-modele` : `models/` et `data/`). Il n'y a **ni Python, ni le code source** : tout est dans l'image tirée de ghcr.io.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | sur un PC (local, Docker Desktop) et sur les machines de GitHub pour la CI | sur un cluster Kubernetes (à héberger soi-même ou chez un cloud) | dans le cloud Azure, service géré |
| Ce qu'il faut installer ou payer | rien à payer pour nous ; Python, Docker, un dépôt GitHub | un cluster Kubernetes à faire tourner et à maintenir (coût d'infrastructure et de compétences) | un abonnement Azure, payé à la minute de calcul |
| Suivi des expériences | MLflow (runs, métriques, modèles) | composants de suivi et pipelines intégrés à la plateforme | suivi intégré (jobs, métriques, registre de modèles) |
| Pipeline d'entraînement planifié | possible avec une CI planifiée, mais manuel et simple | oui : Kubeflow Pipelines (composants, planification, ré-entraînement) | oui : jobs et pipelines planifiés, calcul à la demande |
| Mise en service du modèle | image Docker publiée sur ghcr.io, lancée avec `docker compose` | serving sur Kubernetes | endpoints gérés par la plateforme |
| Surveillance | à la main : journal, `/stats`, script de dérive | à assembler avec les outils du cluster | outils de surveillance du service |
| Quand ça vaut la complexité | un modèle, une petite équipe, des volumes modestes | beaucoup de modèles, ré-entraînement planifié, gros volumes, GPU, plusieurs équipes, cluster déjà disponible | l'entreprise est déjà sur Azure, personne pour gérer des serveurs |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Je recommande de garder notre chaîne actuelle : un seul modèle, une petite équipe, des données de taille modeste, et tout est versionné dans le dépôt, sans coût. J'envisagerais Kubeflow quand il y aurait beaucoup de modèles, un ré-entraînement planifié et un cluster Kubernetes déjà en place, et Azure ML si l'entreprise utilisait déjà Azure et ne voulait pas gérer de serveurs.

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

Un tag `v*` déclenche le job `image` qui publie l'image sur ghcr.io, et le modèle produit par le même run est téléchargé comme artefact puis posé à côté du `compose.yaml` ; le retour arrière consiste à remettre le tag précédent dans la ligne `MAINTAI_IMAGE` du `.env` puis à relancer `docker compose up -d`. Le coût de ce choix : déploiement manuel (copie de l'artefact, `.env` écrit à la main), pas de surveillance automatique, et une dépendance à un PC allumé et joignable sur le réseau.

(Le fichier `docs/adr/006-deploiement.md` reste à rédiger, À COMPLÉTER.)

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?

   Elle vérifie, à chaque push et chaque pull request, que le code s'installe sur une machine neuve, respecte le style (`ruff`), que le modèle s'entraîne, que les tests passent et que l'image Docker se construit. Elle ne vérifie pas que les prédictions sont bonnes sur des données réelles, ni que le service fonctionne une fois déployé, ni ce que les tests ne couvrent pas.

2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?

   Une publication doit correspondre à une version voulue, testée et numérotée, qu'on peut redéployer ou remplacer par la précédente. Publier à chaque push remplirait le registre de versions intermédiaires sans nom clair et rendrait le retour arrière confus.

3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?

   De `secrets.GITHUB_TOKEN` : GitHub crée un jeton temporaire à chaque run, avec les permissions déclarées dans `permissions` (`packages: write`). Il n'est jamais écrit dans le fichier et expire à la fin du run.

4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?

   Le niveau 3, la surveillance du modèle : le script de dérive compare les relevés reçus aux données d'entraînement. `/health` ne dit que « le service répond » et ne voit pas un modèle que le monde a dépassé.

## 8. Le rendu Git

- Lien de la pull request : https://github.com/wiam1237/classification-des-reclamations-clients/pull/9
- La CI est verte sur la pull request : (À COMPLÉTER : oui / non, selon le dernier run)
- Le tag `tp7` existe sur GitHub : (À COMPLÉTER : oui / non)
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? non (seuls `.github/` et `tp/TP7/` étaient ajoutés ; les fichiers de `tp/TP5` sont restés non suivis)

## 9. Ce qui reste flou

- **La casse des dossiers entre Windows et GitHub Actions.** Mon dossier s'appelle `tp` en minuscules dans le dépôt, alors que le polycopié écrit `TP/TP7`. Windows ne fait pas la différence, mais la machine Linux de GitHub oui, et il a fallu corriger `working-directory`, `cache-dependency-path` et le chemin de l'artefact dans `ci.yml`. Je ne sais pas encore détecter ce genre d'erreur sans lancer un run.
- **Plusieurs personnes qui poussent sur la même branche `tp7`.** Notre pull request a eu plusieurs runs, certains verts et d'autres rouges, lancés par des membres différents. Je ne vois pas bien comment se coordonner pour qu'un seul commit corrige le run, sans que les pushs se télescopent.
- **Le fonctionnement exact de la dérive.** Je comprends que `mean_shift` compare la moyenne des relevés reçus à celle de l'entraînement, en écarts-types. Je ne suis pas sûre du choix de la limite de 0,5, ni de ce qu'il faudrait faire concrètement quand une dérive est détectée (réentraîner, vérifier les capteurs ?).
- **Les différences de commandes entre cmd et PowerShell.** Le polycopié est écrit pour cmd (`activate.bat`, `%errorlevel%`, `&`), alors que j'ai travaillé sous PowerShell. J'ai dû adapter plusieurs commandes et je ne suis pas certaine de les avoir toutes équivalentes.