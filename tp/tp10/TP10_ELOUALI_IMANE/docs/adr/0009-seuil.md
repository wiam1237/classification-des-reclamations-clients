# ADR 009 : choix du seuil d'alerte par le coût des erreurs

**Date :** 21/12/2026  
**Projet :** MaintAI 1.0

## Contexte

Le modèle de prédiction de panne doit utiliser un seuil permettant de limiter le coût des erreurs de classification.

Deux erreurs sont distinguées :
- Une panne non détectée (faux négatif) coûte 10 000 DH.
- Une fausse alerte (faux positif) coûte 1 500 DH.

Le coût total est calculé selon la formule :

`coût = FN × 10 000 + FP × 1 500`.

## Options étudiées

Plusieurs seuils ont été évalués sur le jeu de test afin de comparer le rappel, la précision, le F1 et le coût financier.

Au seuil de 0,15 :
- VP = 119 ;
- FP = 119 ;
- FN = 17 ;
- VN = 745 ;
- rappel = 0,875 ;
- précision = 0,500 ;
- F1 = 0,636 ;
- coût = 348 500 DH.

Au seuil de 0,30 :
- VP = 102 ;
- FP = 62 ;
- FN = 34 ;
- VN = 802 ;
- rappel = 0,750 ;
- précision = 0,622 ;
- F1 = 0,680 ;
- coût = 433 000 DH.

Le seuil de 0,35 obtient le meilleur F1 mesuré, soit 0,683, mais son coût est supérieur à celui du seuil de 0,15.

## Décision

Le seuil de 0,15 est retenu car il minimise le coût mesuré parmi les seuils évalués.

Le seuil théorique issu des coûts est :

`1 500 / (10 000 + 1 500) ≈ 0,130`.

Le seuil mesuré de 0,15 est proche de cette valeur et présente le meilleur résultat économique sur le jeu de test.

## Conséquences

Le seuil de 0,15 permet de réduire le coût mesuré de 84 500 DH par rapport au seuil de 0,30.

Il détecte également davantage de pannes : 119 vrais positifs contre 102 au seuil de 0,30.

Ce choix implique davantage de fausses alertes. Le seuil devra être réévalué si les coûts réels, les données ou les conditions de maintenance changent.

Les résultats dépendent du jeu de test utilisé et ne garantissent pas les mêmes coûts en production.