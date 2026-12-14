# ADR 008 : réponses et citations de l'assistant

Date : 14/12/2026 · Auteurs : Elouali Imane

## Contexte
L'assistant répond aux techniciens à partir des documents de l'atelier et doit toujours dire d'où vient la réponse.
Le modèle (`qwen2.5:1.5b`) est petit et tourne sur un PC : il peut se tromper ou inventer.

## Options étudiées
1. **Seuil à 0,45** : écarte davantage de questions hors corpus, mais nos mesures indiquent qu'il aurait aussi écarté deux questions du corpus (cosinus 0,415 et 0,437).
2. **Seuil à 0,35** : conserve les 15 questions du corpus mesurées (minimum 0,415), mais ne distingue pas toutes les questions hors corpus ; la consigne et la validation de la réponse restent nécessaires.
3. **Citations en texte libre** : simples à écrire, mais impossibles à vérifier par le code.
4. **Citations dans un champ `sources` du JSON**, obligatoire : le code retire les sources que le modèle n'a pas reçues.

## Décision
- k = 3 morceaux (ADR 007 : 150 mots, environ 450 mots ajoutés à la question).
- `SCORE_MIN` = 0,35.
- Format : `{"reponse": "...", "sources": ["document.md"]}`, imposé par le schéma, `sources` obligatoire.
- Si aucun morceau n'atteint le seuil, le LLM n'est pas appelé. Dans ce cas, comme pour un JSON invalide ou
  une réponse sans source vérifiable, l'assistant rend « Je ne trouve pas la réponse dans les documents. »

### Nos mesures (questions mesurées le 14/12/2026 avec `qwen2.5:1.5b`)

| Jeu | Justes | Fausses mais citées | « Je ne trouve pas » |
|---|---|---|---|
| 15 questions du corpus | 8 | 4 | 3 |
| 5 questions hors corpus | 4 (abstentions correctes) | 1 | 0 |

- Cosinus des questions du corpus : de 0,415 à 0,735.
- Cosinus des questions hors corpus : de 0,196 à 0,618.
- Temps de réponse : de 2,9 à 49,2 s (toutes les questions mesurées).
- La réponse de vibration, incomplète car elle omet la limite d'arrêt dans l'heure, est comptée comme incorrecte ; les réponses sont jugées strictement contre les documents.
- Parmi les fausses réponses citées : centrage de la bande proposé à la place du contrôle de l'arrêt d'urgence, et cuve de récupération proposée pour les chiffons souillés au lieu du fût rouge.

## Conséquences
- Une source citée est vérifiable par le technicien, mais ne garantit pas que la réponse est juste.
- Les cosinus se chevauchent de 0,415 à 0,618 : le seuil ne sépare donc pas à lui seul les questions du corpus et celles hors corpus.
- À surveiller : refaire la mesure si le corpus, le modèle ou le découpage change.
