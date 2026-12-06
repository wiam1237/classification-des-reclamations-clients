# Dictionnaire de données

## Source et licence
- **Source** : CFPB Consumer Complaint Database (copie Hugging Face : Mouwiya/cfpb-consumer-complaints)
- **Licence / conditions d'utilisation** : Données publiques du CFPB ; fiche Hugging Face : « other », citer le CFPB comme source
- **Colonnes d'origine utilisées** : texte = `Consumer complaint narrative`, étiquette = `Product`
- **Risques** : un dataset public peut contenir des informations personnelles résiduelles que
  l'anonymisation automatique ne détecte pas (voir limites ci-dessous). Ne pas publier de données
  réelles sensibles.

## Fichier final : `data/processed/complaints_clean.csv`
| Colonne | Type | Description |
|---|---|---|
| complaint_id | entier | Identifiant d'origine du dataset (colonne `Complaint ID`), non nominatif |
| text | texte | Réclamation anonymisée et nettoyée (casse et négations conservées) |
| category | texte | Étiquette cible normalisée |
| language | texte | Langue estimée par heuristique ; valeurs observées : en (99.7%), unknown (0.3%) |

Fichier complémentaire : `data/processed/split.csv` (`complaint_id`, `split` = train/test),
split stratifié 80/20 avec graine `42`. Le jeu de test ne sert
ni au réglage ni à la sélection du modèle.

## Volumétrie
- Lignes brutes : **16995**
- Lignes après nettoyage : **16481**
- Catégories : **9**

### Lignes supprimées (avec justification)
| Raison | Lignes |
|---|---|
| texte_manquant_ou_vide | 0 |
| etiquette_manquante | 0 |
| texte_trop_court_<10_caracteres | 0 |
| doublon_conflictuel_(meme_texte_etiquettes_differentes) | 23 |
| doublon_exact | 491 |
| categorie_rare_<10 | 0 |

### Catégories
| Catégorie | Nb | Part | Signification |
|---|---|---|---|
| Credit card or prepaid card | 4581 | 27.8% | Problèmes de cartes de crédit ou prépayées : frais, intérêts, litiges de transactions, fraude, facturation. |
| Checking or savings account | 2499 | 15.2% | Comptes courants ou d'épargne : blocage ou fermeture de compte, frais, transactions non autorisées, dépôts retenus. |
| Debt collection | 2359 | 14.3% | Recouvrement de dettes : sociétés de recouvrement, dettes contestées ou non dues, harcèlement, communication abusive. |
| Mortgage | 1998 | 12.1% | Prêts immobiliers : paiements, escrow, assurance imposée, gestion du prêt, modification, saisie. |
| Money transfer, virtual currency, or money service | 1877 | 11.4% | Transferts d'argent, applications de paiement, cryptomonnaies, mandats : fonds bloqués, comptes suspendus, arnaques. |
| Vehicle loan or lease | 1266 | 7.7% | Prêts ou locations de véhicules : taux, remboursement, reprise du véhicule, fraude à l'identité. |
| Student loan | 990 | 6.0% | Prêts étudiants : gestionnaires de prêt, remboursement, plans d'allègement, informations personnelles. |
| Payday loan, title loan, personal loan, or advance loan | 767 | 4.7% | Prêts à court terme ou personnels (prêts sur salaire, sur titre, avances) : conditions, arnaques, remboursement. |
| Debt or credit management | 144 | 0.9% | Services de gestion ou de règlement de dettes et de réparation de crédit : frais, promesses non tenues, remboursements. |

### Langues observées (heuristique)
| Langue | Nb | Part |
|---|---|---|
| en | 16432 | 99.7% |
| unknown | 49 | 0.3% |

## Anonymisation
Jetons utilisés : [EMAIL], [URL], [IBAN], [CARTE], [COMPTE], [TELEPHONE], [NUMERO], [DATE], [MASQUE], [NOM].

| Jeton | Remplacements |
|---|---|
| [DATE] | 24182 |
| [EMAIL] | 6 |
| [MASQUE] | 156514 |
| [NOM] | 13 |
| [NUMERO] | 8 |
| [URL] | 47 |

**Limites** : e-mails, URL, IBAN/RIB, numéros de carte, téléphones et numéros longs sont détectés par
expressions régulières ; les noms ne sont détectés que derrière un titre (« Monsieur X », « Mme X »,
« Mr. X », « Mrs. X ») ou « je m'appelle X » / « my name is X ». Les **noms sans titre devant**
(ex. « Prénom Nom, Attorney ») ne sont **pas** détectés automatiquement ; les adresses postales non plus.
Les cas repérés à la relecture sont corrigés à la main (voir `docs/choix_de_conception.md`).
Contrôle résiduel : {"emails": 0, "urls": 0, "suites_de_chiffres_>=9": 0}.

## Règles de nettoyage appliquées
1. Suppression des textes/étiquettes manquants ou vides.
2. Anonymisation (ci-dessus), puis entités HTML, Unicode NFC, caractères de contrôle, espaces.
3. **Aucun mot supprimé** (négations conservées : « pas, jamais, aucun / not, never, no ») ; casse conservée.
4. Textes de moins de 10 caractères supprimés.
5. Étiquettes : espaces/Unicode normalisés, variantes de casse fusionnées. Modifications : {"Credit card": "Credit card or prepaid card", "Prepaid card": "Credit card or prepaid card", "Payday loan, title loan, or personal loan": "Payday loan, title loan, personal loan, or advance loan"}.
6. Doublons conflictuels (même texte, étiquettes différentes) supprimés et listés dans `reports/label_conflicts.csv` ; doublons exacts dédupliqués.
7. Catégories de moins de 10 réclamations supprimées : {}.
