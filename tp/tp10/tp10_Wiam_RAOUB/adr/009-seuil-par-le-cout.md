# ADR 009 : le seuil d'alerte choisi par le coût

Date : 21/12/2026 · Auteurs : Wiam Raoub

## Contexte
Le chef d'atelier trouve qu'il y a trop de pannes imprévues. Le seuil 0,3 (ADR 004) avait été choisi à l'œil,
sans tenir compte du prix des erreurs. Coûts retenus (donnés par l'énoncé) : **10 000 DH** pour une panne ratée,
**1 500 DH** pour une fausse alerte.

## Options étudiées
Mesures sur les 1 000 relevés de test, dont 136 pannes (`python -m maintai.evaluation`) :

| Option | Seuil | Alertes | Fausses alertes | Pannes ratées | Rappel | Précision | Coût (DH) |
|---|---|---|---|---|---|---|---|
| 1. Garder l'ancien seuil | 0,30 | 164 | 62 | 34 | 0,750 | 0,622 | 433 000 |
| 2. Le meilleur F1 (0,683) | 0,35 | 151 | 53 | 38 | 0,721 | 0,649 | 459 500 |
| 3. Le moins cher | 0,15 | 238 | 119 | 17 | 0,875 | 0,500 | 348 500 |

1. 0,30 : rien à changer, mais une panne sur quatre est ratée.
2. Meilleur F1 : le meilleur équilibre rappel / précision, mais il compte les deux erreurs comme si elles coûtaient pareil.
3. Le moins cher : deux fois moins de pannes ratées qu'à 0,30, au prix de 57 fausses alertes de plus.

## Décision
Seuil par défaut **0,15** (`MAINTAI_THRESHOLD` dans `maintai/config.py`), parce qu'il minimise le coût des erreurs.
- Il est proche du seuil théorique : 1 500 / (1 500 + 10 000) = 0,130.
- Une validation croisée sur les 4 000 relevés d'entraînement donne aussi 0,15 : ce choix ne tient pas au hasard du jeu de test.

## Conséquences
- Pour l'atelier, sur 1 000 relevés : 238 alertes au lieu de 164, 17 pannes ratées au lieu de 34, et 84 500 DH économisés (−19,5 %).
- Une alerte sur deux est fausse. Il faut le dire aux équipes et vérifier qu'elles peuvent absorber ces inspections,
  sinon elles finiront par ignorer les alertes.
- Le coût varie peu autour du minimum : 354 500 DH à 0,10 et 364 000 DH à 0,20.
- Le seuil dépend des coûts : avec une panne à 5 000 DH, le moins cher serait 0,20 ; à 20 000 DH, 0,05. À recalculer s'ils changent,
  ou après un nouvel entraînement.
- Le test `test_qualite_minimale_au_seuil_choisi` rend la CI rouge si le rappel passe sous 0,85 ou la précision sous 0,45.
