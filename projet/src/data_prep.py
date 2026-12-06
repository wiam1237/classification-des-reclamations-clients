"""Partie 1 - Données : chargement, validation, anonymisation, nettoyage, split.

Usage (depuis la racine du dépôt) :

    python -m src.data_prep --input data/raw/mon_fichier.csv \
        --text-col "Consumer complaint narrative" --label-col "Product" \
        --source "CFPB Consumer Complaint Database" --license "Domaine public (US Gov)"

Principes (cf. plan de travail G2) :
- les mots qui changent le sens (négations : pas, jamais, aucun...) sont conservés ;
- la casse est conservée (la mise en minuscules est le travail de preprocessing.py, Membre 2) ;
- chaque ligne supprimée est comptée et justifiée dans reports/cleaning_log.json ;
- aucune catégorie n'est inventée ni renommée sans trace (label_map + log).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import unicodedata
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
TEST_SIZE = 0.20

TEXT_CANDIDATES = [
    "text", "consumer complaint narrative", "consumer_complaint_narrative",
    "complaint_text", "complaint", "narrative", "message", "review",
]
LABEL_CANDIDATES = ["category", "product", "label", "class", "issue", "sub_product"]

# --------------------------------------------------------------------------
# 1. Chargement
# --------------------------------------------------------------------------


def load_raw(path: str | Path, sep: str = ",") -> pd.DataFrame:
    """Charge un fichier CSV / Excel / JSON / Parquet (CSV : repli d'encodage)."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    if suffix == ".json":
        return pd.read_json(path)
    if suffix == ".parquet":
        return pd.read_parquet(path)
    last_error: Exception | None = None
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(path, sep=sep, encoding=enc, low_memory=False)
        except UnicodeDecodeError as exc:
            last_error = exc
    raise last_error  # type: ignore[misc]


def detect_columns(df: pd.DataFrame) -> tuple[str, str]:
    """Devine les colonnes texte / étiquette (insensible à la casse)."""
    lowered = {c.lower().strip(): c for c in df.columns}
    text_col = next((lowered[c] for c in TEXT_CANDIDATES if c in lowered), None)
    label_col = next((lowered[c] for c in LABEL_CANDIDATES if c in lowered), None)
    if text_col is None or label_col is None:
        raise ValueError(
            "Colonnes texte/étiquette non détectées. Colonnes disponibles : "
            f"{list(df.columns)}. Utilisez --text-col et --label-col."
        )
    return text_col, label_col


# --------------------------------------------------------------------------
# 2. Anonymisation (règles transparentes, sans service externe)
# --------------------------------------------------------------------------

_RE_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_RE_URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
_RE_IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b")
_RE_CFPB_DATE = re.compile(r"\bXX/XX/(?:\d{4}|\d{2}|XX(?:XX)?)\b")
_RE_MASK = re.compile(r"\b[Xx]{2,}\b")
# Masques CFPB collés à un mot ou un nombre (« XXXXand », « XXXX2025 ») : MAJUSCULES uniquement,
# pour ne pas toucher à des mots comme « Exxon ».
_RE_MASK_GLUED = re.compile(r"X{2,}")
_RE_NUMRUN = re.compile(r"(?<![\w/])\+?\d[\d ().\-]{7,}\d(?![\w/])")
_RE_TITLE_NAME = re.compile(
    # point optionnel après le titre (« Mr. Smith ») ; alternatives longues avant les courtes
    r"\b(Monsieur|Mademoiselle|Madame|Mister|Mlle\.?|Mme\.?|Mrs\.?|Mr\.?|Ms\.?|M\.)\s+"
    r"([A-ZÀ-ÖØ-Þ][\w'’\-]+(?:\s+[A-ZÀ-ÖØ-Þ][\w'’\-]+)?)"
)
_RE_SELF_NAME = re.compile(
    # déclencheurs non ambigus uniquement (« i am » / « je suis » créent trop de faux positifs)
    r"(?i:\b(?:je m['’]appelle|my name is|ana smiti|smiti))\s+"
    r"([A-ZÀ-ÖØ-Þ][\w'’\-]+(?:\s+[A-ZÀ-ÖØ-Þ][\w'’\-]+)?)"
)
_NOT_NAMES = {"monsieur", "madame", "mademoiselle", "le", "la", "les",
              "cooper", "coopers", "copper"}  # « Mr. Cooper » = société de prêt immobilier

PII_PLACEHOLDERS = ["[EMAIL]", "[URL]", "[IBAN]", "[CARTE]", "[COMPTE]",
                    "[TELEPHONE]", "[NUMERO]", "[DATE]", "[MASQUE]", "[NOM]"]


def anonymize_text(text: str) -> tuple[str, dict[str, int]]:
    """Remplace les informations personnelles par des jetons. Retourne (texte, compteurs)."""
    counts: dict[str, int] = {}

    def bump(key: str) -> None:
        counts[key] = counts.get(key, 0) + 1

    def sub_simple(pattern: re.Pattern, token: str, s: str) -> str:
        def repl(_m: re.Match) -> str:
            bump(token)
            return token
        return pattern.sub(repl, s)

    text = sub_simple(_RE_EMAIL, "[EMAIL]", text)
    text = sub_simple(_RE_URL, "[URL]", text)
    text = sub_simple(_RE_IBAN, "[IBAN]", text)
    text = sub_simple(_RE_CFPB_DATE, "[DATE]", text)
    text = sub_simple(_RE_MASK, "[MASQUE]", text)

    def glued_mask(_m: re.Match) -> str:
        bump("[MASQUE]")
        return " [MASQUE] "

    text = _RE_MASK_GLUED.sub(glued_mask, text)

    def numrun(m: re.Match) -> str:
        raw = m.group(0)
        digits = re.sub(r"\D", "", raw)
        n = len(digits)
        if n < 9:  # montants, dates, petits nombres : conservés
            return raw
        if raw.startswith(("+", "0")) and n <= 15:
            token = "[TELEPHONE]"  # +212..., 00212..., 06...
        elif n >= 20:
            token = "[COMPTE]"
        elif n >= 13:
            token = "[CARTE]"
        else:
            token = "[NUMERO]"
        bump(token)
        return token

    text = _RE_NUMRUN.sub(numrun, text)

    def title_name(m: re.Match) -> str:
        if m.group(2).split()[0].lower() in _NOT_NAMES:
            return m.group(0)
        bump("[NOM]")
        return f"{m.group(1)} [NOM]"

    text = _RE_TITLE_NAME.sub(title_name, text)

    def self_name(m: re.Match) -> str:
        if m.group(1).lower() in _NOT_NAMES:
            return m.group(0)
        bump("[NOM]")
        return m.group(0).replace(m.group(1), "[NOM]")

    text = _RE_SELF_NAME.sub(self_name, text)
    return text, counts


def residual_pii(texts: pd.Series) -> dict[str, int]:
    """Contrôle après anonymisation : combien de motifs sensibles restent-ils ?"""
    return {
        "emails": int(texts.str.contains(_RE_EMAIL).sum()),
        "urls": int(texts.str.contains(_RE_URL).sum()),
        "suites_de_chiffres_>=9": int(
            texts.map(lambda t: any(len(re.sub(r"\D", "", m)) >= 9 for m in _RE_NUMRUN.findall(t))).sum()
        ),
    }


# --------------------------------------------------------------------------
# 3. Nettoyage (sans toucher au sens)
# --------------------------------------------------------------------------

_RE_CTRL = re.compile(r"[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]")
_RE_SPACES = re.compile(r"\s+")


def clean_text(text: str) -> str:
    """Nettoyage minimal : entités HTML, Unicode NFC, caractères de contrôle, espaces.

    Ne supprime AUCUN mot (négations conservées) et conserve la casse.
    """
    text = html.unescape(str(text))
    text = unicodedata.normalize("NFC", text)
    text = _RE_CTRL.sub(" ", text)
    return _RE_SPACES.sub(" ", text).strip()


def normalize_labels(series: pd.Series, label_map: dict[str, str] | None = None
                     ) -> tuple[pd.Series, dict[str, str]]:
    """Espaces/Unicode, mapping explicite, puis fusion des variantes de casse.

    Retourne la série normalisée et le dictionnaire {ancien: nouveau} (traçabilité).
    """
    def tidy(x):
        if pd.isna(x):
            return None
        s = _RE_SPACES.sub(" ", unicodedata.normalize("NFC", str(x))).strip()
        return s or None

    s = series.map(tidy)
    applied: dict[str, str] = {}
    if label_map:
        for old, new in label_map.items():
            if (s == old).any():
                applied[old] = new
        s = s.replace(label_map)
    folded = s.map(lambda x: x.casefold() if isinstance(x, str) and x else None)
    canon = {}
    for key in folded.dropna().unique():
        canon[key] = s[folded == key].value_counts().idxmax()
    out = folded.map(canon)
    for original in s.dropna().unique():
        target = canon[original.casefold()]
        if original != target:
            applied[original] = target
    return out, applied


# --------------------------------------------------------------------------
# 4. Langue (heuristique sans dépendance - à confirmer à l'œil sur un échantillon)
# --------------------------------------------------------------------------

_FR = {"le", "la", "les", "des", "du", "et", "je", "vous", "pas", "est", "une", "un", "pour",
       "que", "dans", "mon", "ma", "avec", "sur", "ne", "au", "ce", "il", "nous", "mes", "suis",
       "ai", "ont", "été", "très", "plus", "par", "ou", "mais", "cette", "compte", "depuis"}
_EN = {"the", "and", "is", "was", "to", "of", "my", "have", "for", "that", "with", "this", "not",
       "they", "has", "been", "on", "in", "it", "i", "me", "account", "were", "from", "but", "am"}
_DARIJA = {"wach", "bghit", "machi", "kayn", "mochkil", "mouchkil", "flous", "3lach", "dyal",
           "diyal", "ma3ndich", "hna", "safi", "bzaf", "khdmt", "chno", "walo", "lflous", "lbanka",
           "mazal", "daba", "baghi", "ghalat", "3tawni", "khlast", "kaytl3"}
_RE_WORD = re.compile(r"[a-zàâäçéèêëîïôöûùüÿœ0-9']+")
_RE_ARABIC = re.compile(r"[\u0600-\u06FF]")


def detect_language(text: str) -> str:
    """fr / en / ar / darija_latin / unknown (heuristique par mots courants)."""
    if not text:
        return "unknown"
    letters = sum(ch.isalpha() for ch in text) or 1
    if len(_RE_ARABIC.findall(text)) / letters > 0.3:
        return "ar"
    words = _RE_WORD.findall(text.lower())
    fr = sum(w in _FR for w in words)
    en = sum(w in _EN for w in words)
    da = sum(w in _DARIJA for w in words)
    if da >= 2:
        return "darija_latin"
    if fr >= 2 and fr > en:
        return "fr"
    if en >= 2 and en > fr:
        return "en"
    return "unknown"


# --------------------------------------------------------------------------
# 5. Pipeline complet
# --------------------------------------------------------------------------


def prepare(raw: pd.DataFrame, text_col: str, label_col: str, id_col: str | None = None,
            min_chars: int = 10, min_class_count: int = 10,
            label_map: dict[str, str] | None = None
            ) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    """Transforme le brut en dataset propre.

    Retourne (dataset propre, journal de nettoyage, lignes à étiquettes conflictuelles).
    Colonnes de sortie : complaint_id, text, category, language.
    """
    raw = raw.reset_index(drop=True)
    df = pd.DataFrame({"text": raw[text_col], "category": raw[label_col]})
    df["complaint_id"] = (raw[id_col].astype(str) if id_col
                          else [f"C{i + 1:07d}" for i in range(len(raw))])  # n° de ligne du brut

    log: dict = {"rows_raw": int(len(raw)), "dropped": {}, "params": {
        "min_chars": min_chars, "min_class_count": min_class_count}}

    def drop(frame: pd.DataFrame, mask: pd.Series, reason: str) -> pd.DataFrame:
        log["dropped"][reason] = int(mask.sum())
        return frame[~mask]

    # a) valeurs manquantes
    empty_text = df["text"].isna() | (df["text"].astype(str).str.strip() == "")
    df = drop(df, empty_text, "texte_manquant_ou_vide")
    df = drop(df, df["category"].isna() | (df["category"].astype(str).str.strip() == ""),
              "etiquette_manquante")

    # b) anonymisation puis nettoyage
    pii_total: dict[str, int] = {}
    anonymized = []
    for t in df["text"].astype(str):
        t, counts = anonymize_text(t)
        anonymized.append(t)
        for k, v in counts.items():
            pii_total[k] = pii_total.get(k, 0) + v
    df = df.assign(text=[clean_text(t) for t in anonymized])
    log["pii_replacements"] = pii_total

    # c) textes trop courts (non informatifs)
    df = drop(df, df["text"].str.len() < min_chars, f"texte_trop_court_<{min_chars}_caracteres")

    # d) normalisation des étiquettes
    df = df.assign(category=normalize_labels(df["category"], label_map)[0])
    _, applied = normalize_labels(raw.loc[df.index, label_col], label_map)
    log["label_changes"] = applied
    log["n_categories_before_rare_filter"] = int(df["category"].nunique())

    # e) doublons : conflits (même texte, étiquettes différentes) puis exacts
    n_labels = df.groupby("text")["category"].transform("nunique")
    conflicts = df[n_labels > 1].sort_values("text")
    df = drop(df, n_labels > 1, "doublon_conflictuel_(meme_texte_etiquettes_differentes)")
    df = drop(df, df.duplicated(subset=["text", "category"], keep="first"), "doublon_exact")

    # f) catégories rares
    counts = df["category"].value_counts()
    rare = counts[counts < min_class_count]
    log["rare_categories_removed"] = {k: int(v) for k, v in rare.items()}
    df = drop(df, df["category"].isin(rare.index), f"categorie_rare_<{min_class_count}")

    # g) langue observée
    df = df.assign(language=df["text"].map(detect_language))

    df = df[["complaint_id", "text", "category", "language"]].reset_index(drop=True)
    log["rows_clean"] = int(len(df))
    log["n_categories"] = int(df["category"].nunique())
    log["residual_pii_check"] = residual_pii(df["text"])
    return df, log, conflicts


def make_split(df: pd.DataFrame, seed: int = SEED, test_size: float = TEST_SIZE) -> pd.DataFrame:
    """Split stratifié train/test partagé par tout le groupe (complaint_id, split)."""
    train_ids, test_ids = train_test_split(
        df["complaint_id"], test_size=test_size, stratify=df["category"], random_state=seed)
    out = pd.concat([pd.DataFrame({"complaint_id": train_ids.values, "split": "train"}),
                     pd.DataFrame({"complaint_id": test_ids.values, "split": "test"})])
    return out.sort_values("complaint_id").reset_index(drop=True)


# --------------------------------------------------------------------------
# 6. Documentation générée
# --------------------------------------------------------------------------


def _md_table(headers: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def write_docs(df: pd.DataFrame, log: dict, docs_dir: Path, source: str, license_: str,
               text_col: str, label_col: str, seed: int, id_col: str | None = None) -> None:
    docs_dir.mkdir(parents=True, exist_ok=True)
    counts = df["category"].value_counts()
    desc_path = Path(docs_dir).parent / "data" / "category_descriptions.json"
    descs = json.loads(desc_path.read_text(encoding="utf-8")) if desc_path.exists() else {}
    cat_rows = [[c, n, f"{n / len(df):.1%}", descs.get(c, "À COMPLÉTER")] for c, n in counts.items()]

    (docs_dir / "categories.md").write_text(
        "# Catégories\n\nLibellés exacts à utiliser partout dans le projet (données, modèle, API, interface).\n\n"
        + _md_table(["Catégorie", "Nb réclamations", "Part", "Signification"], cat_rows)
        + "\n\n> Les libellés proviennent du dataset ; ne pas en inventer (ex. « fraude », « livraison ») "
          "s'ils n'y figurent pas.\n", encoding="utf-8")

    dropped_rows = [[k, v] for k, v in log["dropped"].items()]
    pii_rows = [[k, v] for k, v in sorted(log["pii_replacements"].items())] or [["(aucun)", 0]]
    langs = df["language"].value_counts()
    id_type = "entier" if pd.api.types.is_integer_dtype(df["complaint_id"]) else "texte"
    id_desc = (f"Identifiant d'origine du dataset (colonne `{id_col}`), non nominatif" if id_col
               else "Identifiant non nominatif (C + n° de ligne dans le fichier brut)")
    lang_desc = ("Langue estimée par heuristique ; valeurs observées : "
                 + ", ".join(f"{lang} ({n / len(df):.1%})" for lang, n in langs.items()))
    text = f"""# Dictionnaire de données

## Source et licence
- **Source** : {source}
- **Licence / conditions d'utilisation** : {license_}
- **Colonnes d'origine utilisées** : texte = `{text_col}`, étiquette = `{label_col}`
- **Risques** : un dataset public peut contenir des informations personnelles résiduelles que
  l'anonymisation automatique ne détecte pas (voir limites ci-dessous). Ne pas publier de données
  réelles sensibles.

## Fichier final : `data/processed/complaints_clean.csv`
{_md_table(["Colonne", "Type", "Description"], [
    ["complaint_id", id_type, id_desc],
    ["text", "texte", "Réclamation anonymisée et nettoyée (casse et négations conservées)"],
    ["category", "texte", "Étiquette cible normalisée"],
    ["language", "texte", lang_desc],
])}

Fichier complémentaire : `data/processed/split.csv` (`complaint_id`, `split` = train/test),
split stratifié {int((1 - TEST_SIZE) * 100)}/{int(TEST_SIZE * 100)} avec graine `{seed}`. Le jeu de test ne sert
ni au réglage ni à la sélection du modèle.

## Volumétrie
- Lignes brutes : **{log['rows_raw']}**
- Lignes après nettoyage : **{log['rows_clean']}**
- Catégories : **{log['n_categories']}**

### Lignes supprimées (avec justification)
{_md_table(["Raison", "Lignes"], dropped_rows)}

### Catégories
{_md_table(["Catégorie", "Nb", "Part", "Signification"], cat_rows)}

### Langues observées (heuristique)
{_md_table(["Langue", "Nb", "Part"], [[l, n, f"{n / len(df):.1%}"] for l, n in langs.items()])}

## Anonymisation
Jetons utilisés : {", ".join(PII_PLACEHOLDERS)}.

{_md_table(["Jeton", "Remplacements"], pii_rows)}

**Limites** : e-mails, URL, IBAN/RIB, numéros de carte, téléphones et numéros longs sont détectés par
expressions régulières ; les noms ne sont détectés que derrière un titre (« Monsieur X », « Mme X »,
« Mr. X », « Mrs. X ») ou « je m'appelle X » / « my name is X ». Les **noms sans titre devant**
(ex. « Prénom Nom, Attorney ») ne sont **pas** détectés automatiquement ; les adresses postales non plus.
Les cas repérés à la relecture sont corrigés à la main (voir `docs/choix_de_conception.md`).
Contrôle résiduel : {json.dumps(log['residual_pii_check'], ensure_ascii=False)}.

## Règles de nettoyage appliquées
1. Suppression des textes/étiquettes manquants ou vides.
2. Anonymisation (ci-dessus), puis entités HTML, Unicode NFC, caractères de contrôle, espaces.
3. **Aucun mot supprimé** (négations conservées : « pas, jamais, aucun / not, never, no ») ; casse conservée.
4. Textes de moins de {log['params']['min_chars']} caractères supprimés.
5. Étiquettes : espaces/Unicode normalisés, variantes de casse fusionnées. Modifications : {json.dumps(log['label_changes'], ensure_ascii=False) or '{}'}.
6. Doublons conflictuels (même texte, étiquettes différentes) supprimés et listés dans `reports/label_conflicts.csv` ; doublons exacts dédupliqués.
7. Catégories de moins de {log['params']['min_class_count']} réclamations supprimées : {json.dumps(log['rare_categories_removed'], ensure_ascii=False)}.
"""
    (docs_dir / "data_dictionary.md").write_text(text, encoding="utf-8")


# --------------------------------------------------------------------------
# 7. Point d'entrée
# --------------------------------------------------------------------------


def run(input_path: str, text_col: str | None = None, label_col: str | None = None,
        id_col: str | None = None, sep: str = ",", min_chars: int = 10, min_class_count: int = 10,
        label_map_path: str | None = None, source: str = "À COMPLÉTER",
        license_: str = "À COMPLÉTER", seed: int = SEED, root: Path = ROOT) -> pd.DataFrame:
    from src.eda import run_eda  # import local : évite la dépendance matplotlib pour les tests

    raw = load_raw(input_path, sep=sep)
    if text_col is None or label_col is None:
        det_text, det_label = detect_columns(raw)
        text_col, label_col = text_col or det_text, label_col or det_label
    label_map = json.loads(Path(label_map_path).read_text(encoding="utf-8")) if label_map_path else None

    df, log, conflicts = prepare(raw, text_col, label_col, id_col, min_chars, min_class_count, label_map)
    split = make_split(df, seed=seed)

    processed, reports = root / "data" / "processed", root / "reports"
    processed.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    df.to_csv(processed / "complaints_clean.csv", index=False, encoding="utf-8")
    split.to_csv(processed / "split.csv", index=False)
    if len(conflicts):
        conflicts.to_csv(reports / "label_conflicts.csv", index=False)
    log["raw_columns"] = list(map(str, raw.columns))
    log["raw_dtypes"] = {str(k): str(v) for k, v in raw.dtypes.items()}
    log["raw_missing_values"] = {str(k): int(v) for k, v in raw.isna().sum().items()}
    log["split"] = {"seed": seed, "test_size": TEST_SIZE, **split["split"].value_counts().to_dict()}
    (reports / "cleaning_log.json").write_text(
        json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")

    write_docs(df, log, root / "docs", source, license_, text_col, label_col, seed, id_col=id_col)
    run_eda(df, log, reports)

    print(f"Lignes brutes : {log['rows_raw']} -> propres : {log['rows_clean']} ({log['n_categories']} catégories)")
    for reason, n in log["dropped"].items():
        print(f"  - {reason}: {n}")
    return df


def main() -> None:
    p = argparse.ArgumentParser(description="Préparation des données (Partie 1)")
    p.add_argument("--input", required=True)
    p.add_argument("--text-col")
    p.add_argument("--label-col")
    p.add_argument("--id-col")
    p.add_argument("--sep", default=",")
    p.add_argument("--min-chars", type=int, default=10)
    p.add_argument("--min-class-count", type=int, default=10)
    p.add_argument("--label-map", help="JSON {ancien_libellé: nouveau_libellé}")
    p.add_argument("--source", default="À COMPLÉTER")
    p.add_argument("--license", default="À COMPLÉTER", dest="license_")
    p.add_argument("--seed", type=int, default=SEED)
    a = p.parse_args()
    run(a.input, a.text_col, a.label_col, a.id_col, a.sep, a.min_chars, a.min_class_count,
        a.label_map, a.source, a.license_, a.seed)


if __name__ == "__main__":
    main()
