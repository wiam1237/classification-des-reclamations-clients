"""Analyse exploratoire (EDA) du dataset nettoyé : tableaux, graphiques, rapport Markdown."""
from __future__ import annotations

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

_RE_TOKEN = re.compile(r"[a-zà-ÿ']{4,}")
_COLOR = "#2F5D8A"


def _md_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def class_distribution(df: pd.DataFrame) -> pd.DataFrame:
    c = df["category"].value_counts()
    return pd.DataFrame({"category": c.index, "count": c.values, "share": (c / len(df)).round(4).values})


def length_stats(df: pd.DataFrame) -> pd.DataFrame:
    words = df["text"].str.split().str.len()
    chars = df["text"].str.len()
    stats = pd.DataFrame({"mots": words.describe(percentiles=[.05, .5, .95]),
                          "caracteres": chars.describe(percentiles=[.05, .5, .95])})
    return stats.round(1)


def top_words(df: pd.DataFrame, n: int = 20) -> pd.Series:
    tokens = df["text"].str.lower().str.findall(_RE_TOKEN).explode().dropna()
    tokens = tokens[~tokens.str.startswith("[")]
    return tokens.value_counts().head(n)


def _bar(ax, labels, values, horizontal=True):
    (ax.barh if horizontal else ax.bar)(labels, values, color=_COLOR)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def make_figures(df: pd.DataFrame, fig_dir: Path) -> list[str]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    out = []

    dist = class_distribution(df).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, max(3, 0.45 * len(dist) + 1)))
    _bar(ax, dist["category"], dist["count"])
    for y, (n, s) in enumerate(zip(dist["count"], dist["share"])):
        ax.text(n, y, f"  {n} ({s:.1%})", va="center", fontsize=8)
    ax.set_title("Réclamations par catégorie")
    ax.set_xlabel("Nombre de réclamations")
    fig.tight_layout()
    fig.savefig(fig_dir / "class_distribution.png", dpi=150)
    plt.close(fig)
    out.append("class_distribution.png")

    words = df["text"].str.split().str.len()
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(words.clip(upper=words.quantile(0.99)), bins=40, color=_COLOR)
    ax.axvline(words.median(), color="#C0392B", ls="--", lw=1)
    ax.set_title(f"Longueur des textes en mots (médiane = {words.median():.0f}, 99e centile tronqué)")
    ax.set_xlabel("Nombre de mots")
    ax.set_ylabel("Réclamations")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(fig_dir / "text_length.png", dpi=150)
    plt.close(fig)
    out.append("text_length.png")

    langs = df["language"].value_counts()
    fig, ax = plt.subplots(figsize=(6, 3.5))
    _bar(ax, langs.index, langs.values, horizontal=False)
    ax.set_title("Langues observées (heuristique)")
    ax.set_ylabel("Réclamations")
    fig.tight_layout()
    fig.savefig(fig_dir / "language_distribution.png", dpi=150)
    plt.close(fig)
    out.append("language_distribution.png")
    return out


def run_eda(df: pd.DataFrame, log: dict, reports_dir: Path) -> None:
    reports_dir = Path(reports_dir)
    fig_dir = reports_dir / "figures"
    make_figures(df, fig_dir)

    dist = class_distribution(df)
    dist.to_csv(reports_dir / "category_counts.csv", index=False)
    lengths = length_stats(df)
    words = df["text"].str.split().str.len()
    ratio = dist["count"].max() / dist["count"].min()
    majority_share = dist["share"].iloc[0]
    langs = df["language"].value_counts()
    short = int((words < 5).sum())
    top = top_words(df)

    attention = []
    if ratio >= 5:
        attention.append(f"Déséquilibre marqué (ratio {ratio:.1f}:1) : utiliser le F1 **macro**, "
                         "un split stratifié et envisager `class_weight='balanced'` (Membre 3).")
    attention.append(f"La baseline majoritaire atteindrait ≈ **{majority_share:.1%}** d'accuracy "
                     f"en prédisant « {dist['category'].iloc[0]} » : l'accuracy seule est trompeuse.")
    known_langs = langs.drop("unknown", errors="ignore")  # « unknown » n'est pas une langue
    if len(known_langs) > 1:
        attention.append("Plusieurs langues détectées : le prétraitement (mots vides, mots-clés) doit "
                         "en tenir compte (Membre 2).")
    if "darija_latin" in langs.index or "ar" in langs.index:
        attention.append("Darija / arabe détecté : listes de mots vides françaises insuffisantes.")
    if short:
        attention.append(f"{short} textes très courts (< 5 mots) : peu informatifs, à surveiller.")
    pii_left = sum(log["residual_pii_check"].values())
    attention.append("Contrôle d'anonymisation résiduelle : "
                     + ("aucun motif sensible détecté automatiquement." if pii_left == 0
                        else f"{pii_left} motifs suspects restants, vérifier manuellement."))

    report = f"""# Rapport d'analyse exploratoire (EDA)

*Généré automatiquement par `src/eda.py` à partir de `data/processed/complaints_clean.csv`.*

## 1. Volumétrie
- Lignes brutes : **{log['rows_raw']}** → après nettoyage : **{log['rows_clean']}**
- Catégories : **{log['n_categories']}**

{_md_table(["Raison de suppression", "Lignes"], [[k, v] for k, v in log["dropped"].items()])}

## 2. Répartition des catégories
{_md_table(["Catégorie", "Nb", "Part"], [[r.category, r.count, f"{r.share:.1%}"] for r in dist.itertuples()])}

- Ratio classe la plus fréquente / la plus rare : **{ratio:.1f}:1**

![Répartition](figures/class_distribution.png)

## 3. Longueur des textes
{_md_table(["Statistique", "Mots", "Caractères"],
           [[i, lengths.loc[i, "mots"], lengths.loc[i, "caracteres"]] for i in lengths.index])}

![Longueur](figures/text_length.png)

## 4. Langues observées
{_md_table(["Langue", "Nb", "Part"], [[l, n, f"{n / len(df):.1%}"] for l, n in langs.items()])}

Détection par heuristique (mots courants) : à confirmer par lecture d'un échantillon.

![Langues](figures/language_distribution.png)

## 5. Mots les plus fréquents (≥ 4 lettres, sans filtrage de mots vides)
{", ".join(f"{w} ({n})" for w, n in top.items())}

## 6. Points d'attention pour l'équipe
""" + "\n".join(f"- {a}" for a in attention) + "\n"
    (reports_dir / "eda_report.md").write_text(report, encoding="utf-8")
