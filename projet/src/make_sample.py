"""Réduit le gros fichier CFPB (CSV ou ZIP de CSV) en un échantillon léger avec texte.

Lecture par morceaux : fonctionne même si le fichier fait plusieurs Go.

    python src/make_sample.py FICHIER.zip            # ou .csv
    python src/make_sample.py FICHIER.zip --per-class 2000 --since 2024-01-01

Résultat : data/raw/complaints_sample.csv (à envoyer / à utiliser ensuite avec data_prep.py)
"""
import argparse
from pathlib import Path

import pandas as pd

TEXT = "Consumer complaint narrative"
LABEL = "Product"
EXCLUDE = ["Credit reporting or other personal consumer reports", "Credit reporting"]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("input")
    p.add_argument("--output", default="data/raw/complaints_sample.csv")
    p.add_argument("--per-class", type=int, default=2000, help="max de réclamations par produit")
    p.add_argument("--since", default="2023-01-01", help="date de réception minimale (AAAA-MM-JJ)")
    p.add_argument("--keep", type=float, default=0.15, help="fraction gardée par morceau (0-1)")
    a = p.parse_args()

    kept, total, with_text = [], 0, 0
    for i, chunk in enumerate(pd.read_csv(a.input, chunksize=200_000, low_memory=False)):
        if i == 0 and TEXT not in chunk.columns:
            raise SystemExit(f"Colonne « {TEXT} » absente. Colonnes : {list(chunk.columns)}\n"
                             "Il faut le fichier « All complaint data » (zip), pas l'export filtré.")
        total += len(chunk)
        chunk = chunk[chunk[TEXT].notna() & ~chunk[LABEL].isin(EXCLUDE)]
        dates = pd.to_datetime(chunk["Date received"], errors="coerce", utc=True)
        chunk = chunk[dates >= pd.Timestamp(a.since, tz="UTC")]
        with_text += len(chunk)
        kept.append(chunk[["Complaint ID", "Date received", LABEL, "Issue", TEXT]]
                    .sample(frac=a.keep, random_state=42))
        print(f"  {total:>10} lignes lues, {with_text:>8} utilisables", end="\r")

    df = pd.concat(kept)
    df = df.sample(frac=1, random_state=42).groupby(LABEL).head(a.per_class).reset_index(drop=True)
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.output, index=False)
    print(f"\nÉchantillon : {len(df)} lignes -> {a.output}")
    print(df[LABEL].value_counts().to_string())


if __name__ == "__main__":
    main()
