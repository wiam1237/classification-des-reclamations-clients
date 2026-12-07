# ADR 000 : choix du modèle de prédiction de panne

Date : 07/12/2026 · Auteurs : Groupe G2 - Sanaa kastass

## Contexte
MaintAI doit prédire une panne à partir de relevés de capteurs tout en limitant les faux négatifs : manquer une panne réelle serait plus dangereux qu'émettre une alerte supplémentaire. Le modèle doit aussi rester reproductible, simple à déployer dans une API et suffisamment interprétable pour justifier une décision.

## Options étudiées
1. Régression logistique avec mise à l'échelle : accuracy 0,904, recall 0,750 et precision 0,622 à seuil 0,3. Elle reste rapide, explicable et économise peu de ressources.
2. Forêt aléatoire : accuracy 0,886, recall 0,728 et precision 0,562 à seuil 0,3. Elle peut modéliser des relations non linéaires, mais elle est plus lourde et moins immédiatement interprétable.
3. Baseline majoritaire : accuracy 0,864 et recall 0. Elle sert de référence minimale, mais elle ne détecte aucune panne.

## Décision
Choisir la régression logistique avec seuil d'alerte 0,3 comme modèle retenu. Sur les données synthétiques locales de 5 000 relevés, elle a obtenu les meilleures métriques parmi les modèles testés : accuracy 0,904, recall 0,750 et precision 0,622. Elle améliore nettement la détection par rapport à la baseline tout en restant simple à entraîner et à déployer.

## Conséquences
La régression logistique fournit des probabilités compatibles avec un seuil configurable et un artefact facile à surveiller dans MLflow. Elle reste sensible au changement de distribution des capteurs et suppose une frontière principalement linéaire après mise à l'échelle. Il faudra surveiller la dérive des données, conserver des données réelles représentatives et comparer régulièrement le recall, surtout si le coût des pannes augmente.
