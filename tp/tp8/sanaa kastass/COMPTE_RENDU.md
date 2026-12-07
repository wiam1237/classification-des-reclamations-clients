# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** G2  ·  **Membres :** sanaa kastass  ·  **Date :** 07/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
NAME                    ID              SIZE      MODIFIED
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    16 minutes ago
qwen2.5:1.5b            65ec06548149    986 MB    18 minutes ago
llama3.2:latest         a80c4f17acd5    2.0 GB    3 months ago
```

Dernière ligne des tests ciblés avant d'écrire le moindre code :

```
16 failed, 7 passed
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 0  ·  Avec : 5

Ces réponses sont restées conformes aux attentes avec le schéma imposé. Sans schéma, le modèle a ajouté des blocs Markdown, des noms de champs incorrects ou des valeurs libres.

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
        except ValidationError as erreur:
            if essai == 1:
                break
            consigne += (
                f"\n\nRéponse invalide : {erreur}. "
                "Corrige les champs et rends uniquement le JSON."
            )

    raise ValueError("Le LLM n'a pas produit de JSON valide")
```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
MESSAGE=la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin
{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
real 2.94 s

MESSAGE=Compresseur C2 : bruit métallique au démarrage, rien d'urgent
{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}
real 0.93 s
```

Les trois autres sorties ont été :

```
fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine
{"machine": "T1", "symptome": "fuite", "urgence": 2, "temperature_c": null}
real 0.91 s

convoyeur 4 à l'arrêt complet, la ligne est bloquée
{"machine": "Convoyeur 4", "symptome": "arret", "urgence": 3, "temperature_c": null}
real 0.99 s

pompe P7 un peu chaude (62 degrés) mais tourne normalement
{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}
real 1.00 s
```

Un incident **valide mais faux** que vous avez obtenu :

- Message : `pompe P7 un peu chaude (62 degrés) mais tourne normalement`
- Réponse : `{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}`
- Ce qui est faux ou discutable : le texte indique que la pompe tourne normalement. Une urgence `2` semble trop élevée; `1` aurait été plus cohérent avec la formulation « un peu chaude » et « tourne normalement ». Le symptôme aurait pu être `surchauffe` au lieu de `autre` selon le seuil réel appliqué.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

Prediction : les morceaux de 150 mots devraient avoir le meilleur hit@3 car ils conservent davantage de contexte. Les morceaux de 30 mots pourraient avoir le meilleur hit@1 car ils sont plus précis. Mesure : 150 mots obtiennent le meilleur hit@3 (0,87 contre 0,80), tandis que les deux tailles ont le même hit@1 (0,67).

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    if taille <= 0:
        raise ValueError("La taille doit être strictement positive")
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")

    mots = texte.split()
    if not mots:
        return []

    pas = taille - chevauchement
    morceaux = []
    debut = 0
    while debut + taille < len(mots):
        morceaux.append(" ".join(mots[debut:debut + taille]))
        debut += pas
    morceaux.append(" ".join(mots[debut:]))
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    if k <= 0:
        return []

    vecteur_question = normaliser(embed([question])[0:1])[0]
    scores = index.vecteurs @ vecteur_question
    indices = np.argsort(scores)[-min(k, len(index.morceaux)):][::-1]

    return [
        {
            "source": index.morceaux[i]["source"],
            "texte": index.morceaux[i]["texte"],
            "score": round(float(scores[i]), 3),
        }
        for i in indices
    ]
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
Taille 30, chevauchement 5 :
98 morceaux de 30 mots (chevauchement 5), vecteurs de 1024 nombres, 4 s
hit@3 = 0.80 (12/15 questions)
hit@1 = 0.67 (10/15 questions)

Taille 150, chevauchement 30 :
22 morceaux de 150 mots (chevauchement 30), vecteurs de 1024 nombres, 3 s
hit@3 = 0.87 (13/15 questions)
hit@1 = 0.67 (10/15 questions)
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30 mots, chevauchement 5 | 98 | 4 | 0,67 | 0,80 |
| 150 mots, chevauchement 30 | 22 | 3 | 0,67 | 0,87 |

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

Avec la question « Le moteur de la presse est brûlant, faut-il l'arrêter ? » :

- Taille 30 : le meilleur résultat est `notice_convoyeur.md` avec un score de `0.563`, puis `rapport_incident_2025_01.md` (`0.550`) et `rapport_incident_2024_03.md` (`0.548`). Le bon résultat `procedure_surchauffe.md` n'arrive pas dans les trois premiers.
- Taille 150 : le meilleur résultat est `rapport_incident_2024_03.md` avec `0.595`, suivi de `procedure_surchauffe.md` (`0.531`) et `procedure_consignation.md` (`0.493`).

La sémantique semble favoriser « moteur », « presse », « arrêt » ou « panne » dans des documents proches mais pas dans la bonne procédure. Le terme « brûlant » peut être rapproché de plusieurs contextes, et les morceaux courts coupent parfois une réponse de son contexte. Avec 150 mots, la bonne procédure remonte malgré tout dans les trois premiers.

## 4. Décision : l'ADR 007 « taille des morceaux »

L'ADR a été créée dans `docs/adr/007-taille-des-morceaux.md` et documente les deux configurations mesurées.

## 5. Questions de compréhension

1. `extraire_incident` reçoit le LLM en paramètre pour permettre de remplacer facilement Ollama par un faux LLM dans les tests. Sans injection, la CI dépendrait d'Ollama, du réseau local et du modèle installé, avec des sorties non déterministes. La fonction resterait difficile à tester hors environnement réel.

2. Le test avec le faux LLM vérifie que la fonction renvoie une erreur Pydantic au premier appel et que la réponse suivante est acceptée. Il ne prouve pas que le vrai modèle corrigera ses erreurs. Il montre uniquement la capacité du code à tenter une seconde requête.

3. L'index et les questions doivent utiliser le même modèle d'embedding. Les vecteurs sont construits dans un espace vectoriel propre à ce modèle : comparer des vecteurs produits par deux modèles n'aurait pas de signification fiable.

4. Un score cosinus de `0,40` est faible à moyen. Il peut indiquer une correspondance imparfaite ou un sujet vaguement voisin. Il faut surtout comparer les scores à ceux des autres morceaux de la même recherche et vérifier la présence de la réponse attendue.

## 6. Le rendu Git

Branche, commits, lien de la pull request et état de la CI : non disponibles dans l'environnement actuel. La commande `git status` indique que le dossier n'est pas initialisé comme dépôt Git. Il faudra initialiser ou restaurer le dépôt Git, créer une branche, ajouter les fichiers, faire un commit et ouvrir la pull request.

## 7. Ce qui reste flou

- Noms du groupe et des membres à renseigner.
- Mesure de la configuration par défaut de 60 mots avec chevauchement 15, si elle doit être conservée dans le compte rendu.
- URL de la pull request et résultat exact de la CI GitHub.
- Choix final de la taille des morceaux, à confirmer par l'ADR selon les besoins métier.
