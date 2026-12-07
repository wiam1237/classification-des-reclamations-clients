# ADR 006 : déploiement de MaintAI avec une image publiée sur ghcr.io

**Date :** 07/12/2026 · **Auteur :** Wiam RAOUB

## Contexte
Avant le TP7, l'image Docker de MaintAI existait uniquement sur la machine ayant effectué sa construction. Rien ne garantissait qu'elle avait réussi les tests ni qu'elle correspondait exactement à une version source précise.

MaintAI doit être installable sur une machine ne disposant ni de Python, ni du dépôt Git, ni de l'environnement de développement. Il doit également être possible de revenir rapidement à une version précédente.

## Options étudiées
1. **Copier le code et reconstruire sur le PC de déploiement** (`git clone` puis `docker compose up --build`) : aucun registre à gérer ; mais il faut Git, le code et un build sur la machine de production, et rien ne prouve que ce qui tourne correspond à une version testée.
2. **Exporter l'image en fichier** (`docker save` / `docker load`, clé USB) : pas de compte en ligne ; mais transfert manuel, aucune traçabilité des versions, retour arrière laborieux.
3. **Image construite par GitHub Actions et publiée sur ghcr.io pour chaque tag `v*`, modèle livré comme artefact du même run** : seule une version dont les tests sont verts est publiée ; le PC de déploiement n'a besoin que de Docker, d'un `compose.yaml` et d'un `.env`. Inconvénients : dépendance à GitHub et à Internet, paquet à rendre public.

## Décision
Nous retenons l'option 3. Après une exécution réussie des tests, GitHub Actions construit l'image puis la publie sur ghcr.io pour chaque tag `v*`.

La commande `docker compose up -d` récupère l'image désignée par `MAINTAI_IMAGE`, par exemple `ghcr.io/wiam1237/maintai:v0.5.0`. Le modèle de `models/` et les données de référence de `data/sensors.csv` sont extraits séparément de l'artefact `maintai-modele` produit par la même exécution.

Pour revenir en arrière, il suffit de remettre l'ancien tag dans `MAINTAI_IMAGE`, puis de relancer `docker compose up -d`. Lorsque l'image précédente est déjà présente dans le cache Docker, l'API peut redémarrer en quelques secondes.

## Conséquences
- Facilite : déploiement reproductible sur n'importe quel PC avec Docker ; versions traçables (un tag Git = une image) ; mise à jour et retour arrière par une seule ligne du `.env`.
- Rend plus difficile : un registre à administrer (visibilité du paquet, droits `packages: write`) ; un tag à poser pour chaque mise en production ; le modèle est livré à part de l'image, il faut vérifier que l'artefact correspond au tag déployé (`"model_loaded": true`).
- À surveiller : `/health` et `/stats` sur le PC de déploiement, et `python -m maintai.drift` dans le conteneur ; toujours un tag précis, jamais `latest`.