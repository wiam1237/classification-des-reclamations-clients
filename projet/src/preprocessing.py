"""Partie 2 - Prétraitement textuel partagé (entraînement ET API).

Le texte reçu est celui de `complaints_clean.csv` (déjà anonymisé, casse conservée).
Cette fonction est appliquée UNE SEULE FOIS : par le pipeline TF-IDF du Membre 3
(`TfidfVectorizer(preprocessor=preprocess)`) et donc automatiquement par l'API.

    from src.preprocessing import preprocess, tokenize
    preprocess("I was NOT refunded on [DATE] ! [MASQUE] bank")
    # -> 'i was not refunded on bank'

Choix (dataset CFPB en anglais à 99,7 %) :
- minuscules ;
- suppression des jetons d'anonymisation ([MASQUE], [DATE], [EMAIL]...) et des masques CFPB
  « XXXX » restés collés à un mot : aucun sens métier ;
- suppression des chiffres, de la ponctuation et des symboles (apostrophes internes conservées : "didn't") ;
- mots vides anglais OPTIONNELS (remove_stopwords=True) ; les négations sont toujours conservées.
"""
from __future__ import annotations

import re
import unicodedata

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

# Jetons produits par src/data_prep.py (Membre 1)
_RE_PLACEHOLDER = re.compile(
    r"\[(?:MASQUE|DATE|EMAIL|URL|IBAN|CARTE|COMPTE|TELEPHONE|NUMERO|NOM)\]", re.I)
# Masques CFPB « XXXX » restés collés à un mot ou un nombre (ex. « XXXXand », « XXXX2025 ») :
# en MAJUSCULES uniquement, pour ne pas toucher à des mots comme « Exxon ».
_RE_CFPB_MASK = re.compile(r"X{2,}")
_RE_APOS = re.compile(r"[’‘`´]")
_RE_NON_LETTER = re.compile(r"[^a-z'\s]")  # chiffres, ponctuation, symboles
_RE_EDGE_APOS = re.compile(r"(?<![a-z])'|'(?![a-z])")  # apostrophes isolées ou en bord de mot
_RE_SPACES = re.compile(r"\s+")

# Négations : changent le sens d'une plainte -> jamais supprimées
NEGATIONS = frozenset({
    "no", "not", "nor", "never", "none", "nothing", "nobody", "nowhere", "neither",
    "cannot", "cant", "can't", "don't", "doesn't", "didn't", "won't", "wouldn't",
    "isn't", "aren't", "wasn't", "weren't", "haven't", "hasn't", "hadn't",
    "couldn't", "shouldn't", "without",
})
STOP_WORDS = frozenset(ENGLISH_STOP_WORDS) - NEGATIONS


def preprocess(text: object, remove_stopwords: bool = False) -> str:
    """Normalise un texte de réclamation. Retourne une chaîne (mots séparés par un espace).

    `None`/NaN -> chaîne vide. Le texte original n'est jamais modifié (fonction pure).
    """
    if text is None or (isinstance(text, float) and text != text):  # NaN
        return ""
    s = unicodedata.normalize("NFKD", str(text))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))  # accents -> lettres simples
    s = _RE_PLACEHOLDER.sub(" ", s)
    s = _RE_CFPB_MASK.sub(" ", s)
    s = _RE_APOS.sub("'", s).lower()
    s = _RE_NON_LETTER.sub(" ", s)
    s = _RE_EDGE_APOS.sub(" ", s)
    tokens = s.split()
    if remove_stopwords:
        tokens = [t for t in tokens if t not in STOP_WORDS]
    return " ".join(tokens)


def preprocess_with_stopwords(text: object) -> str:
    """Variante « avec suppression des mots vides » (utilisable comme `preprocessor=` sklearn)."""
    return preprocess(text, remove_stopwords=True)


def tokenize(text: str) -> list[str]:
    """Tokenisation sur les espaces d'un texte DÉJÀ prétraité."""
    return text.split()


def preprocess_series(texts, remove_stopwords: bool = False):
    """Applique `preprocess` à une série pandas (renvoie une nouvelle série)."""
    return texts.map(lambda t: preprocess(t, remove_stopwords=remove_stopwords))


__all__ = ["preprocess", "preprocess_with_stopwords", "tokenize", "preprocess_series",
           "STOP_WORDS", "NEGATIONS"]
