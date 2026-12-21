# ADR 000 : choix du modèle de prédiction de panne

Date : 21/12/2026 · Auteurs : Wiam RAOUB

## Contexte
MaintAI doit estimer la probabilité de panne à partir de quatre relevés de capteurs :
température, vibration, charge et heures de fonctionnement. Le projet exige un modèle supérieur
à une prédiction constante, mais aussi des explications fiables pour que le chef d'atelier puisse
comprendre une alerte.

## Options étudiées
1. Régression logistique standardisée : modèle probabiliste, entraînement rapide et coefficients
   interprétables. Elle suppose principalement des effets linéaires sur le logit et peut manquer des
   interactions complexes.
2. Forêt aléatoire : elle peut apprendre des relations non linéaires et des interactions, mais ses
   décisions sont moins directement explicables et ses contributions locales nécessitent TreeSHAP
   ou une méthode dédiée.
3. DummyClassifier « jamais de panne » : référence simple et peu coûteuse à calculer, mais elle ne
   détecte aucune panne et ne produit donc aucune aide utile à l'inspection.

## Décision
Retenir une régression logistique dans un pipeline scikit-learn avec standardisation des quatre
variables. Elle obtient une AUC de 0,944 et une average precision de 0,76 sur le jeu de test.
Elle dépasse la baseline et permet de calculer exactement les contributions locales sur le logit,
car chaque coefficient peut être associé à une variable standardisée.

## Conséquences
- Les probabilités peuvent être utilisées pour choisir le seuil d'alerte selon le coût des erreurs ;
  elles sont à surveiller avec des données réelles, car les données actuelles sont synthétiques.
- L'explication globale et locale reste simple : les coefficients indiquent l'effet d'un écart-type,
  tandis que les contributions expliquent une alerte donnée.
- Une forêt ou un modèle plus complexe pourra être testé plus tard, mais devra être évalué au même
  seuil et comparé sur la détection des pannes, le coût, la dérive et la qualité des explications.
- Les relations non linéaires ou les interactions non représentées par la régression peuvent limiter
  les performances ; il faudra les surveiller si les données réelles deviennent disponibles.
