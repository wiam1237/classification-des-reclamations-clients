# Rapport d'analyse exploratoire (EDA)

*Généré automatiquement par `src/eda.py` à partir de `data/processed/complaints_clean.csv`.*

## 1. Volumétrie
- Lignes brutes : **16995** → après nettoyage : **16481**
- Catégories : **9**

| Raison de suppression | Lignes |
|---|---|
| texte_manquant_ou_vide | 0 |
| etiquette_manquante | 0 |
| texte_trop_court_<10_caracteres | 0 |
| doublon_conflictuel_(meme_texte_etiquettes_differentes) | 23 |
| doublon_exact | 491 |
| categorie_rare_<10 | 0 |

## 2. Répartition des catégories
| Catégorie | Nb | Part |
|---|---|---|
| Credit card or prepaid card | 4581 | 27.8% |
| Checking or savings account | 2499 | 15.2% |
| Debt collection | 2359 | 14.3% |
| Mortgage | 1998 | 12.1% |
| Money transfer, virtual currency, or money service | 1877 | 11.4% |
| Vehicle loan or lease | 1266 | 7.7% |
| Student loan | 990 | 6.0% |
| Payday loan, title loan, personal loan, or advance loan | 767 | 4.7% |
| Debt or credit management | 144 | 0.9% |

- Ratio classe la plus fréquente / la plus rare : **31.8:1**

![Répartition](figures/class_distribution.png)

## 3. Longueur des textes
| Statistique | Mots | Caractères |
|---|---|---|
| count | 16481.0 | 16481.0 |
| mean | 226.1 | 1301.9 |
| std | 257.3 | 1507.0 |
| min | 3.0 | 11.0 |
| 5% | 28.0 | 156.0 |
| 50% | 165.0 | 938.0 |
| 95% | 606.0 | 3562.0 |
| max | 5635.0 | 36914.0 |

![Longueur](figures/text_length.png)

## 4. Langues observées
| Langue | Nb | Part |
|---|---|---|
| en | 16432 | 99.7% |
| unknown | 49 | 0.3% |

Détection par heuristique (mots courants) : à confirmer par lecture d'un échantillon.

![Langues](figures/language_distribution.png)

## 5. Mots les plus fréquents (≥ 4 lettres, sans filtrage de mots vides)
masque (156324), that (54163), they (38168), this (37886), have (31354), account (30019), with (29227), date (27450), from (20598), credit (19820), bank (14477), card (12509), payment (12445), been (12152), would (11437), them (11114), loan (10048), which (9816), told (9660), received (9468)

## 6. Points d'attention pour l'équipe
- Déséquilibre marqué (ratio 31.8:1) : utiliser le F1 **macro**, un split stratifié et envisager `class_weight='balanced'` (Membre 3).
- La baseline majoritaire atteindrait ≈ **27.8%** d'accuracy en prédisant « Credit card or prepaid card » : l'accuracy seule est trompeuse.
- Plusieurs langues détectées : le prétraitement (mots vides, mots-clés) doit en tenir compte (Membre 2).
- 12 textes très courts (< 5 mots) : peu informatifs, à surveiller.
- Contrôle d'anonymisation résiduelle : aucun motif sensible détecté automatiquement.
