# ADR 000 : Validation et limitation des données entrantes

Date : 14/12/2026 · Auteurs : SANAA KASTASS

## Contexte
L'API MaintAI reçoit des relevés de capteurs ainsi que des questions et des messages destinés au système d'intelligence artificielle. Il est nécessaire de contrôler les données entrantes afin d'éviter les valeurs incohérentes, les entrées trop longues et les champs non autorisés.

## Options étudiées
1. **Validation manuelle dans chaque endpoint** : permet un contrôle personnalisé, mais entraîne la répétition du code et rend la maintenance plus difficile.
2. **Validation centralisée avec Pydantic** : permet de définir des contraintes directement dans les schémas, facilite la réutilisation et garantit une validation cohérente des données.

## Décision
L'utilisation de Pydantic a été retenue pour centraliser la validation des entrées de l'API. Des contraintes sont définies avec `Field`, notamment les limites numériques des relevés de capteurs et les longueurs minimales et maximales des textes (question : 3 à 500 caractères ; message : 3 à 1 000 caractères). Les champs supplémentaires sont également refusés.

## Conséquences
Cette décision facilite la sécurisation des entrées, améliore la qualité des données reçues et simplifie la maintenance du code. En contrepartie, les contraintes doivent être adaptées si les besoins évoluent. Il faudra également veiller à appliquer des limites équivalentes aux utilisations directes du module RAG, qui ne bénéficient pas automatiquement de la validation de l'API.