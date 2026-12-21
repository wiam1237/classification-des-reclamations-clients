# ADR 000 : le choix du modèle de prédiction de panne

Date : 21/12/2026 · Nom : ERREYYADI Ouiam

## Contexte
MaintAI doit estimer la probabilité de panne d'une machine à partir de quatre mesures (température, vibration, charge, heures de fonctionnement), et le chef d'atelier veut savoir pourquoi une machine est signalée. Il faut donc un modèle à la fois fiable sur des pannes rares (13,6 %) et facile à expliquer.

## Options étudiées
1. **Régression logistique (avec standardisation des variables).**
   - Avantages : simple, rapide, des probabilités bien calibrées (le seuil mesuré de 0,15 est proche du seuil théorique de 0,13), et des explications exactes (coefficient × valeur standardisée = valeur SHAP, sans bibliothèque ni approximation). Elle donne de bons résultats sur MaintAI : AUC 0,944, AP 0,76, rappel 0,875 au seuil choisi.
   - Inconvénients : linéaire sur le logit, elle ne capte pas les interactions entre variables (par exemple une vibration dangereuse seulement à forte charge).
2. **Forêt aléatoire (`python -m maintai.train --model forest`).**
   - Avantages : capte les relations non linéaires et les interactions.
   - Inconvénients : plus lourde, moins bien calibrée, et ses explications demandent TreeSHAP ou une approximation. Elle ne garantit pas non plus que plus d'usure fasse toujours monter le risque.

## Décision
Je retiens la **régression logistique** : elle suffit pour ces données et elle permet d'expliquer chaque alerte exactement (`/v1/explain`), ce qui est une exigence du chef d'atelier. Le scaler et le classifieur sont sauvegardés ensemble dans un `Pipeline` (`models/model.joblib`).

## Conséquences
- **Ce que ça facilite :**
  - des explications exactes et rapides pour chaque alerte ;
  - des tests de comportement fiables (plus d'usure → plus de risque) ;
  - un choix du seuil par le coût cohérent avec la théorie (ADR 009).
- **Ce que ça rend plus difficile :** prendre en compte des effets combinés entre variables.
- **À surveiller :**
  - si de vraies données montrent des interactions fortes, comparer de nouveau avec la forêt aléatoire dans MLflow ;
  - revérifier les tests de comportement et la qualité minimale à chaque réentraînement.