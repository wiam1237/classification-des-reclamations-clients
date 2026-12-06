"""Partie 2 - Modèles de référence (baselines) : majoritaire et mots-clés.

Usage (depuis projet/) :

    python -m src.baseline

Produit :
- reports/baseline_results.csv          métriques globales par baseline (jeu de TEST commun)
- reports/baseline_per_class.csv        précision / rappel / F1 par catégorie et par baseline
- reports/baseline_confusion_<nom>.csv  matrices de confusion

Règles anti-fuite (plan G2) :
- la classe majoritaire et l'ordre de départage sont calculés sur le TRAIN uniquement ;
- le dictionnaire de mots-clés est écrit à partir de la signification des catégories
  (docs/categories.md) et peut être vérifié sur le train ; il ne doit PAS être ajusté
  en regardant les résultats sur le test.
"""
from __future__ import annotations

import argparse
import re
from collections import Counter
from pathlib import Path

import pandas as pd
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_recall_fscore_support)

from src.preprocessing import preprocess

ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------------------
# Dictionnaire de mots-clés (anglais, minuscules, déjà au format de preprocess()).
# Un terme peut être une expression de plusieurs mots ; il est cherché en mot entier.
# Limites : vocabulaire partagé entre catégories (ex. « loan », « payment », « fraud »)
# -> on évite les termes trop génériques ; les étiquettes CFPB sont choisies par le
# consommateur et donc bruitées.
# ---------------------------------------------------------------------------
KEYWORDS: dict[str, list[str]] = {
    "Credit card or prepaid card": [
        "credit card", "prepaid card", "prepaid", "card", "cardholder", "credit limit",
        "annual fee", "apr", "statement balance", "minimum payment", "rewards", "cash back",
        "points", "chargeback", "balance transfer", "amex", "american express", "discover",
        "capital one", "synchrony",
    ],
    "Checking or savings account": [
        "checking account", "savings account", "checking", "savings", "overdraft",
        "overdraft fee", "nsf", "insufficient funds", "debit card", "deposit", "deposited",
        "atm", "branch", "account closed", "closed my account", "direct deposit",
        "hold on", "withdrawal", "bank account",
    ],
    "Debt collection": [
        "debt collector", "collection agency", "collections", "collector", "collection",
        "debt", "owe", "validation", "validate", "verification of debt", "fdcpa",
        "harass", "harassing", "harassment", "calling me", "not my debt", "sued", "lawsuit",
        "judgment", "garnishment",
    ],
    "Mortgage": [
        "mortgage", "escrow", "foreclosure", "home loan", "refinance", "refinancing",
        "loan modification", "modification", "forbearance", "servicer", "property tax",
        "homeowners insurance", "home", "house", "property", "heloc", "rocket mortgage",
        "mr cooper", "closing costs", "pmi",
    ],
    "Money transfer, virtual currency, or money service": [
        "money transfer", "wire transfer", "wire", "zelle", "venmo", "cash app", "cashapp",
        "paypal", "western union", "moneygram", "remittance", "crypto", "cryptocurrency",
        "bitcoin", "coinbase", "wallet", "money order", "sent money", "transfer",
        "recipient", "scammer",
    ],
    "Vehicle loan or lease": [
        "car", "vehicle", "auto loan", "auto", "lease", "leased", "dealership", "dealer",
        "repossession", "repossessed", "repo", "title", "gap insurance", "truck",
        "car loan", "santander", "ally", "toyota", "honda", "ford credit",
    ],
    "Student loan": [
        "student loan", "student loans", "student", "navient", "nelnet", "mohela",
        "aidvantage", "fedloan", "great lakes", "sallie mae", "pslf",
        "public service loan forgiveness", "income driven", "idr", "forgiveness",
        "department of education", "college", "university", "tuition", "school",
    ],
    "Payday loan, title loan, personal loan, or advance loan": [
        "payday", "payday loan", "personal loan", "title loan", "installment loan",
        "advance", "cash advance", "lender", "high interest", "tribal", "loan app",
        "opploans", "lendingclub", "upstart", "oportun", "earnin", "brigit",
        "borrowed",
    ],
    "Debt or credit management": [
        "debt settlement", "debt relief", "debt management", "credit repair",
        "credit counseling", "settlement company", "consolidation", "debt consolidation",
        "negotiate", "enrolled in", "program fees", "settle my debts", "freedom debt relief",
        "national debt relief", "accredited debt relief",
    ],
}


def _compile(keywords: dict[str, list[str]], remove_stopwords: bool = False
             ) -> dict[str, re.Pattern]:
    """Une regex par catégorie : termes en mot entier, les plus longs d'abord.

    Les mots-clés passent par le MÊME prétraitement que les textes (sinon une expression
    comme « enrolled in » ne correspondrait plus une fois les mots vides retirés).
    """
    out = {}
    for cat, terms in keywords.items():
        norm = {preprocess(t, remove_stopwords=remove_stopwords) for t in terms}
        norm = sorted((t for t in norm if t), key=len, reverse=True)
        out[cat] = re.compile(r"\b(?:" + "|".join(map(re.escape, norm)) + r")\b")
    return out


# ---------------------------------------------------------------------------
# Baselines
# ---------------------------------------------------------------------------


class MajorityBaseline:
    """Prédit toujours la classe la plus fréquente du TRAIN."""

    name = "majoritaire"

    def fit(self, texts, labels) -> "MajorityBaseline":
        self.majority_ = Counter(labels).most_common(1)[0][0]
        return self

    def predict(self, texts) -> list[str]:
        return [self.majority_] * len(texts)


class KeywordBaseline:
    """Baseline par règles : compte les occurrences de mots-clés par catégorie.

    - Catégorie prédite = celle qui a le plus de correspondances.
    - Égalité : on départage par la fréquence de la catégorie dans le TRAIN (la plus
      fréquente gagne) -> déterministe et sans fuite.
    - Aucune correspondance : repli sur la classe majoritaire du TRAIN.
    `self.last_stats_` indique combien de textes sont tombés dans chaque cas.
    """

    def __init__(self, keywords: dict[str, list[str]] | None = None,
                 remove_stopwords: bool = False, name: str | None = None):
        self.keywords = keywords or KEYWORDS
        self.remove_stopwords = remove_stopwords
        self.name = name or ("mots_cles_stopwords" if remove_stopwords else "mots_cles_simple")
        self._patterns = _compile(self.keywords, remove_stopwords)

    def fit(self, texts, labels) -> "KeywordBaseline":
        counts = Counter(labels)
        unknown = set(self.keywords) - set(counts)
        if unknown:
            raise ValueError(f"Catégories du dictionnaire absentes des données : {unknown}")
        self.priority_ = [c for c, _ in counts.most_common()]  # ordre de départage
        self.majority_ = self.priority_[0]
        return self

    def scores(self, text: str) -> dict[str, int]:
        clean = preprocess(text, remove_stopwords=self.remove_stopwords)
        return {cat: len(p.findall(clean)) for cat, p in self._patterns.items()}

    def predict_one(self, text: str) -> tuple[str, str]:
        """Retourne (catégorie, cas) avec cas ∈ {'match', 'egalite', 'aucun_mot_cle'}."""
        sc = self.scores(text)
        best = max(sc.values())
        if best == 0:
            return self.majority_, "aucun_mot_cle"
        tied = [c for c, v in sc.items() if v == best]
        if len(tied) == 1:
            return tied[0], "match"
        return min(tied, key=self.priority_.index), "egalite"

    def predict(self, texts) -> list[str]:
        preds, cases = [], Counter()
        for t in texts:
            p, case = self.predict_one(t)
            preds.append(p)
            cases[case] += 1
        n = max(len(preds), 1)
        self.last_stats_ = {k: cases.get(k, 0) / n for k in ("match", "egalite", "aucun_mot_cle")}
        return preds


# ---------------------------------------------------------------------------
# Données et évaluation
# ---------------------------------------------------------------------------


def load_split(root: Path = ROOT) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Charge le dataset propre + le split commun (Membre 1). Retourne (train, test)."""
    data = pd.read_csv(root / "data" / "processed" / "complaints_clean.csv")
    split = pd.read_csv(root / "data" / "processed" / "split.csv")
    df = data.merge(split, on="complaint_id", how="inner", validate="one_to_one")
    if len(df) != len(data):
        raise ValueError("split.csv ne couvre pas toutes les lignes de complaints_clean.csv")
    return (df[df["split"] == "train"].reset_index(drop=True),
            df[df["split"] == "test"].reset_index(drop=True))


def evaluate(name: str, y_true, y_pred, labels: list[str]) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    """Métriques globales, tableau par classe et matrice de confusion."""
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    per_class = pd.DataFrame({"baseline": name, "category": labels, "precision": p,
                              "recall": r, "f1": f, "support": s})
    summary = {
        "baseline": name,
        "accuracy": accuracy_score(y_true, y_pred),
        "f1_macro": f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0),
        "f1_weighted": f1_score(y_true, y_pred, labels=labels, average="weighted", zero_division=0),
        "recall_macro": r.mean(),
        "precision_macro": p.mean(),
        "min_recall_class": labels[int(r.argmin())],
        "min_recall": r.min(),
        "n_test": len(y_true),
    }
    cm = pd.DataFrame(confusion_matrix(y_true, y_pred, labels=labels), index=labels, columns=labels)
    cm.index.name = "vraie \\ predite"
    return summary, per_class, cm


def run(root: Path = ROOT, verbose: bool = True) -> pd.DataFrame:
    train, test = load_split(root)
    labels = train["category"].value_counts().index.tolist()
    reports = root / "reports"
    reports.mkdir(parents=True, exist_ok=True)

    models = [MajorityBaseline(), KeywordBaseline(remove_stopwords=False),
              KeywordBaseline(remove_stopwords=True)]
    summaries, per_class_all = [], []
    for model in models:
        model.fit(train["text"], train["category"])
        y_pred = model.predict(test["text"])
        summary, per_class, cm = evaluate(model.name, test["category"], y_pred, labels)
        if isinstance(model, KeywordBaseline):
            summary.update({f"part_{k}": v for k, v in model.last_stats_.items()})
        summaries.append(summary)
        per_class_all.append(per_class)
        cm.to_csv(reports / f"baseline_confusion_{model.name}.csv")

    results = pd.DataFrame(summaries).round(4)
    results.to_csv(reports / "baseline_results.csv", index=False)
    pd.concat(per_class_all).round(4).to_csv(reports / "baseline_per_class.csv", index=False)
    if verbose:
        cols = ["baseline", "accuracy", "f1_macro", "recall_macro", "min_recall_class", "min_recall"]
        print(f"Train : {len(train)} | Test : {len(test)} | Catégories : {len(labels)}")
        print(results[cols].to_string(index=False))
    return results


def main() -> None:
    argparse.ArgumentParser(description="Baselines (Partie 2)").parse_args()
    run()


if __name__ == "__main__":
    main()
