# Fiche du modèle MaintAI
Version : 1.0.0
## Ce que fait le modèle

## Ce que fait le modèle

MaintAI utilise un modèle de régression logistique pour estimer la probabilité qu'une machine tombe en panne à partir de quatre mesures issues de ses capteurs. Il renvoie une probabilité de panne et déclenche une alerte lorsque celle-ci atteint le seuil configuré.

La décision finale d'intervention appartient à l'équipe de maintenance.

## Données utilisées

Les variables utilisées sont :
- `temperature_c` : température en degrés Celsius.
- `vibration_mm_s` : niveau de vibration en mm/s.
- `load_pct` : charge de la machine en pourcentage.
- `runtime_hours` : durée de fonctionnement en heures.

La cible est `failure` : 0 signifie absence de panne et 1 signifie panne.

Le jeu de données contient 5 000 relevés, dont 678 pannes.

## Performances

Les performances sont mesurées sur le jeu de test.

Au seuil de 0,15 :
- Rappel : 0,875.
- Précision : 0,500.
- F1 : 0,636.
- Exactitude : 0,864.

## Seuil d'alerte
Seuil utilisé : 0,15

Le seuil retenu minimise le coût mesuré des erreurs de classification.

Les coûts définis sont :
- Fausse alerte : 1 500 DH.
- Panne non détectée : 10 000 DH.

Au seuil de 0,15, la matrice de confusion donne 119 vrais positifs, 119 faux positifs, 17 faux négatifs et 745 vrais négatifs.

Le coût total est de 348 500 DH.

## Importance des variables

L'importance par permutation donne l'ordre suivant :

1. `vibration_mm_s` : 0,519.
2. `temperature_c` : 0,171.
3. `load_pct` : 0,162.
4. `runtime_hours` : 0,055.

## Limites

- Les données sont synthétiques et ne représentent pas toutes les conditions réelles.
- Les performances peuvent varier selon les machines et les conditions d'utilisation.
- Le modèle peut produire des fausses alertes ou manquer certaines pannes.
- Les résultats doivent être surveillés et le modèle réévalué régulièrement.

## Usage prévu

MaintAI est un outil d'aide à la décision destiné aux équipes de maintenance. Il permet de repérer les machines présentant un risque de panne et de prioriser les contrôles préventifs.

Il ne remplace pas l'expertise humaine ni les inspections techniques.