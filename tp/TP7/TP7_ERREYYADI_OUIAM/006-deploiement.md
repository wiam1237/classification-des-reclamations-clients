# ADR 006 : déployer MaintAI par une image publiée sur ghcr.io et un modèle livré par la CI

Date : 30/11/2026 · Auteur : Ouiam ERREYYADI

## Contexte
Jusqu'au TP6, l'image Docker de MaintAI n'existait que sur le PC qui l'avait construite, et rien ne garantissait qu'elle avait passé les tests. Le chef de projet exige que la version en service soit une version testée, installable sur un PC qui n'a ni Python ni le code, et qu'on puisse revenir à la version précédente en une minute.

## Options étudiées
1. **Copier le code et reconstruire sur le PC de déploiement** (`git clone` puis `docker compose up --build`) : aucun registre à gérer ; mais il faut Git, le code et un build sur la machine de production, et rien ne prouve que ce qui tourne correspond à une version testée.
2. **Exporter l'image en fichier** (`docker save` / `docker load`, clé USB) : pas de compte en ligne ; mais transfert manuel, aucune traçabilité des versions, retour arrière laborieux.
3. **Image construite par GitHub Actions et publiée sur ghcr.io pour chaque tag `v*`, modèle livré comme artefact du même run** : seule une version dont les tests sont verts est publiée ; le PC de déploiement n'a besoin que de Docker, d'un `compose.yaml` et d'un `.env`. Inconvénients : dépendance à GitHub et à Internet, paquet à rendre public.

## Décision
Option 3. L'image arrive par `docker compose up -d`, qui tire `ghcr.io/wiam1237/maintai:<tag>` indiqué par `MAINTAI_IMAGE` dans le `.env` ; le modèle (`models/`) et les données de référence (`data/sensors.csv`) arrivent par l'artefact `maintai-modele` du run du tag, dézippé à côté de `compose.yaml`. Le retour arrière consiste à remettre l'ancien tag dans `MAINTAI_IMAGE` puis relancer `docker compose up -d` : l'ancienne image est déjà dans le cache local, l'API répond à nouveau en quelques secondes.

## Conséquences
- Facilite : déploiement reproductible sur n'importe quel PC avec Docker ; versions traçables (un tag Git = une image) ; mise à jour et retour arrière par une seule ligne du `.env`.
- Rend plus difficile : un registre à administrer (visibilité du paquet, droits `packages: write`) ; un tag à poser pour chaque mise en production ; le modèle est livré à part de l'image, il faut vérifier que l'artefact correspond au tag déployé (`"model_loaded": true`).
- À surveiller : `/health` et `/stats` sur le PC de déploiement, et `python -m maintai.drift` dans le conteneur ; toujours un tag précis, jamais `latest`.