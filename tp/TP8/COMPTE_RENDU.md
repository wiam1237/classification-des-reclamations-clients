# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** G2  ·  **Membres :** ERREYYADI Ouiam  ·  **Date :** 07/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
NAME                    ID              SIZE      MODIFIED
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    32 minutes ago
qwen2.5:1.5b            65ec06548149    986 MB    39 minutes ago
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
Non relevé avant le code (le polycopié attend : 16 failed, 57 passed).
Après les sprints : ======================= 73 passed, 4 warnings in 50.60s =======================
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans schéma imposé : 2 / 5  ·  Avec schéma imposé : 5 / 5

Pourquoi : sans schéma, le petit modèle invente des noms de champs ou des valeurs
hors liste ; avec le schéma, il ne peut écrire que ce qui le respecte.

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def extraire_incident(message: str, llm: LLM) -> Incident:
    """Demande au LLM de remplir le formulaire ; vérifie ; renvoie l'erreur une fois ; abandonne."""
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )
    for essai in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as err:
            if essai == 0:
                consigne += f"\n\nRéponse invalide : {err.errors()[0]['msg']}. Corrige et réponds en JSON."
    raise ValueError(f"Le LLM n'a pas produit de JSON valide (dernière réponse : {brut!r})")
```

Sortie de `python -m maintai.llm "..."` pour les 5 messages de `messages.txt`, et le temps de chaque réponse :

| # | Message | Réponse JSON | Temps (s) |
|---|---|---|---|
| 1 | la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin | `{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}` | 20,5 (inclut le chargement du modèle) |
| 2 | Compresseur C2 : bruit métallique au démarrage, rien d'urgent | `{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}` | 8,6 |
| 3 | fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine | `{"machine": "T1", "symptome": "fuite", "urgence": 2, "temperature_c": null}` | 8,5 |
| 4 | convoyeur 4 à l'arrêt complet, la ligne est bloquée | `{"machine": "Convoyeur 4", "symptome": "arret", "urgence": 3, "temperature_c": null}` | 8,6 |
| 5 | pompe P7 un peu chaude (62 degrés) mais tourne normalement | `{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}` | 9,7 |

Sortie brute du terminal (PowerShell, `Measure-Command { python -m maintai.llm "<message>" | Out-Default }` pour chaque ligne de `messages.txt`) :

```
=== Message 1 : la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin
{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
TotalSeconds : 20,4923532
=== Message 2 : Compresseur C2 : bruit métallique au démarrage, rien d'urgent
{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}
TotalSeconds : 8,5583085
=== Message 3 : fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine
{"machine": "T1", "symptome": "fuite", "urgence": 2, "temperature_c": null}
TotalSeconds : 8,4571914
=== Message 4 : convoyeur 4 à l'arrêt complet, la ligne est bloquée
{"machine": "Convoyeur 4", "symptome": "arret", "urgence": 3, "temperature_c": null}
TotalSeconds : 8,6491917
=== Message 5 : pompe P7 un peu chaude (62 degrés) mais tourne normalement
{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}
TotalSeconds : 9,6820687
```

Avec le schéma imposé, les 5 réponses sont valides (5 / 5), comme prévu. Le premier temps (20,5 s) inclut le chargement de qwen2.5:1.5b en mémoire ; les suivants tournent autour de 8,5 à 9,7 s. Le cas « sans schéma imposé » n'a pas été mesuré : `python -m maintai.llm` passe toujours par `ollama_incident`, qui impose le schéma.

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

- **Message :** la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin
- **Réponse du LLM :** `{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}`
- **Ce qui est faux :** le message décrit deux symptômes, une surchauffe (85 °C) et une vibration forte, mais le formulaire n'en garde qu'un : la surchauffe est perdue. Pydantic accepte la réponse, puisque « vibration » fait partie de la liste, alors qu'un technicien qui la lirait n'enverrait que la procédure vibration. Autres réponses discutables : le message 5 met « autre » et une urgence de 2 pour une pompe qui « tourne normalement », et le message 3 met une urgence de 2 pour une fuite qui grandit, et sa machine est réduite à « T1 ».

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

- Meilleur hit@3 (30 ou 150 mots) : 150 mots
- Meilleur hit@1 (30 ou 150 mots) : 30 mots
- Pourquoi : un grand morceau contient plus souvent tout le passage, donc il est
  souvent dans le top 3 ; un petit morceau est plus précis et a plus de chances
  d'être le premier, mais il peut couper la réponse.

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    pas = taille - chevauchement
    morceaux = []
    for debut in range(0, len(mots), pas):
        morceaux.append(" ".join(mots[debut:debut + taille]))
        if debut + taille >= len(mots):  # le dernier morceau atteint la fin : aucun mot perdu
            break
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    q = normaliser(embed([question]))[0]
    scores = index.vecteurs @ q
    meilleurs = np.argsort(scores)[::-1][:k]
    return [
        {"source": index.morceaux[i]["source"], "texte": index.morceaux[i]["texte"],
         "score": round(float(scores[i]), 3)}
        for i in meilleurs
    ]
```

Top 3 de `python -m maintai.rag.index --question "Que faire si la vibration dépasse 15 mm/s ?"` (index 60, 15) :

```
0.666  procedure_vibration.md           # Procédure : vibration anormale Cette procédure s'applique à toutes l...
0.635  procedure_vibration.md           et 15 mm/s, la machine reste en service mais une inspection est progra...
0.577  procedure_vibration.md           dans le registre de maintenance. La remise en service n'est autorisée ...
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour les trois réglages :

```
PS> Measure-Command { python -m maintai.rag.index | Out-Default }
55 morceaux de 60 mots (chevauchement 15), vecteurs de 1024 nombres, 87 s -> C:\Users\pc\Desktop\classification-des-reclamations-clients\tp\TP8\index
TotalSeconds : 87,7792293
PS> python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
PS> python -m maintai.rag.evaluate -k 1
hit@1 = 0.60 (9/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
  ratée : La bande transporteuse ne bouge plus, que vérifier en premier ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?

PS> Measure-Command { python -m maintai.rag.index --taille 30 --chevauchement 10 | Out-Default }
118 morceaux de 30 mots (chevauchement 10), vecteurs de 1024 nombres, 107 s -> C:\Users\pc\Desktop\classification-des-reclamations-clients\tp\TP8\index
TotalSeconds : 108,0356807
PS> python -m maintai.rag.evaluate
hit@3 = 0.80 (12/15 questions)
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
PS> python -m maintai.rag.evaluate -k 1
hit@1 = 0.53 (8/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
  ratée : Combien de temps faut-il pour recharger un chariot élévateur ?

PS> Measure-Command { python -m maintai.rag.index --taille 150 --chevauchement 30 | Out-Default }
22 morceaux de 150 mots (chevauchement 30), vecteurs de 1024 nombres, 65 s -> C:\Users\pc\Desktop\classification-des-reclamations-clients\tp\TP8\index
TotalSeconds : 65,6561082
PS> python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?
PS> python -m maintai.rag.evaluate -k 1
hit@1 = 0.67 (10/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
  ratée : Que se passe-t-il si la pompe tourne sans eau ?
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?
```

| Taille, chevauchement | Morceaux | Index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 60, 15 | 55 | 87,8 | 0,60 (9/15) | 0,87 (13/15) |
| 30, 10 | 118 | 108,0 | 0,53 (8/15) | 0,80 (12/15) |
| 150, 30 | 22 | 65,7 | 0,67 (10/15) | 0,87 (13/15) |

**Nos prédictions face aux mesures.** Pour le hit@3, nous avions prévu 150 mots : c'est juste face à 30 mots (0,87 contre 0,80), mais 150 mots ne fait qu'égaler le réglage par défaut 60 mots (0,87). Pour le hit@1, nous nous sommes trompés : 30 mots donne le **plus mauvais** hit@1 (0,53) et 150 mots le meilleur (0,67). Les petits morceaux ne sont donc pas « plus précis » : ils coupent la réponse ou perdent le contexte qui les relie à la question.

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

- **Question ratée :** « Où faut-il jeter les chiffons pleins d'huile ? » (réglage 150, 30 ; attendu : `manuel_atelier.md`, contenant « fût rouge »)
- **Morceau rendu à la place (source et début du texte) :** en premier, avec un score de 0,434, `manuel_atelier.md` : « les poubelles ordinaires. Les huiles usagées sont vidées dans la cuve de récupération de 1 000 litres, vidée chaque trimestre… ». Viennent ensuite `procedure_lubrification.md` (0,369) et `notice_tour.md` (0,347). Sortie de `python -m maintai.rag.index --question "Où faut-il jeter les chiffons pleins d'huile ?"` :
  ```
  0.434  manuel_atelier.md                les poubelles ordinaires. Les huiles usagées sont vidées dans la cuve ...
  0.369  procedure_lubrification.md       # Procédure : lubrification des roulements Un roulement mal graissé ch...
  0.347  notice_tour.md                   # Notice : tour à commande numérique TN-400 (tours T1 et T2) ## Descri...
  ```
- **Pourquoi, selon nous :** c'est le bon document, mais la réponse est dans le morceau voisin. Voici le texte exact du morceau de l'index 150, 30 qui contient « fût rouge » (`manuel_atelier.md`, morceau n° 1, 150 mots) :
  ```
  sur simple présentation de l'ancien. ## 3. Réseau d'air comprimé Les compresseurs C1 et C2 alimentent un réseau commun. La pression de service du réseau est de 6 bar aux prises murales. Une chute de pression sous 5 bar le matin indique souvent une fuite sur le réseau pendant la nuit : faire le tour des raccords avec un détecteur à ultrasons. ## 4. Éclairage et électricité Les tubes défectueux sont signalés au service électrique, qui intervient dans les 48 heures. Aucune intervention sur une armoire électrique n'est faite par le personnel de maintenance mécanique, même pour réarmer un disjoncteur principal. ## 5. Déchets Les chiffons et absorbants souillés d'huile vont dans le fût rouge du local technique, jamais dans les poubelles ordinaires. Les huiles usagées sont vidées dans la cuve de récupération de 1 000 litres, vidée chaque trimestre par une entreprise agréée. Les copeaux métalliques sont triés :
  ```
  La section « Déchets » ne commence qu'au mot n° 102 sur 150, et « fût » est le mot n° 114. Les 100 premiers mots parlent d'air comprimé et d'électricité : le vecteur du morceau est dilué. Pour cette question, ce morceau n'arrive qu'au **4e rang** (score 0,330), juste derrière le top 3. Le morceau suivant commence au chevauchement des 30 derniers mots, par « les poubelles ordinaires. Les huiles usagées… ». La phrase du fût rouge s'arrête juste avant, à quelques mots près, et ce morceau n'a gardé que « …jamais dans les poubelles ordinaires ». Il parle de déchets et d'huile, comme la question, d'où son score de 0,434, mais il a perdu « fût rouge ». C'est l'inconvénient des grands morceaux : un seul vecteur mélange plusieurs sujets, et la réponse peut tomber juste à côté du chevauchement.

## 4. Décision : l'ADR 007 « taille des morceaux »

Copiez `docs/adr/000-modele.md` en `docs/adr/007-taille-des-morceaux.md` et remplissez-le avec **vos** mesures.

## 5. Questions de compréhension

1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?
2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?
3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?
4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?

**Réponses.**

1. Le LLM est passé en paramètre pour que les tests puissent fournir un faux LLM, une simple fonction Python, rapide et déterministe, qui rend la réponse voulue (valide ou invalide). Sans ce paramètre, `extraire_incident` appellerait toujours Ollama : dans la CI de GitHub, aucun serveur Ollama ne tourne, donc les tests échoueraient avec une `httpx.ConnectError` (et seraient lents et non reproductibles en local).
2. Non. Ce test utilise un faux LLM qui rend d'abord une réponse invalide puis une réponse valide, écrites à la main. Il prouve que **notre code** renvoie l'erreur une fois au LLM, accepte la seconde réponse si elle est valide, et sinon abandonne avec une `ValueError`. Il ne dit rien de la capacité du vrai qwen2.5:1.5b à comprendre le message d'erreur et à se corriger.
3. Chaque modèle d'embedding construit son propre espace de vecteurs : les dimensions n'ont ni le même sens, ni parfois la même taille (1024 ici). Comparer par cosinus un vecteur de question calculé par un modèle avec des vecteurs de morceaux calculés par un autre revient à comparer des coordonnées de deux cartes différentes : le nombre obtenu n'a aucun sens. Si l'on change de modèle, il faut reconstruire l'index.
4. 0,40, c'est faible. Le polycopié donne 0,634 pour deux phrases de sens voisin et 0,38 pour deux phrases sans rapport : 0,40 est donc plus proche de « sans rapport ». Dans nos mesures, les bons morceaux sortent vers 0,53 à 0,67, et le mauvais morceau rendu pour les chiffons avait 0,434. Un score ne se lit pas seul : il se compare aux autres scores du même modèle, pour la même question.

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :

- **Branche :** `tp8`, poussée sur `origin/tp8` (`git push -u origin tp8`).
- **Commit :** `4227f85 TP8 : sprints 1 et 2, compte rendu et ADR 007` (74 fichiers : `tp/TP8` et `.github/workflows/ci.yml`, qui fait désormais travailler la CI dans `tp/TP8`).
- **Pull request tp8 → main :** https://github.com/wiam1237/classification-des-reclamations-clients/pull/new/tp8
- **CI :** en local, `ruff check maintai tests ui` donne « All checks passed! » et `python -m pytest` donne « 73 passed, 4 warnings ». État de la CI sur GitHub : à relever après l'ouverture de la PR.

## 7. Ce qui reste flou

…
