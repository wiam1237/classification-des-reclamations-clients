# ADR 009 : Choisir le seuil par le coût

Date : 21/12/2026 · Auteurs : Groupe TP10

## Contexte
MaintAI doit limiter les pannes imprévues sans multiplier les fausses alertes. Une panne ratée coûte 10 000 DH et une fausse alerte coûte 1 500 DH.

## Options étudiées
1. Seuil 0,30 : rappel élevé mais davantage de pannes ratées et un coût plus fort que nécessaire.
2. Meilleur F1 (0,35) : équilibre formel rappel/précision, sans pondération par les coûts métier.
3. Seuil 0,15 minimisant le coût : meilleur rappel et coût de 348 500 DH pour 1 000 relevés.

## Décision
Nous retenons le seuil 0,15. Il est supérieur au seuil théorique arrondi de 0,130 mais inférieur au seuil 0,30 précédent. Sur les seuils testés, il offre le coût le plus faible.

## Conséquences
Le modèle produit plus d'alertes que le seuil 0,30 : 238 alertes, dont 119 vraies pannes et 119 fausses alertes. Il réduit les pannes ratées à 17 sur 1 000 relevés au lieu de 34 au seuil 0,30. Il faut surveiller la charge opérationnelle liée aux fausses alertes et recalculer le seuil si les coûts changent.
