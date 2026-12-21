from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin, clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.model_selection import ParameterGrid, StratifiedKFold
from sklearn.pipeline import Pipeline
from scipy.special import logit

from src.research.legacy_methods import make_model_pipeline
from .metrics import probability_metrics
from .splits import verify_registry


class FeatureScope(TransformerMixin, BaseEstimator):
    def __init__(self, columns: tuple[str, ...]):
        self.columns = columns

    def fit(self, X, y=None):
        if not set(self.columns) <= set(X.columns):
            raise ValueError("Missing approved feature")
        return self

    def transform(self, X):
        return X.loc[:, list(self.columns)].copy()


def make_candidate(config: dict, family: str, feature_name: str, parameters: dict) -> Pipeline:
    seed = config["seeds"]["estimator"]
    if family == "dummy":
        model = DummyClassifier(**parameters)
    elif family == "logistic":
        model = LogisticRegression(max_iter=1000, random_state=seed, **parameters)
    elif family == "rf_regularized":
        model = RandomForestClassifier(random_state=seed, n_jobs=1, **parameters)
    else:
        raise ValueError(f"Unregistered family: {family}")
    feature_options = config["feature_registry"][feature_name]
    allowed = {k: v for k, v in feature_options.items() if k != "drop_columns"}
    columns = tuple(c for c in config["predictors"] if c not in feature_options.get("drop_columns", []))
    return Pipeline([("scope", FeatureScope(columns)), ("pipeline", make_model_pipeline(model, allowed))])


def validate_fixed_ablation(config: dict, left: dict, right: dict) -> None:
    for key in ("family", "parameters", "seed", "split_identity", "scoring"):
        if left[key] != right[key]:
            raise ValueError(f"Fixed-estimator ablation differs in {key}")
    if left["feature_name"] == right["feature_name"]:
        raise ValueError("No feature change in ablation")
    for item in (left, right):
        if item["feature_name"] not in config["feature_registry"]:
            raise ValueError("Unregistered feature configuration")


def run_fixed_ablation(config: dict, estimator: BaseEstimator, family: str,
                       feature_names: tuple[str, str], X: pd.DataFrame, y, folds: list[dict]) -> list[dict]:
    if len(feature_names) != 2 or feature_names[0] == feature_names[1]:
        raise ValueError("Two distinct feature configurations required")
    if X.columns.tolist() != config["predictors"]:
        raise ValueError("Feature scope mismatch")
    parameters = estimator.get_params(deep=False)
    seed = parameters.get("random_state", parameters.get("random_seed"))
    if seed != config["seeds"]["estimator"]:
        raise ValueError("Estimator seed differs from fixed-ablation protocol")
    results = []
    for fold in folds:
        fold_id = fold["identity"]
        for feature_name in feature_names:
            options = config["feature_registry"][feature_name]
            columns = tuple(c for c in config["predictors"] if c not in options.get("drop_columns", []))
            engineered = {k: v for k, v in options.items() if k != "drop_columns"}
            pipeline = Pipeline([("scope", FeatureScope(columns)),
                                 ("pipeline", make_model_pipeline(clone(estimator), engineered))])
            pipeline.fit(X.iloc[fold["train"]], np.asarray(y)[fold["train"]])
            p = pipeline.predict_proba(X.iloc[fold["validation"]])[:, 1]
            results.append({"family": family, "feature_name": feature_name,
                            "parameters": parameters, "seed": seed, "split_identity": fold_id,
                            "scoring": "average_precision", "score": float(average_precision_score(np.asarray(y)[fold["validation"]], p))})
    for fold in folds:
        a, b = [r for r in results if r["split_identity"] == fold["identity"]]
        validate_fixed_ablation(config, a, b)
    return results


def _inner_folds(ids: list[int], y, n_splits: int, seed: int) -> list[dict]:
    local = np.asarray(ids, dtype=int)
    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    return [{"train": local[a].tolist(), "validation": local[b].tolist()} for a, b in cv.split(local, np.asarray(y)[local])]


def _complexity(config: dict, family: str, feature: str, parameters: dict) -> float:
    added = len(config["feature_registry"][feature])
    if family == "dummy":
        return 0.0
    if family == "logistic":
        c = float(parameters["C"])
        return 1.0 + c / (1.0 + c) * 0.1 + added * 0.01
    return (2.0 + float(parameters["max_depth"]) / 100.0
            + 1.0 / float(parameters["min_samples_leaf"]) * 0.1
            + float(parameters["n_estimators"]) / 10000.0 + added * 0.01)


def select_candidate(config: dict, X: pd.DataFrame, y, folds: list[dict], families: list[str] | None = None) -> tuple[dict, list[dict]]:
    families = families or list(config["candidate_registry"])
    scores = []
    for feature in config["active_feature_configurations"]:
        for family in families:
            for parameters in ParameterGrid(config["candidate_registry"][family]["search"]):
                fold_ap = []
                for fold in folds:
                    train, val = fold["train"], fold["validation"]
                    estimator = make_candidate(config, family, feature, parameters)
                    estimator.fit(X.iloc[train], np.asarray(y)[train])
                    prediction = estimator.predict_proba(X.iloc[val])[:, 1]
                    fold_ap.append(float(average_precision_score(np.asarray(y)[val], prediction)))
                scores.append({"family": family, "feature_name": feature, "parameters": parameters,
                               "inner_ap": float(np.mean(fold_ap)), "inner_fold_ap": fold_ap,
                               "complexity": _complexity(config, family, feature, parameters)})
    best_ap = max(row["inner_ap"] for row in scores)
    tolerance = 0.001
    eligible = [row for row in scores if best_ap - row["inner_ap"] <= tolerance]
    selected = min(eligible, key=lambda r: (r["complexity"], scores.index(r)))
    return selected, scores


def _crossfit_selected(config: dict, X: pd.DataFrame, y, training: list[int], seed: int) -> tuple[np.ndarray, list[dict]]:
    outer_ids = np.asarray(training, dtype=int)
    predictions = np.full(len(outer_ids), np.nan)
    selections = []
    cv = StratifiedKFold(config["cv"]["inner_folds"], shuffle=True, random_state=seed)
    lookup = {int(row): position for position, row in enumerate(outer_ids)}
    for fold_number, (a, b) in enumerate(cv.split(outer_ids, np.asarray(y)[outer_ids])):
        fit_ids, val_ids = outer_ids[a].tolist(), outer_ids[b].tolist()
        selection_folds = _inner_folds(fit_ids, y, config["cv"]["inner_folds"], seed + fold_number + 1)
        selected, _ = select_candidate(config, X, y, selection_folds)
        model = make_candidate(config, selected["family"], selected["feature_name"], selected["parameters"])
        model.fit(X.iloc[fit_ids], np.asarray(y)[fit_ids])
        for row, probability in zip(val_ids, model.predict_proba(X.iloc[val_ids])[:, 1]):
            predictions[lookup[row]] = probability
        selections.append({"fold": fold_number, "selected": selected, "fit_ids": fit_ids, "validation_ids": val_ids})
    if not np.isfinite(predictions).all():
        raise ValueError("Incomplete cross-fitted probabilities")
    return predictions, selections


def _fit_mapping(method: str, p, y):
    if method == "uncalibrated":
        return None
    if method == "sigmoid":
        mapping = LogisticRegression(max_iter=1000).fit(logit(np.clip(p, 1e-6, 1 - 1e-6)).reshape(-1, 1), y)
        return mapping
    if method == "isotonic":
        return IsotonicRegression(out_of_bounds="clip").fit(p, y)
    raise ValueError(method)


def _map(method: str, mapping, p):
    p = np.asarray(p, dtype=float)
    if method == "uncalibrated":
        return p
    if method == "sigmoid":
        return mapping.predict_proba(logit(np.clip(p, 1e-6, 1 - 1e-6)).reshape(-1, 1))[:, 1]
    return mapping.predict(p)


def choose_calibration(config: dict, p, y, seed: int) -> tuple[str, Any, list[dict], np.ndarray]:
    y = np.asarray(y, dtype=int)
    methods = [m for m in config["calibration_options"] if m != "isotonic" or int(y.sum()) >= config["selection_rules"]["isotonic_min_positive"]]
    cv = StratifiedKFold(config["cv"]["inner_folds"], shuffle=True, random_state=seed)
    results = []
    held_by_method = {}
    for method in methods:
        held = np.full(len(y), np.nan)
        for a, b in cv.split(p, y):
            mapping = _fit_mapping(method, np.asarray(p)[a], y[a])
            held[b] = _map(method, mapping, np.asarray(p)[b])
        results.append({"method": method, "crossfit_brier": float(brier_score_loss(y, held))})
        held_by_method[method] = held
    best = min(row["crossfit_brier"] for row in results)
    eligible = [row for row in results if row["crossfit_brier"] - best <= 0.001]
    chosen = min(eligible, key=lambda row: methods.index(row["method"]))["method"]
    return chosen, _fit_mapping(chosen, p, y), results, held_by_method[chosen]


def select_decision_policy(config: dict, y, crossfit_probability) -> dict:
    specification = config["decision_policy"]
    objective = specification["objective"]
    if objective == "descriptive_only":
        return dict(specification)
    if objective != "max_balanced_accuracy":
        raise ValueError("Unsupported decision-policy objective")
    from sklearn.metrics import balanced_accuracy_score
    y = np.asarray(y, dtype=int)
    p = np.asarray(crossfit_probability, dtype=float)
    candidates = np.round(np.arange(0.1, 0.91, 0.01), 2)
    scores = [(float(balanced_accuracy_score(y, p >= t)), float(t)) for t in candidates]
    best_score = max(score for score, _ in scores)
    threshold = min(t for score, t in scores if score == best_score)
    return {**specification, "threshold": threshold, "crossfit_balanced_accuracy": best_score,
            "clinical_operating_point": False}


def run_nested(config: dict, X: pd.DataFrame, y, registry: dict) -> dict:
    verify_registry(registry, y)
    if X.columns.tolist() != config["predictors"] or len(X) != registry["n_rows"]:
        raise ValueError("Development feature scope or row count mismatch")
    y = np.asarray(y, dtype=int)
    outer_predictions, candidate_rows, selections = [], [], []
    for outer in registry["outer"]:
        train, val = outer["train"], outer["validation"]
        selected, all_scores = select_candidate(config, X, y, outer["inner"])
        for family in config["candidate_registry"]:
            family_best = max((s for s in all_scores if s["family"] == family), key=lambda s: s["inner_ap"])
            benchmark = make_candidate(config, family, family_best["feature_name"], family_best["parameters"])
            benchmark.fit(X.iloc[train], y[train])
            raw = benchmark.predict_proba(X.iloc[val])[:, 1]
            candidate_rows.append({"fold_identity": outer["identity"], "family": family,
                                   "selection": family_best, "metrics": probability_metrics(y[val], raw, reference_prevalence=float(y[train].mean()))})
        crossfit, crossfit_selections = _crossfit_selected(config, X, y, train, config["seeds"]["crossfit"] + outer["fold"])
        calibration, mapping, calibration_scores, policy_oof = choose_calibration(config, crossfit, y[train], config["seeds"]["crossfit"] + 100 + outer["fold"])
        policy = select_decision_policy(config, y[train], policy_oof)
        final_model = make_candidate(config, selected["family"], selected["feature_name"], selected["parameters"])
        final_model.fit(X.iloc[train], y[train])
        probability = _map(calibration, mapping, final_model.predict_proba(X.iloc[val])[:, 1])
        outer_predictions += [{"row_id": int(row), "repeat": outer["repeat"], "fold_identity": outer["identity"],
                               "y": int(y[row]), "probability": float(prob)} for row, prob in zip(val, probability)]
        selections.append({"fold_identity": outer["identity"], "selected": selected, "calibration": calibration,
                           "calibration_scores": calibration_scores, "crossfit_selections": crossfit_selections,
                           "policy": policy, "metrics": probability_metrics(y[val], probability, policy["threshold"],
                                                                              reference_prevalence=float(y[train].mean()))})
    return {"split_registry_identity": registry["identity"], "predictions": outer_predictions,
            "candidate_benchmarks": candidate_rows, "complete_procedure_folds": selections,
            "evaluation_kind": "smoke_non_final" if registry["outer_folds"] == config["cv"]["smoke_outer_folds"] else "full_nested"}


def fit_locked(config: dict, X: pd.DataFrame, y, seed: int | None = None) -> dict:
    y = np.asarray(y, dtype=int)
    ids = list(range(len(y)))
    seed = config["seeds"]["inner"] if seed is None else seed
    selected, _ = select_candidate(config, X, y, _inner_folds(ids, y, config["cv"]["inner_folds"], seed))
    raw_oof, crossfit_selections = _crossfit_selected(config, X, y, ids, config["seeds"]["crossfit"])
    method, mapping, _, policy_oof = choose_calibration(config, raw_oof, y, config["seeds"]["crossfit"] + 100)
    model = make_candidate(config, selected["family"], selected["feature_name"], selected["parameters"])
    model.fit(X, y)
    return {"model": model, "mapping": mapping, "calibration": method, "selected": selected,
            "crossfit_oof": raw_oof, "crossfit_selections": crossfit_selections,
            "policy": select_decision_policy(config, y, policy_oof)}
