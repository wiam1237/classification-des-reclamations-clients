"""Partie 3 — Machine learning : TF-IDF + classifieur, évaluation, artefact pour l'API.

Usage (depuis projet/) :

    python -m src.train

Produit :
- models/classifier_pipeline.joblib   pipeline complet (prétraitement + TF-IDF + classifieur)
- models/model_card.json              version de scikit-learn, paramètres, seuil de confiance
- reports/model_cv_results.csv        toutes les configurations (validation croisée sur le TRAIN)
- reports/model_test_metrics.csv      métriques des deux finalistes sur le jeu de TEST
- reports/model_per_class.csv         précision, rappel, F1 par catégorie
- reports/model_confusion.csv         matrice de confusion du modèle retenu
- reports/confusion_matrix.png
- reports/confidence_threshold.csv    seuil choisi sur des prédictions hors-pli du TRAIN
- reports/model_evaluation.md

Règles anti-fuite (plan G2) :
- le réglage (n-grammes, min_df, max_df, régularisation) se fait par validation croisée
  stratifiée sur le train uniquement ;
- le modèle est choisi sur le F1 macro de cette validation croisée, pas sur le test ;
- le jeu de test commun (split.csv, graine 42) n'est lu qu'une fois, pour le rapport final ;
- le seuil de confiance est fixé sur des probabilités hors-pli du train, jamais sur le test.
"""
from __future__ import annotations

import argparse
import json
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC
from sklearn.utils.multiclass import unique_labels

from src.baseline import ROOT, evaluate, load_split
from src.preprocessing import preprocess, tokenize

SEED = 42
CV_FOLDS = 3
# Si le SVM ne dépasse pas la régression logistique d'au moins cette marge
# (F1 macro, validation croisée), on retient la régression : elle fournit
# predict_proba sans étape de calibration.
PROBABILITY_MARGIN = 0.01
# Seuil de revue humaine : plus petite valeur qui garde, sur le train hors-pli,
# une exactitude ≥ 0,90 parmi les prédictions auto-acceptées, avec une
# couverture d'au moins 50 %. Ce seuil n'est pas estimé sur le test.
THRESHOLD_MIN_ACCURACY = 0.90
THRESHOLD_MIN_COVERAGE = 0.50
THRESHOLD_GRID = [round(x, 2) for x in np.arange(0.40, 0.86, 0.05)]

# class_weight fixé (déséquilibre 31,8:1, voir reports/eda_report.md).
# sublinear_tf fixé : les récits CFPB sont longs, un TF-IDF sous-linéaire
# évite qu'un mot répété domine le vecteur. Les mots vides ne sont pas retirés :
# la partie 2 a mesuré un léger avantage à les conserver, et l'IDF atténue déjà
# les termes trop fréquents. Les négations restent donc présentes.
PARAM_GRID = {
    "tfidf__ngram_range": [(1, 1), (1, 2)],
    "tfidf__min_df": [3, 5],
    "tfidf__max_df": [0.90, 0.95],
    "clf__C": [0.5, 1.0, 4.0],
}

SHORT_LABELS = {
    "Debt or credit management": "Debt management",
    "Money transfer, virtual currency, or money service": "Money transfer",
    "Payday loan, title loan, personal loan, or advance loan": "Payday/personal loan",
}

# Pas de liste officielle (docs/choix_de_conception.md). « Fraude » et « facturation »
# n'existent pas comme étiquettes. Ces trois catégories sont seulement signalées :
# leur définition dans docs/categories.md inclut fraude, transaction non autorisée
# ou fonds bloqués. Le critère rappel ≥ 0,85 ne s'applique qu'après décision du groupe.
WATCH_CATEGORIES = (
    "Credit card or prepaid card",
    "Checking or savings account",
    "Money transfer, virtual currency, or money service",
)


def build_classifier(name: str, C: float = 1.0):
    """Classifieur non entraîné. Le SVM brut n'a pas de predict_proba."""
    if name == "logistic_regression":
        return LogisticRegression(
            C=C, class_weight="balanced", solver="lbfgs", max_iter=800, random_state=SEED)
    if name == "linear_svc":
        return LinearSVC(
            C=C, class_weight="balanced", dual="auto", max_iter=5000, random_state=SEED)
    raise ValueError(name)


def build_pipeline(name: str, C: float = 1.0) -> Pipeline:
    """TF-IDF + classifieur. Le prétraitement partagé est DANS le vectoriseur."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            preprocessor=preprocess,
            tokenizer=tokenize,
            token_pattern=None,
            ngram_range=(1, 2),
            min_df=3,
            max_df=0.95,
            sublinear_tf=True,
        )),
        ("clf", build_classifier(name, C)),
    ])


def make_cv() -> StratifiedKFold:
    return StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=SEED)


def search_model(name: str, texts, labels) -> GridSearchCV:
    """Validation croisée sur le train. Le test ne doit pas être passé ici."""
    grid = GridSearchCV(
        build_pipeline(name),
        PARAM_GRID,
        scoring="f1_macro",
        cv=make_cv(),
        n_jobs=1,
        refit=True,
        error_score="raise",
    )
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=FutureWarning)
        grid.fit(texts, labels)
    return grid


def cv_table(search: GridSearchCV, name: str) -> pd.DataFrame:
    rows = []
    for params, mean, std, fit_t in zip(
        search.cv_results_["params"],
        search.cv_results_["mean_test_score"],
        search.cv_results_["std_test_score"],
        search.cv_results_["mean_fit_time"],
    ):
        row = {"model": name, "mean_f1_macro": mean, "std_f1_macro": std,
               "mean_fit_time_s": fit_t}
        for key, value in params.items():
            row[key.split("__", 1)[-1]] = value if not isinstance(value, tuple) else str(value)
        rows.append(row)
    return pd.DataFrame(rows).sort_values("mean_f1_macro", ascending=False)


def choose_model(cv_f1: dict[str, float]) -> tuple[str, str]:
    """Choisit sur la validation croisée. La proba départage deux scores proches."""
    lr = float(cv_f1["logistic_regression"])
    svc = float(cv_f1["linear_svc"])
    if svc >= lr + PROBABILITY_MARGIN:
        return "linear_svc", (
            f"LinearSVC est retenu : F1 macro CV {svc:.4f} contre {lr:.4f} pour la "
            f"régression logistique (écart ≥ {PROBABILITY_MARGIN:.2f}). "
            "Le pipeline sauvegardé est calibré avec CalibratedClassifierCV "
            "(méthode sigmoïde, 3 plis sur le train) afin d'exposer un score "
            "de confiance probabiliste. Un LinearSVC brut n'en fournit pas."
        )
    return "logistic_regression", (
        f"Régression logistique retenue : F1 macro CV {lr:.4f}, LinearSVC {svc:.4f}. "
        f"L'écart est inférieur à {PROBABILITY_MARGIN:.2f}, et predict_proba fournit "
        "un score de confiance sans calibration supplémentaire."
    )


def with_probability(pipeline: Pipeline, name: str) -> Pipeline:
    """Le modèle livré à l'API doit exposer predict_proba."""
    if name == "logistic_regression":
        return pipeline
    clf = pipeline.named_steps["clf"]
    if hasattr(clf, "predict_proba"):
        return pipeline
    calibrated = clone(pipeline)
    calibrated.set_params(clf=CalibratedClassifierCV(
        clf, method="sigmoid", cv=make_cv()))
    return calibrated


def threshold_table(y_true, proba, classes) -> pd.DataFrame:
    conf = proba.max(axis=1)
    pred = np.asarray(classes)[np.argmax(proba, axis=1)]
    y_true = np.asarray(y_true)
    rows = []
    for t in THRESHOLD_GRID:
        mask = conf >= t
        n = int(mask.sum())
        acc = float(accuracy_score(y_true[mask], pred[mask])) if n else float("nan")
        rows.append({
            "threshold": t,
            "coverage": float(mask.mean()) if len(mask) else 0.0,
            "n_accepted": n,
            "accuracy_accepted": acc,
        })
    return pd.DataFrame(rows)


def select_threshold(table: pd.DataFrame) -> dict:
    """Plus petit seuil qui respecte exactitude et couverture. Sinon, le meilleur compromis."""
    ok = table[
        (table["accuracy_accepted"] >= THRESHOLD_MIN_ACCURACY)
        & (table["coverage"] >= THRESHOLD_MIN_COVERAGE)
    ]
    if len(ok):
        row = ok.sort_values("threshold").iloc[0]
        met = True
        rule = (
            f"Plus petit seuil avec exactitude des prédictions auto-acceptées "
            f"≥ {THRESHOLD_MIN_ACCURACY:.0%} et couverture ≥ {THRESHOLD_MIN_COVERAGE:.0%} "
            "(probabilités hors-pli du train)"
        )
    else:
        eligible = table[table["coverage"] >= THRESHOLD_MIN_COVERAGE]
        pool = eligible if len(eligible) else table
        row = pool.sort_values(
            ["accuracy_accepted", "threshold"], ascending=[False, True]).iloc[0]
        met = False
        rule = (
            f"Aucun seuil n'atteint à la fois {THRESHOLD_MIN_ACCURACY:.0%} d'exactitude "
            f"sur les dossiers auto-acceptés et {THRESHOLD_MIN_COVERAGE:.0%} de couverture ; "
            "seuil de repli = meilleure exactitude parmi les seuils encore assez couvrants"
        )
    return {
        "threshold": float(row["threshold"]),
        "coverage": float(row["coverage"]),
        "accuracy_accepted": float(row["accuracy_accepted"]),
        "rule_met": met,
        "rule": rule,
    }


def acceptance(test_f1: float, baseline_f1: float, per_class: pd.DataFrame) -> dict:
    """Critères de l'étude de conception, évalués sans les ajuster au résultat."""
    delta = test_f1 - baseline_f1
    watch = per_class[per_class["category"].isin(WATCH_CATEGORIES)]
    return {
        "f1_macro_test": test_f1,
        "f1_macro_goal": 0.80,
        "f1_macro_met": bool(test_f1 >= 0.80),
        "baseline_keywords_f1": baseline_f1,
        "delta_vs_keywords": delta,
        "delta_goal": 0.10,
        "delta_met": bool(delta >= 0.10 - 1e-12),
        "critical_categories_defined": False,
        "watch_min_recall": float(watch["recall"].min()) if len(watch) else None,
        "watch_min_recall_class": (
            str(watch.loc[watch["recall"].idxmin(), "category"]) if len(watch) else None
        ),
    }


def _fmt(value: float, digits: int = 4) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def _short(label: str) -> str:
    return SHORT_LABELS.get(label, label.split(" or ")[0])


def _accuracy_note(test_metrics: pd.DataFrame, per_class: pd.DataFrame, chosen: str) -> str:
    """Le F1 macro peut contredire l'accuracy : le dire, sans changer le modèle."""
    other = "linear_svc" if chosen == "logistic_regression" else "logistic_regression"
    acc_chosen = float(test_metrics.loc[test_metrics["model"] == chosen, "accuracy"].iloc[0])
    acc_other = float(test_metrics.loc[test_metrics["model"] == other, "accuracy"].iloc[0])
    rare = "Debt or credit management"
    recall = per_class[(per_class["model"] == other) & (per_class["category"] == rare)]
    if acc_other <= acc_chosen or recall.empty:
        return ""
    names = {"linear_svc": "LinearSVC", "logistic_regression": "la régression logistique"}
    return (
        f"{names.get(other, other)} a une accuracy de test plus élevée ({_fmt(acc_other)} contre "
        f"{_fmt(acc_chosen)}), mais un F1 macro plus bas : le rappel de « {rare} » "
        f"y est de {_fmt(float(recall['recall'].iloc[0]))}. "
        "La métrique du projet est le F1 macro, et le modèle avait déjà été choisi "
        "sur la validation croisée."
    )


def save_confusion_png(cm: pd.DataFrame, path: Path, title: str) -> None:
    labels = list(cm.index)
    short = [_short(c) for c in labels]
    totals = cm.sum(axis=1).replace(0, np.nan)
    norm = cm.div(totals, axis=0).fillna(0.0)
    fig = Figure(figsize=(8.2, 6.6))
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    image = ax.imshow(norm.values, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(short)), short, rotation=45, ha="right")
    ax.set_yticks(range(len(short)), short)
    for i in range(len(short)):
        for j in range(len(short)):
            value = int(cm.values[i, j])
            if value:
                ax.text(j, i, value, ha="center", va="center", fontsize=7,
                        color="white" if norm.values[i, j] > 0.5 else "black")
    ax.set_xlabel("Prédite")
    ax.set_ylabel("Vraie")
    ax.set_title(title)
    fig.colorbar(image, fraction=0.046, label="Rappel par ligne")
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def write_report(path: Path, chosen: str, reason: str, cv_f1: dict[str, float],
                 best_params: dict, test_metrics: pd.DataFrame, per_class: pd.DataFrame,
                 baseline: pd.DataFrame, verdict: dict, threshold: dict,
                 train_time_s: float, n_train: int, n_test: int) -> None:
    chosen_row = test_metrics[test_metrics["model"] == chosen].iloc[0]
    kw = baseline[baseline["baseline"] == "mots_cles_simple"].iloc[0]
    maj = baseline[baseline["baseline"] == "majoritaire"].iloc[0]
    params = {k.split("__", 1)[-1]: (list(v) if isinstance(v, tuple) else v)
              for k, v in best_params.items()}
    lines = [
        "# Évaluation du modèle (Partie 3)",
        "",
        "Classification des réclamations CFPB (9 catégories). Split commun "
        f"`data/processed/split.csv`, stratifié 80/20, graine **{SEED}** "
        f"({n_train} train / {n_test} test). Le test n'a servi ni au choix des "
        "hyperparamètres ni au choix du modèle ni au seuil de confiance.",
        "",
        f"scikit-learn **{sklearn.__version__}**. Prétraitement : "
        "`src.preprocessing.preprocess` (sans suppression des mots vides), "
        "appliqué une seule fois par le `TfidfVectorizer` du pipeline.",
        "",
        "## Protocole",
        "",
        f"- Grille, pour chaque modèle : n-grammes {PARAM_GRID['tfidf__ngram_range']}, "
        f"min_df {PARAM_GRID['tfidf__min_df']}, max_df {PARAM_GRID['tfidf__max_df']}, "
        f"C {PARAM_GRID['clf__C']}.",
        f"- {CV_FOLDS} plis stratifiés (`StratifiedKFold`, graine {SEED}), score F1 macro.",
        "- `class_weight='balanced'` fixé à cause du déséquilibre (rapport EDA : 31,8:1).",
        "- `sublinear_tf=True` fixé. Mots vides conservés (résultat de la partie 2, et IDF).",
        "",
        "## Choix du modèle",
        "",
        reason,
        "",
        "| Modèle | F1 macro (CV, train) | F1 macro (test) | Accuracy (test) | Temps d'entraînement final |",
        "|---|---:|---:|---:|---:|",
    ]
    for _, row in test_metrics.iterrows():
        mark = " **retenu**" if row["model"] == chosen else ""
        lines.append(
            f"| {row['model']}{mark} | {_fmt(cv_f1[row['model']])} | "
            f"{_fmt(row['f1_macro'])} | {_fmt(row['accuracy'])} | "
            f"{row['refit_time_s']:.1f} s |"
        )
    lines += [
        "",
        f"Paramètres du modèle retenu : `{json.dumps(params, ensure_ascii=False)}`.",
        "",
        "Les deux finalistes sont mesurés une fois sur le test pour ce tableau. "
        "Cette mesure ne modifie pas le choix, qui reste celui de la validation croisée. "
        f"Temps d'entraînement du pipeline sauvegardé : {train_time_s:.1f} s.",
        "",
        _accuracy_note(test_metrics, per_class, chosen),
        "",
        "Score de confiance : `predict_proba` (probabilité de la classe prédite). "
        + (
            "Calibration sigmoïde sur le train, parce que le SVM linéaire ne produit pas "
            "de probabilité."
            if chosen == "linear_svc"
            else "La régression logistique multinominale fournit cette probabilité directement."
        ),
        "",
        "## Comparaison aux baselines (même jeu de test)",
        "",
        "| Modèle | F1 macro | Accuracy |",
        "|---|---:|---:|",
        f"| Majoritaire | {_fmt(maj['f1_macro'])} | {_fmt(maj['accuracy'])} |",
        f"| Mots-clés (simple) | {_fmt(kw['f1_macro'])} | {_fmt(kw['accuracy'])} |",
        f"| {chosen} | {_fmt(chosen_row['f1_macro'])} | {_fmt(chosen_row['accuracy'])} |",
        "",
        f"Écart avec la baseline à règles : **{_fmt(verdict['delta_vs_keywords'])}** "
        f"(objectif : au moins +0,10).",
        "",
        "## Rappel par catégorie (modèle retenu, test)",
        "",
        "Les catégories « fraude » et « facturation » de l'étude de conception ne sont pas "
        "dans le dataset. Le groupe n'a pas figé de liste de catégories critiques "
        "(`docs/choix_de_conception.md`). Le critère « rappel ≥ 0,85 sur les catégories "
        "critiques » n'est donc **pas tranché**. Le rappel de chaque classe est ci-dessous. "
        "Trois catégories sont marquées « à surveiller » uniquement parce que leur "
        "définition mentionne fraude, opération non autorisée ou fonds bloqués.",
        "",
        "| Catégorie | Précision | Rappel | F1 | Effectif test |",
        "|---|---:|---:|---:|---:|",
    ]
    for _, row in per_class[per_class["model"] == chosen].iterrows():
        tag = " *(à surveiller)*" if row["category"] in WATCH_CATEGORIES else ""
        lines.append(
            f"| {row['category']}{tag} | {_fmt(row['precision'])} | {_fmt(row['recall'])} | "
            f"{_fmt(row['f1'])} | {int(row['support'])} |"
        )
    lines += [
        "",
        "## Seuil de confiance (pour la revue humaine, partie 4)",
        "",
        f"Seuil recommandé : **{_fmt(threshold['threshold'], 2)}**. {threshold['rule']}.",
        f"Sur le train hors-pli : couverture {_fmt(threshold['coverage'])}, "
        f"exactitude des dossiers auto-acceptés {_fmt(threshold['accuracy_accepted'])}.",
        "En dessous de ce seuil, `needs_human_review` devrait valoir vrai. "
        "Le seuil n'a pas été ajusté sur le test. Détail : `reports/confidence_threshold.csv`.",
        "",
        "## Critères d'acceptation",
        "",
        "| Critère | Objectif | Mesure | Atteint |",
        "|---|---|---|---|",
        f"| F1 macro sur le test | ≥ 0,80 | {_fmt(verdict['f1_macro_test'])} | "
        f"{'oui' if verdict['f1_macro_met'] else 'non'} |",
        f"| Écart vs mots-clés | ≥ +0,10 | {_fmt(verdict['delta_vs_keywords'])} | "
        f"{'oui' if verdict['delta_met'] else 'non'} |",
        "| Rappel ≥ 0,85 sur les catégories critiques | si la liste existe | "
        "liste non définie par le groupe | non applicable |",
        "",
    ]
    if not verdict["f1_macro_met"]:
        lines.append(
            "Le F1 macro reste sous 0,80. Le chiffre n'est pas ajusté. La validation croisée "
            "était déjà autour de 0,74 : ce n'est pas un accident du jeu de test. "
            "« Debt or credit management » (29 textes dans le test, F1 bas) et "
            "« Payday loan, title loan, personal loan, or advance loan » tirent la moyenne "
            "macro vers le bas. Pistes qui ne relisent pas le test : plus de textes sur ces "
            "deux classes, ou la colonne Issue, qui n'est pas dans le fichier propre."
        )
    elif not verdict["delta_met"]:
        lines.append(
            "L'écart avec la baseline à règles reste sous 0,10. Le chiffre n'est pas ajusté."
        )
    else:
        lines.append(
            "Les deux critères chiffrés applicables sont atteints sur le test tenu à l'écart "
            "du réglage. Le troisième reste en attente d'une liste de catégories critiques."
        )
    watch_recall = verdict["watch_min_recall"]
    if watch_recall is not None:
        lines += [
            "",
            f"Rappel le plus bas parmi les trois catégories à surveiller : "
            f"**{_fmt(watch_recall)}** ({verdict['watch_min_recall_class']}). "
            "Ce chiffre n'est pas un critère officiel.",
        ]
    lines += [
        "",
        "## Rechargement",
        "",
        "```python",
        "import joblib",
        "pipe = joblib.load(\"models/classifier_pipeline.joblib\")",
        "pipe.predict([\"The escrow payment on my mortgage went up\"])",
        "pipe.predict_proba([\"The escrow payment on my mortgage went up\"]).max()",
        "```",
        "",
        "Le texte passé à `predict` est le texte brut (anonymisé), pas un texte déjà "
        "nettoyé : le vectoriseur appelle `preprocess`.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def run(root: Path = ROOT, verbose: bool = True) -> dict:
    train, test = load_split(root)
    if set(train["complaint_id"]).intersection(test["complaint_id"]):
        raise RuntimeError("Fuite : un complaint_id est à la fois dans le train et le test")
    labels = train["category"].value_counts().index.tolist()
    x_train, y_train = train["text"], train["category"]
    x_test, y_test = test["text"], test["category"]

    reports = root / "reports"
    models = root / "models"
    reports.mkdir(parents=True, exist_ok=True)
    models.mkdir(parents=True, exist_ok=True)

    searches: dict[str, GridSearchCV] = {}
    tables = []
    for name in ("logistic_regression", "linear_svc"):
        if verbose:
            n_cfg = 1
            for values in PARAM_GRID.values():
                n_cfg *= len(values)
            print(f"CV {name} : {n_cfg} configurations × {CV_FOLDS} plis (train={len(train)})")
        t0 = time.perf_counter()
        searches[name] = search_model(name, x_train, y_train)
        if verbose:
            print(f"  meilleur F1 macro CV {searches[name].best_score_:.4f} "
                  f"en {time.perf_counter() - t0:.0f} s — {searches[name].best_params_}")
        tables.append(cv_table(searches[name], name))
    cv_results = pd.concat(tables, ignore_index=True)
    cv_results.to_csv(reports / "model_cv_results.csv", index=False)

    cv_f1 = {name: float(search.best_score_) for name, search in searches.items()}
    chosen, reason = choose_model(cv_f1)

    # Seuil : probabilités hors-pli du train, avant tout regard sur le test.
    threshold_estimator = with_probability(clone(searches[chosen].best_estimator_), chosen)
    if verbose:
        print("Seuil de confiance : probabilités hors-pli sur le train")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=FutureWarning)
        proba = cross_val_predict(
            threshold_estimator, x_train, y_train, cv=make_cv(),
            method="predict_proba", n_jobs=1)
    # cross_val_predict aligne les colonnes sur classes_ (ordre de unique_labels).
    classes = unique_labels(y_train)
    table = threshold_table(y_train, proba, classes)
    table.to_csv(reports / "confidence_threshold.csv", index=False)
    threshold = select_threshold(table)

    # Artefact : pipeline entraîné sur tout le train, avec une probabilité.
    final = with_probability(clone(searches[chosen].best_estimator_), chosen)
    t0 = time.perf_counter()
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=FutureWarning)
        final.fit(x_train, y_train)
    train_time_s = time.perf_counter() - t0
    model_path = models / "classifier_pipeline.joblib"
    joblib.dump(final, model_path, compress=3)

    # Rapport de test : une seule passe. Le modèle retenu est l'artefact sauvegardé
    # (calibré si c'est le SVM). L'autre finaliste est son best_estimator_ de CV.
    summaries = []
    per_class_all = []
    confusion = None
    for name, search in searches.items():
        estimator = final if name == chosen else search.best_estimator_
        y_pred = estimator.predict(x_test)
        summary, per_class, cm = evaluate(name, y_test, y_pred, labels)
        summary["model"] = summary.pop("baseline")
        summary["cv_f1_macro"] = cv_f1[name]
        summary["refit_time_s"] = train_time_s if name == chosen else float(search.refit_time_)
        summaries.append(summary)
        per_class_all.append(per_class.rename(columns={"baseline": "model"}))
        if name == chosen:
            confusion = cm
    if confusion is None:
        raise RuntimeError(f"Modèle retenu absent des recherches : {chosen}")
    confusion.to_csv(reports / "model_confusion.csv")
    save_confusion_png(
        confusion, reports / "confusion_matrix.png",
        f"{chosen} — matrice de confusion, test")

    test_metrics = pd.DataFrame(summaries)
    test_metrics.to_csv(reports / "model_test_metrics.csv", index=False)
    per_class_df = pd.concat(per_class_all, ignore_index=True)
    per_class_df.to_csv(reports / "model_per_class.csv", index=False)

    baseline = pd.read_csv(reports / "baseline_results.csv")
    chosen_per_class = per_class_df[per_class_df["model"] == chosen]
    test_f1 = float(test_metrics.loc[test_metrics["model"] == chosen, "f1_macro"].iloc[0])
    verdict = acceptance(
        test_f1, float(baseline.loc[baseline["baseline"] == "mots_cles_simple", "f1_macro"].iloc[0]),
        chosen_per_class)

    card = {
        "sklearn_version": sklearn.__version__,
        "seed": SEED,
        "cv_folds": CV_FOLDS,
        "n_train": int(len(train)),
        "n_test": int(len(test)),
        "chosen_model": chosen,
        "selection_reason": reason,
        "cv_f1_macro": cv_f1,
        "best_params": {
            k: (list(v) if isinstance(v, tuple) else v)
            for k, v in searches[chosen].best_params_.items()
        },
        "test_f1_macro": test_f1,
        "test_accuracy": float(test_metrics.loc[test_metrics["model"] == chosen, "accuracy"].iloc[0]),
        "provides_probability": True,
        "probability_method": "predict_proba",
        "calibrated": chosen == "linear_svc",
        "confidence_threshold": threshold["threshold"],
        "confidence_threshold_rule": threshold["rule"],
        "confidence_threshold_estimated_on": "train out-of-fold, not test",
        "needs_human_review_when": "max(predict_proba) < confidence_threshold",
        "preprocessing": "src.preprocessing.preprocess inside TfidfVectorizer",
        "class_weight": "balanced",
        "labels": list(final.classes_),
        "acceptance": verdict,
        "final_fit_seconds": round(train_time_s, 2),
    }
    (models / "model_card.json").write_text(
        json.dumps(card, ensure_ascii=False, indent=2), encoding="utf-8")
    write_report(
        reports / "model_evaluation.md", chosen, reason, cv_f1,
        searches[chosen].best_params_, test_metrics, per_class_df, baseline,
        verdict, threshold, train_time_s, len(train), len(test))

    if verbose:
        print(f"Retenu : {chosen} | F1 macro test {test_f1:.4f} | "
              f"seuil {threshold['threshold']:.2f}")
        print(f"Artefact : {model_path}")
    return {"chosen": chosen, "test_f1_macro": test_f1, "threshold": threshold, "verdict": verdict}


def main() -> None:
    argparse.ArgumentParser(description="Entraînement TF-IDF (Partie 3)").parse_args()
    run()


if __name__ == "__main__":
    main()
