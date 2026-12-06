# Choix de conception (Partie 1)

1. **Source** : CFPB Consumer Complaint Database, via la copie Hugging Face `Mouwiya/cfpb-consumer-complaints`
   (fichiers parquet 00005 et 00025). Licence indiquée « other » sur la fiche : citer le CFPB comme source d'origine.
2. **Langue** : textes en **anglais**. Les modules NLP (mots vides, mots-clés, urgence) doivent être en anglais.
3. **Exclusion de « Credit reporting or other personal consumer reports »** : ≈ 91 % des réclamations de l'année ;
   la garder aurait produit un déséquilibre extrême (une baseline majoritaire aurait ≈ 91 % d'accuracy).
4. **Échantillonnage** : plafond de 2 500 réclamations par produit avant nettoyage, uniquement des réclamations avec texte.
   L'échantillon n'est donc **pas représentatif** de la distribution réelle des produits.
5. **Fusion de libellés** (voir `data/label_map.json`) : « Credit card » et « Prepaid card » → « Credit card or prepaid card » ;
   « Payday loan, title loan, or personal loan » → « Payday loan, title loan, personal loan, or advance loan ».
6. **Jetons de masquage** : le CFPB masque déjà des données par « XXXX » ; ils sont remplacés par `[MASQUE]` (et `XX/XX/AAAA` par `[DATE]`).
   Ces jetons n'ont aucun sens métier : le prétraitement (Membre 2) devrait les supprimer.
7. **Catégories critiques** : à définir par le groupe. La colonne `Issue` (dans `data/raw/complaints_sample.csv`) contient des sujets plus
   fins (ex. fraude/arnaque) utilisables pour les règles d'urgence ; elle n'est pas conservée dans `complaints_clean.csv`.
8. **Correctif d'anonymisation (06/12/2026)** : deux défauts de `src/data_prep.py` laissaient passer des données
   dans `complaints_clean.csv` : les masques CFPB « XXXX » collés à un mot (« XXXXand », « XXXX2025 »), non reconnus
   à cause de la limite de mot `\b` de la regex, et les noms précédés d'un titre suivi d'un point (« Mr. X »). Les règles ont été corrigées
   et, le fichier brut n'étant pas versionné, `src/patch_clean.py` les a ré-appliquées au fichier propre :
   **712 textes modifiés, 998 remplacements `[MASQUE]` et 5 `[NOM]`**. Nombre de lignes, `complaint_id` et `split.csv`
   inchangés (vérifiés par assert). Les comptes du tableau « Anonymisation » de `data_dictionary.md` et de
   `reports/cleaning_log.json` correspondent à la préparation initiale et n'incluent pas ce correctif.
9. **Correction manuelle ponctuelle** : 1 texte contenait le nom d'un tiers sans titre devant (« Prénom Nom, Attorney »),
   non détecté par les règles. `src/patch_clean.py` (`MANUAL_FIXES`) cible ce texte par son `complaint_id` et remplace,
   dans ce texte uniquement, les deux mots en majuscule placés juste avant « , Attorney » par `[NOM]` : le nom n'est écrit
   dans aucun fichier du dépôt. Un assert vérifie qu'aucun texte ne contient plus « Prénom Nom, Attorney »
   (hors mots institutionnels comme « State » ou « Court »).
