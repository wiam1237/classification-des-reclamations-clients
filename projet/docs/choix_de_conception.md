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
