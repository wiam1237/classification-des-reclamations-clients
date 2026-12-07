# ADR 007 : taille des morceaux pour la recherche RAG

Date : 07/12/2026 · Auteurs : Groupe G2 - Sanaa kastass

## Contexte
MaintAI doit retrouver rapidement les passages pertinents du corpus de maintenance à partir d'une question en langage naturel. Le découpage du texte influence à la fois le contexte disponible pour l'embedding, le nombre de vecteurs calculés et la précision des résultats hit@1 et hit@3.

## Options étudiées
1. Morceaux de 30 mots avec chevauchement de 5 : 98 morceaux, 4 secondes d'indexation, passages plus précis mais pouvant couper les explications. Résultats : hit@1 0,67 et hit@3 0,80.
2. Morceaux de 150 mots avec chevauchement de 30 : 22 morceaux, 3 secondes d'indexation, contexte plus riche mais risque de mélanger plusieurs informations dans un même vecteur. Résultats : hit@1 0,67 et hit@3 0,87.

## Décision
Choisir les morceaux de 150 mots avec chevauchement de 30. Cette taille a obtenu le meilleur hit@3, 0,87 contre 0,80 pour les morceaux de 30 mots, tout en conservant le même hit@1 de 0,67. Elle offre également moins de morceaux et un temps d'indexation légèrement inférieur sur cette machine.

## Conséquences
Cette décision améliore la récupération du bon document dans les trois premiers résultats et garde plus de contexte autour de chaque réponse. Elle crée moins de passages, mais certains morceaux peuvent contenir plusieurs sujets distincts et moins bien isoler une réponse précise. Il faudra surveiller les hit@1 futurs, la qualité des réponses courtes et les éventuelles questions portant sur des détails très localisés.
