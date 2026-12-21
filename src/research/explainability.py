from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss

from src.research.calibration import load_plan, make_model
from src.research.calibration_reports import read_gzip


def _score(y, p):
    return float(average_precision_score(y, p)), float(brier_score_loss(y, p))


def rf_permutation(root: Path, permutations: int = 3):
    config, lock, X, y, registry, _ = load_plan(root)
    directory = root / "experiments/v2" / config["experiment_id"]
    folds = read_gzip(directory / "evaluation.json.gz")
    rf = next(c for c in config["candidates"] if c["family"] == "rf_regularized")
    groups = json.loads((root / "configs/history/features.json").read_text(encoding="utf-8"))["feature_groups"]
    features = {name: [name] for name in config["predictors"]}
    features.update({"group_" + name: columns for name, columns in groups.items()})
    features["group_relationship_marital"] = ["Relationship_status", "Marital_status"]
    rows = []
    for number, (fold, result) in enumerate(zip(registry["outer"], folds)):
        candidate_result = next(c for c in result["candidate_results"] if c["family"] == "rf_regularized")
        params = candidate_result["selected_hyperparameter"]["parameters"]
        model = make_model(rf, params, config["seeds"]["estimator"])
        model.fit(X.iloc[fold["train"]], y[fold["train"]])
        validation = X.iloc[fold["validation"]].copy()
        yy = y[fold["validation"]]
        native = model.predict_proba(validation)[:, 1]
        recorded = np.asarray(candidate_result["methods"]["native"]["predictions"])
        if not np.allclose(native, recorded, atol=1e-9, rtol=1e-9):
            raise ValueError(f"Reconstructed RF does not match Phase 04 native OOF predictions: {number}")
        baseline_ap, baseline_brier = _score(yy, native)
        rng = np.random.default_rng(505 + number)
        for name, columns in features.items():
            for rep in range(permutations):
                modified = validation.copy()
                shuffled = rng.permutation(len(modified))
                modified.loc[:, columns] = validation.iloc[shuffled][columns].to_numpy()
                p = model.predict_proba(modified)[:, 1]
                ap, brier = _score(yy, p)
                rows.append({"fold_identity": fold["identity"], "repeat": fold["repeat"],
                             "feature": name, "permutation": rep,
                             "ap_drop": baseline_ap-ap, "brier_increase": brier-baseline_brier})
    ranked = {}
    for repeat in range(config["cv"]["outer_repeats"]):
        subset = [r for r in rows if r["repeat"] == repeat and not r["feature"].startswith("group_")]
        values = {name: float(np.mean([r["ap_drop"] for r in subset if r["feature"] == name]))
                  for name in config["predictors"]}
        ranked[str(repeat)] = sorted(values, key=values.get, reverse=True)
    summary = []
    for name in features:
        subset = [r for r in rows if r["feature"] == name]
        fold_means = [float(np.mean([r["ap_drop"] for r in subset if r["fold_identity"] == fold["identity"]]))
                      for fold in registry["outer"]]
        repeat_means = [float(np.mean([r["ap_drop"] for r in subset if r["repeat"] == repeat]))
                        for repeat in range(config["cv"]["outer_repeats"])]
        summary.append({"feature": name, "source_columns": features[name],
                        "ap_drop_mean": float(np.mean(fold_means)),
                        "ap_drop_fold_sd": float(np.std(fold_means, ddof=1)),
                        "ap_drop_by_repeat": repeat_means,
                        "brier_increase_mean": float(np.mean([r["brier_increase"] for r in subset])),
                        "top_three_repeats": sum(name in ranked[str(repeat)][:3] for repeat in range(3))
                        if not name.startswith("group_") else None})
    summary.sort(key=lambda r: r["ap_drop_mean"], reverse=True)
    return {"scope": "Phase 04 RF candidate only; 15 held-out outer folds, 3 permutations each; native base-model probabilities",
            "rows": summary, "single_feature_rank_by_repeat": ranked,
            "interpretation": "Permuting correlated predictors can redistribute importance. Grouped permutations jointly shuffle source columns and measure reliance on their combined information, not causal effects."}


def ebm_reference(root: Path):
    config, _, X, y, registry, _ = load_plan(root)
    folds = read_gzip(root / "experiments/v2" / config["experiment_id"] / "evaluation.json.gz")
    fold = registry["outer"][0]
    candidate = next(c for c in config["candidates"] if c["family"] == "ebm_additive")
    result = next(c for c in folds[0]["candidate_results"] if c["family"] == "ebm_additive")
    model = make_model(candidate, result["selected_hyperparameter"]["parameters"], config["seeds"]["estimator"])
    model.fit(X.iloc[fold["train"]], y[fold["train"]])
    validation = X.iloc[fold["validation"]]
    probability = model.predict_proba(validation)[:, 1]
    if not np.allclose(probability, result["methods"]["native"]["predictions"], atol=1e-9, rtol=1e-9):
        raise ValueError("Reconstructed EBM does not match native OOF predictions")
    terms = model.eval_terms(validation)
    ranked = sorted([{"term": str(name), "mean_abs_log_odds_contribution": float(np.mean(np.abs(terms[:, index]))),
                      "p10": float(np.quantile(terms[:, index], .1)),
                      "p90": float(np.quantile(terms[:, index], .9))}
                     for index, name in enumerate(model.term_names_)],
                    key=lambda row: row["mean_abs_log_odds_contribution"], reverse=True)
    global_view = model.explain_global()
    functions = []
    for item in ranked[:5]:
        index = list(model.term_names_).index(item["term"])
        data = global_view.data(index)
        names, scores = data["names"], data["scores"]
        positions = np.unique(np.linspace(0, len(scores)-1, min(7, len(scores)), dtype=int))
        points = []
        for position in positions:
            label = (f"[{names[position]}, {names[position+1]})" if len(names) == len(scores)+1
                     else str(names[position]))
            points.append({"level_or_interval": label, "centered_log_odds_effect": float(scores[position])})
        functions.append({"term": item["term"], "representative_points": points,
                          "sampling_note": "All categories or up to seven evenly spaced fitted bins; omitted bins are not interpolated."})
    return {"scope": "First Phase 04 outer fold EBM candidate; held-out validation term contributions on model log-odds scale",
            "fold_identity": fold["identity"], "validation_n": len(validation),
            "terms": ranked, "representative_functions": functions,
            "interpretation": "These additive functions describe one fitted EBM, not the selected RF, calibrated probability, or a causal effect."}
