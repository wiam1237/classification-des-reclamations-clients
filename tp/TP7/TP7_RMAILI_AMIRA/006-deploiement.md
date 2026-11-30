# ADR 006 : Déploiement de MaintAI par image publiée et modèle de la CI

- **Statut** : accepté
- **Date** : 30/11/2026
- **Auteur** : amira-ra

## Contexte

Jusqu'à la séance 8, l'image Docker de MaintAI n'existait que sur le PC qui l'avait
construite, et les tests ne tournaient que si quelqu'un pensait à lancer `pytest`.
Le chef de projet veut trois garanties :

1. le code de `main` passe toujours les tests ;
2. la version en service est une version testée ;
3. on peut revenir à la version précédente en moins d'une minute.

Le PC de déploiement n'a ni Python ni le code source. Il dispose seulement de Docker.

## Décision

**Comment l'image et le modèle arrivent sur le PC de déploiement**

- À chaque push sur `main` et à chaque pull request, GitHub Actions installe les
  dépendances, lance `ruff`, génère les données, entraîne le modèle et lance les 50 tests.
  Le job `image` ne démarre que si le job `test` est vert (`needs: test`).
- Un tag `v*` (par exemple `v0.5.0`) déclenche en plus la publication de l'image sur
  `ghcr.io/amira-ra/maintai:<tag>`. Le mot de passe n'est jamais écrit dans le dépôt :
  GitHub fournit un `GITHUB_TOKEN` temporaire à chaque run, avec les permissions minimales
  (`contents: read`, `packages: write`).
- Le modèle entraîné et `data/sensors.csv` sont gardés comme artefact du run
  (`maintai-modele`). Ils sont donc produits par le même run que l'image publiée.
- Sur le PC de déploiement, on copie le dossier `deploy/` (`compose.yaml` et
  `.env.example`), on y dézippe l'artefact (`models/` et `data/` à côté de
  `compose.yaml`), puis on écrit un `.env` à la main avec `MAINTAI_IMAGE` et
  `MAINTAI_API_KEY`. Enfin, `docker compose up -d`. Le paquet `ghcr.io` est rendu public
  pour que le PC de déploiement puisse le télécharger sans identifiant.

**Comment revenir en arrière**

La version qui tourne est une seule ligne du `.env` : `MAINTAI_IMAGE=...:v0.5.0`.
Pour revenir à la version précédente, on remet l'ancien tag dans cette ligne, puis
`docker compose up -d`. Les anciennes images restent sur `ghcr.io`, donc rien n'est à
reconstruire. Mesuré au TP : environ 7 secondes entre la modification du `.env` et la
réponse de l'API (à remplacer par votre mesure).

**Surveillance après déploiement**

- `GET /health` indique si le service répond et si le modèle est chargé.
- `GET /stats` et le journal (`docker compose logs api`) donnent les codes, les durées
  et les erreurs.
- `python -m maintai.drift` compare les relevés reçus aux données d'entraînement et
  renvoie le code de sortie 1 si une variable dérive (seuil : 0,5 écart-type).

## Alternatives écartées

- **Kubeflow Pipelines** (Kubernetes) : adapté à beaucoup de modèles, à un
  ré-entraînement planifié et à des clusters GPU, mais il impose un cluster à
  faire tourner et à maintenir. Disproportionné pour un modèle et une équipe.
- **Azure ML** (cloud géré) : pertinent si l'entreprise est déjà sur Azure et veut
  ne pas gérer de serveurs, mais payant à la minute de calcul et lié à un fournisseur.
- **Construire l'image sur le PC de déploiement** : impose d'y installer le code et
  rend la version en service impossible à vérifier.

## Conséquences

**Avantages**

- Seule une version dont les tests sont verts peut être publiée.
- Le déploiement et le retour arrière se font en une ligne du `.env`.
- L'image et le modèle viennent du même run, donc ils sont cohérents.
- Aucun secret dans le dépôt.

**Coûts et limites**

- Le déploiement reste **manuel** : il faut télécharger l'artefact, écrire le `.env`
  et lancer `docker compose up -d` sur chaque PC. Rien n'est automatique.
- Le modèle est copié **à la main** depuis l'artefact : une erreur de version entre
  image et modèle est possible. Les artefacts GitHub expirent au bout de quelques mois.
- Un seul PC, sans équilibrage de charge ni haute disponibilité : le redéploiement
  interrompt brièvement le service.
- La détection de dérive est lancée à la main et ne compare que les moyennes. Elle ne
  déclenche ni alerte ni ré-entraînement automatique.
- La CI vérifie que le code et le modèle passent les tests, pas que les prédictions
  restent bonnes en production : `/health` peut répondre « ok » avec un modèle dépassé.
- Dépendance à GitHub (Actions et `ghcr.io`) : si le service est indisponible, on ne
  publie plus.

## Suite possible

Passer à un déploiement continu (le tag déclenche aussi la mise en service), publier
le modèle dans le registre MLflow plutôt qu'en artefact, et planifier `drift` avec une
alerte.