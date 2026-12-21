# ADR 009 : le seuil d'alerte choisi par le coût

Date : 21/12/2026 · Nom : ERREYYADI Ouiam

## Contexte
Le chef d'atelier trouve qu'il y a trop de pannes imprévues. Les deux erreurs du modèle n'ont pas le même prix :
- une **panne ratée** (faux négatif) coûte **10 000 DH** : arrêt de production, réparation en urgence ;
- une **fausse alerte** (faux positif) coûte **1 500 DH** : une inspection pour rien.

Le seuil de 0,30, choisi à l'œil au TP7 (ADR 004), ne tenait pas compte de ces coûts. Le F1 ne le fait pas non plus : il compte les deux erreurs comme si elles coûtaient pareil.

## Options étudiées
Mesures faites avec `python -m maintai.evaluation`, sur le jeu de test (1 000 relevés, dont 136 pannes) :

| Option | Seuil | VP / FP / FN | Rappel | Précision | F1 | Coût (DH / 1 000 relevés) |
|---|---|---|---|---|---|---|
| 1. Garder le seuil actuel | 0,30 | 102 / 62 / 34 | 0,750 | 0,622 | 0,680 | 433 000 |
| 2. Le meilleur F1 | 0,35 | 98 / 53 / 38 | 0,721 | 0,649 | 0,683 | 459 500 |
| 3. Le moins cher | 0,15 | 119 / 119 / 17 | 0,875 | 0,500 | 0,636 | **348 500** |

1. **Seuil 0,30.** Les alertes sont assez fiables (62 % de vraies pannes), mais une panne sur quatre passe à travers : 34 pannes ratées, soit 340 000 DH.
2. **Meilleur F1 (0,35).** C'est le meilleur compromis rappel / précision au sens du F1, mais c'est aussi le plus cher des trois. Il rate 38 pannes pour éviter quelques fausses alertes qui coûtent presque 7 fois moins.
3. **Le moins cher (0,15).** Il rate deux fois moins de pannes (17 au lieu de 34), au prix de deux fois plus de fausses alertes (119 au lieu de 62).

Le seuil théorique, si les probabilités du modèle sont justes, vaut 1 500 / (1 500 + 10 000) = **0,130**. Le seuil mesuré (0,15, avec un pas de 0,05) en est proche.

## Décision
Nous retenons le **seuil 0,15**. C'est le seuil de coût minimal sur le jeu de test, et il est cohérent avec le seuil théorique. Il est mis par défaut dans `maintai/config.py` (`MAINTAI_THRESHOLD`) et le modèle a été réentraîné avec ce seuil.

Ce seuil devient aussi une exigence de qualité testée dans la CI (`tests/test_comportement.py::test_qualite_minimale_au_seuil_choisi`) : un rappel d'au moins 0,85 (au plus 15 % de pannes ratées) et une précision d'au moins 0,45.

## Conséquences
- **Pour l'atelier, sur 1 000 relevés :**
  - environ 238 alertes au lieu de 164, dont la moitié de fausses alertes ;
  - 17 pannes ratées au lieu de 34 (sur 136) ;
  - un coût de 348 500 DH au lieu de 433 000 DH, soit **84 500 DH d'économie (−19,5 %)**.
- **Charge de travail.** L'équipe de maintenance doit absorber plus d'inspections. Il faut le dire au chef d'équipe, et lui donner l'explication de chaque alerte (`/v1/explain`) pour l'aider à trier.
- **À surveiller :**
  - si les coûts changent (prix d'une pièce, coût d'un arrêt), il faut relancer `python -m maintai.evaluation --cout-panne … --cout-alerte …` et mettre à jour ce seuil ;
  - si les données dérivent, le seuil choisi sur l'ancien jeu de test peut ne plus être optimal ;
  - les chiffres viennent de données synthétiques : ils sont à revalider sur des relevés réels.
