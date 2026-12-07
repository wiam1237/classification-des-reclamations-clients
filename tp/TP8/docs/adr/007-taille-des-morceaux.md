# ADR 007 : taille des morceaux de l'index de recherche

Date : 07/12/2026 · Auteurs : ERREYYADI Ouiam · Statut : accepté

## Contexte
MaintAI découpe les 17 documents de `corpus/` en morceaux de mots, puis cherche les k morceaux les plus proches d'une question (embeddings qwen3-embedding:0.6b, cosinus). La taille des morceaux décide à la fois de la qualité de la recherche et, en séance 11, de la longueur de la consigne que le LLM (qwen2.5:1.5b, sur un portable sans GPU) devra lire avec les k morceaux trouvés.

## Options étudiées
Mesures sur les 15 questions de `rag_eval/questions.jsonl`, avec `python -m maintai.rag.index` puis `python -m maintai.rag.evaluate` (et `-k 1`). L'index a été reconstruit avant chaque évaluation.

| Taille, chevauchement | Morceaux | Index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 10 | 118 | 108,0 | 0,53 (8/15) | 0,80 (12/15) |
| 60, 15 | 55 | 87,8 | 0,60 (9/15) | 0,87 (13/15) |
| 150, 30 | 22 | 65,7 | 0,67 (10/15) | 0,87 (13/15) |

1. **30 mots, chevauchement 10** : morceaux courts et faciles à lire pour le LLM, mais c'est le plus mauvais réglage sur les deux mesures (hit@1 = 0,53, hit@3 = 0,80). La réponse est souvent coupée, ou séparée du contexte qui la rattache à la question. C'est aussi l'index le plus long à construire (118 morceaux, 108 s). Rejeté.
2. **60 mots, chevauchement 15** (réglage par défaut) : même hit@3 que 150 mots (0,87), mais un hit@1 plus faible (0,60). Il rate notamment « Que faire si la vibration dépasse 15 mm/s ? » en premier rang. Consigne de taille moyenne pour le LLM (environ 180 mots pour k = 3). Rejeté de peu.
3. **150 mots, chevauchement 30** : le meilleur hit@1 (0,67) et le meilleur hit@3 (0,87, à égalité). C'est aussi l'index le plus rapide à construire (22 morceaux, 65,7 s). Inconvénients : un morceau mélange plusieurs sujets, et une réponse placée en bord de morceau peut être perdue. Exemple : « Où faut-il jeter les chiffons pleins d'huile ? » est ratée, car la phrase du « fût rouge » est noyée à la fin d'un morceau sur l'air comprimé et l'électricité.

## Décision
Nous retenons des **morceaux de 150 mots avec un chevauchement de 30**. C'est le seul réglage qui est le meilleur à la fois en hit@1 (0,67 contre 0,60 et 0,53) et en hit@3 (0,87, à égalité avec 60 mots, contre 0,80 pour 30 mots). En séance 11, le LLM ne pourra répondre juste que si le bon passage est dans ce qu'on lui donne : la qualité de la recherche passe en premier. L'index du dépôt est construit avec ce réglage (`python -m maintai.rag.index --taille 150 --chevauchement 30`).

## Conséquences
- **Coût en séance 11** : le LLM lira les k morceaux trouvés. Avec k = 3 et 150 mots, la consigne dépasse 450 mots de contexte, contre environ 180 pour 60 mots. Sur un portable sans GPU, où une simple extraction prend déjà 8 à 10 s, une consigne plus longue rendra les réponses plus lentes. Pour limiter ce coût, on pourra essayer k = 2, voire k = 1 si le hit@1 suffit.
- **À l'inverse**, des morceaux plus petits auraient donné une consigne courte, mais avec des réponses coupées et du contexte perdu : le LLM répondrait vite, mais faux ou « je ne sais pas ».
- **À surveiller** : les écarts sont petits (une question sur 15 sépare 150 et 60 mots en hit@1), et le jeu de 15 questions est réduit. Il faudra relancer `python -m maintai.rag.evaluate` à chaque ajout de documents au corpus, surveiller les réponses coupées en bord de morceau (cas des chiffons) et mesurer en séance 11 le temps de réponse réel du LLM avec 3 morceaux de 150 mots. Si l'on change de modèle d'embedding, il faut reconstruire l'index et refaire ces mesures.






