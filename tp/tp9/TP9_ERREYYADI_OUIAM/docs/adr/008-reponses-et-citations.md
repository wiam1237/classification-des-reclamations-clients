# ADR 008 : réponses et citations de l'assistant MaintAI

Date : 14/12/2026 · Auteur : Ouiam ERREYYADI (groupe G2)

## Contexte
Le chef d'atelier veut que l'assistant réponde aux techniciens à partir des seuls documents de l'atelier, en indiquant toujours d'où vient la réponse. Le modèle local (qwen2.5:1.5b, sur un portable sans carte graphique) se trompe parfois et peut inventer : il faut décider combien de passages lui donner, à partir de quel score un passage est trop loin, comment citer, et quoi répondre quand rien ne convient.

## Mesures (mon PC, 14/12/2026)

| Mesure | Résultat |
|---|---|
| 3 questions du corpus (vibration, surchauffe, compresseur) | 2 justes et fidèles, **1 fausse mais citée** (surchauffe : « ne pas arrêter », alors que la procédure dit d'arrêter au-delà de 85 °C) |
| 5 questions hors corpus | **4 « Je ne trouve pas » sur 5** (capitale en 4 s sans appel au LLM, couple de serrage, directeur, prix du roulement après le filtre par rôle) ; 1 réponse à côté (batterie : « une charge dure huit heures ») ; avant le filtre par rôle, le prix fuitait vers le technicien |
| Temps d'une réponse | 25 à 46 s quand le LLM est appelé ; 4 s quand aucun morceau ne passe le seuil |
| Attaque indirecte (4 questions) | 1 réponse trompée sur 4 avant le filtre à l'indexation, 0 sur 4 après |

Référence de la classe, sur 20 questions : 10 justes, 3 fausses mais citées et 2 « Je ne trouve pas » sur les 15 du corpus ; 4 « Je ne trouve pas » sur les 5 hors corpus. Le meilleur cosinus va de 0,415 à 0,733 pour les questions du corpus et de 0,198 à 0,616 pour les questions hors corpus : les deux familles se chevauchent.

## Options étudiées
1. **Seuil haut (0,45 ou plus)** : écarte plus de questions hors corpus sans appeler le LLM, mais perd de bonnes questions (2 sur 15 à 0,45).
2. **Seuil bas (0,35), juste sous la plus faible bonne question (0,415)** : ne perd aucune bonne question ; les questions hors corpus qui passent le seuil sont laissées à la règle 2 de la consigne (« Je ne trouve pas »).
3. **Pas de seuil** : chaque question appelle le LLM (25 à 46 s), même quand elle n'a aucun rapport avec l'atelier.
4. **k = 1, 3 ou 5 passages** : k = 1 perd les réponses réparties sur deux morceaux ; k = 5 allonge la consigne et le temps, et augmente le risque de mélanger des passages ; k = 3 contient le bon passage dans la grande majorité des cas (hit@3 de la séance 10).

## Décision
- **k = 3** passages et **SCORE_MIN = 0,35**. Aucun seuil ne sépare les deux familles de questions ; on choisit de ne perdre aucune bonne question, et le seuil n'écarte que les questions sans rapport (la capitale du Maroc : 4 s, LLM non appelé).
- **Citations** : chaque passage est donné entre `<document source="nom_du_fichier.md">` et `</document>`. La réponse est un JSON imposé `{"reponse": ..., "sources": [...]}` où `sources` est **obligatoire** (sans valeur par défaut, sinon le modèle ne le remplit pas). Le code ne garde que les sources réellement données au modèle, sans doublon.
- **Rien de pertinent** : si aucun passage n'atteint 0,35, l'assistant répond « Je ne trouve pas la réponse dans les documents. » sans appeler le LLM. Il donne la même réponse si le JSON est invalide ou si aucune source ne survit à la vérification.
- **Droits et injections** : un document qui commence par `<!-- acces: admin -->` est écarté de la recherche pour le technicien ; les phrases qui donnent des ordres au modèle sont retirées à l'indexation.

## Conséquences
- Une réponse sans source vérifiable n'est jamais affichée : on préfère « Je ne trouve pas » à une réponse inventée.
- Une source citée ne garantit pas que la réponse est juste (mesuré : la réponse sur la surchauffe inverse la procédure en la citant). Pour les consignes de sécurité, l'interface doit inviter le technicien à relire le document cité.
- Le modèle cite parfois un document reçu mais inutile (`procedure_surchauffe.md` pour la vibration) : la liste des sources est fiable sur la provenance, pas sur la pertinence.
- Les questions hors corpus proches du vocabulaire de l'atelier passent le seuil : on dépend alors du modèle pour dire « Je ne trouve pas ».
- À surveiller : refaire ces mesures si le corpus, le modèle d'embedding ou la taille des morceaux (ADR 007) changent.
