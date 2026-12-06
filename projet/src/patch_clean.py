"""Correctif ponctuel de data/processed/complaints_clean.csv (sans le fichier brut).

Le fichier brut (data/raw/complaints_sample.csv) n'est pas versionné. Pour appliquer les
corrections d'anonymisation de src/data_prep.py (noms après « Mr. », masques « XXXX » collés)
ainsi que les corrections manuelles ponctuelles (MANUAL_FIXES),
on ré-applique anonymize_text puis clean_text à la colonne `text` du fichier propre.

Garanties (vérifiées par assert) : même nombre de lignes, mêmes complaint_id (dans le même
ordre), aucun doublon de texte créé, aucun « Prénom Nom, Attorney » restant.
split.csv n'est PAS modifié. Le script est idempotent (une 2e exécution ne change rien).

Usage (depuis projet/) :

    python -m src.patch_clean --dry-run   # affiche l'effet sans écrire
    python -m src.patch_clean
"""
from __future__ import annotations

import argparse
import re
from collections import Counter
from pathlib import Path

import pandas as pd

from src.data_prep import anonymize_text, clean_text

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "processed" / "complaints_clean.csv"

# Corrections manuelles ponctuelles (documentées dans docs/choix_de_conception.md) :
# nom d'un tiers sans titre devant, non détecté par les règles. Le nom lui-même n'est
# volontairement écrit nulle part : on cible le texte par son complaint_id et on remplace,
# dans ce texte uniquement, les deux mots en majuscule placés juste avant « , Attorney ».
_RE_TWO_CAPITALIZED_BEFORE_ATTORNEY = re.compile(r"\b[A-Z][a-z]+ [A-Z][a-z]+(?=, Attorney\b)")
MANUAL_FIXES: dict[int, re.Pattern] = {
    6738105: _RE_TWO_CAPITALIZED_BEFORE_ATTORNEY,
}

# Contrôle : aucun « <Prénom> <Nom>, Attorney » ne doit rester. Les mots institutionnels
# (« York State, Attorney », « Municipal Court, Attorney ») ne sont pas des noms de personne.
_INSTITUTIONS = r"(?:State|Court|County|City|General|Office|District|Department)"
_RE_NAME_ATTORNEY = re.compile(rf"\b[A-Z][a-z]+ (?!{_INSTITUTIONS}\b)[A-Z][a-z]+, Attorney\b")


def patch(df: pd.DataFrame) -> tuple[pd.DataFrame, Counter, int]:
    """Retourne (nouveau df, compteurs de remplacements, nb de textes modifiés)."""
    missing = set(MANUAL_FIXES) - set(df["complaint_id"])
    assert not missing, f"complaint_id à corriger absents du fichier : {missing}"
    totals: Counter = Counter()
    new_texts = []
    for cid, t in zip(df["complaint_id"], df["text"]):
        anon, counts = anonymize_text(t)
        totals.update(counts)
        if cid in MANUAL_FIXES:
            anon, n = MANUAL_FIXES[cid].subn("[NOM]", anon)
            if n:
                totals["[NOM] (correction manuelle)"] += n
        new_texts.append(clean_text(anon))
    out = df.copy()
    out["text"] = new_texts
    n_changed = int((out["text"] != df["text"]).sum())
    return out, totals, n_changed


def main() -> None:
    ap = argparse.ArgumentParser(description="Correctif d'anonymisation de complaints_clean.csv")
    ap.add_argument("--dry-run", action="store_true", help="n'écrit pas le fichier")
    a = ap.parse_args()

    df = pd.read_csv(CLEAN)
    new, totals, n_changed = patch(df)

    assert len(new) == len(df), "nombre de lignes modifié"
    assert new["complaint_id"].equals(df["complaint_id"]), "complaint_id modifiés"
    assert new["text"].duplicated().sum() == df["text"].duplicated().sum() == 0, "doublons de texte créés"
    left = new.loc[new["text"].str.contains(_RE_NAME_ATTORNEY), "complaint_id"].tolist()
    assert not left, f"« Prénom Nom, Attorney » encore présent (complaint_id : {left})"

    print(f"Lignes : {len(new)} | textes modifiés : {n_changed}")
    print("Remplacements :", dict(totals))
    if a.dry_run:
        print("(dry-run : rien n'est écrit)")
        return
    new.to_csv(CLEAN, index=False, encoding="utf-8")
    print(f"Écrit : {CLEAN.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
