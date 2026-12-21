from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from interpret.glassbox import ExplainableBoostingClassifier
from scipy.special import logit
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, SplineTransformer, StandardScaler
from xgboost import XGBClassifier

from src.research.legacy_methods import make_model_pipeline
from src.research.metrics import probability_metrics
from src.research.splits import build_registry, verify_registry


NUMERIC = ["Age", "Current_semester", "CGPA", "Cost_without_study"]
SPLINE = ["Age", "Cost_without_study"]
OTHER_NUMERIC = ["Current_semester", "CGPA"]


def load_frozen_plan(root: Path) -> tuple[dict, dict, pd.DataFrame, np.ndarray, dict]:
    path = root / "configs/history/candidates.json"
    lock = json.loads((root / "configs/history/candidates.lock.json").read_text(encoding="utf-8"))
    if hashlib.sha256(path.read_bytes()).hexdigest() != lock["config_sha256"]:
        raise ValueError("Phase 02 configuration changed after freeze")
    config = json.loads(path.read_text(encoding="utf-8"))
    development = root / config["development_file"]
    if hashlib.sha256(development.read_bytes()).hexdigest() != config["development_sha256"]:
        raise ValueError("Development data hash mismatch")
    frame = pd.read_csv(development)
    if len(frame) != config["development_rows"] or frame.isna().any().any():
        raise ValueError("Development data integrity mismatch")
    if config["outcome"]["column"] not in frame or not set(config["predictors"]) <= set(frame.columns):
        raise ValueError("Development schema mismatch")
    if set(config["predictors"]) & set(config["excluded"]):
        raise ValueError("Excluded predictor in feature scope")
    X = frame.loc[:, config["predictors"]].copy()
    y = frame[config["outcome"]["column"]].eq(config["outcome"]["positive_label"]).to_numpy(dtype=int)
    registry = build_registry(y, config["cv"]["outer"], config["cv"]["inner"],
                              config["seeds"]["outer"], config["seeds"]["inner"], config["cv"]["repeats"])
    if registry["identity"] != lock["split_registry_identity"]:
        raise ValueError("Phase 02 split identity changed after freeze")
    if list(config["candidates"]) != lock["candidate_order"]:
        raise ValueError("Candidate registry changed after freeze")
    if sum(len(c["configurations"]) for c in config["candidates"].values()) != lock["configurations"]:
        raise ValueError("Search budget changed after freeze")
    return config, lock, X, y, registry


def _encoded_preprocessor(tree: bool) -> ColumnTransformer:
    return ColumnTransformer([
        ("numeric", "passthrough" if tree else StandardScaler(), NUMERIC),
        ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False),
         [c for c in ["Gender", "Family_background", "Relationship_status", "Marital_status", "Living_style", "friend_circle"]]),
    ], sparse_threshold=0)


def make_estimator(name: str, parameters: dict, seed: int):
    if name == "dummy":
        return Pipeline([("preprocessing", _encoded_preprocessor(False)), ("model", DummyClassifier(**parameters))])
    if name == "logistic":
        return Pipeline([("preprocessing", _encoded_preprocessor(False)),
                         ("model", LogisticRegression(C=parameters["C"], max_iter=1500, random_state=seed))])
    if name == "spline_logistic":
        preprocessor = ColumnTransformer([
            ("spline", Pipeline([("basis", SplineTransformer(n_knots=parameters["n_knots"], degree=3,
                                                             include_bias=False, extrapolation="linear")),
                                 ("scale", StandardScaler())]), SPLINE),
            ("numeric", StandardScaler(), OTHER_NUMERIC),
            ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False),
             ["Gender", "Family_background", "Relationship_status", "Marital_status", "Living_style", "friend_circle"]),
        ], sparse_threshold=0)
        return Pipeline([("preprocessing", preprocessor),
                         ("model", LogisticRegression(C=parameters["C"], max_iter=2000, random_state=seed))])
    if name == "rf_regularized":
        return Pipeline([("preprocessing", _encoded_preprocessor(True)),
                         ("model", RandomForestClassifier(**parameters, random_state=seed, n_jobs=1))])
    if name == "historical_rf_reference":
        return make_model_pipeline(RandomForestClassifier(**parameters, random_state=seed, n_jobs=1), {})
    if name in ("ebm_additive", "ebm_two_interactions"):
        return ExplainableBoostingClassifier(**parameters, n_jobs=1, random_state=seed,
                                             validation_size=0.15, early_stopping_rounds=30)
    if name == "catboost":
        categorical = ["Gender", "Family_background", "Relationship_status", "Marital_status", "Living_style", "friend_circle"]
        return CatBoostClassifier(**parameters, cat_features=categorical, random_seed=seed, thread_count=1,
                                  loss_function="Logloss", verbose=False, allow_writing_files=False)
    if name == "xgboost":
        return Pipeline([("preprocessing", _encoded_preprocessor(True)),
                         ("model", XGBClassifier(**parameters, random_state=seed, n_jobs=1,
                                                 eval_metric="logloss", tree_method="hist"))])
    raise ValueError(f"Unregistered model: {name}")


def _fit_score(name: str, parameters: dict, X, y, train: list[int], validation: list[int], seed: int,
               include_train: bool = True) -> dict:
    model = make_estimator(name, parameters, seed)
    start = time.perf_counter()
    model.fit(X.iloc[train], y[train])
    fit_seconds = time.perf_counter() - start
    start = time.perf_counter()
    p = model.predict_proba(X.iloc[validation])[:, 1]
    predict_seconds = time.perf_counter() - start
    train_metrics = None
    if include_train:
        train_p = model.predict_proba(X.iloc[train])[:, 1]
        train_metrics = {"average_precision": float(average_precision_score(y[train], train_p)),
                         "roc_auc": float(roc_auc_score(y[train], train_p))}
    metrics = probability_metrics(y[validation], p, reference_prevalence=float(y[train].mean()))
    return {"model": model, "probability": p, "metrics": metrics, "train_metrics": train_metrics,
            "fit_seconds": fit_seconds, "predict_seconds": predict_seconds,
            "complexity": model_complexity(name, model, parameters)}


def model_complexity(name: str, model, parameters: dict) -> dict:
    if name in ("logistic", "spline_logistic"):
        fitted = model.named_steps["model"]
        return {"encoded_features": int(fitted.coef_.shape[1]),
                "nonzero_coefficients": int((np.abs(fitted.coef_) > 1e-8).sum()), "C": parameters["C"]}
    if name in ("rf_regularized", "historical_rf_reference"):
        fitted = model.named_steps["model"] if isinstance(model, Pipeline) else model
        return {"trees": len(fitted.estimators_), "mean_depth": float(np.mean([t.tree_.max_depth for t in fitted.estimators_])),
                "mean_leaf_count": float(np.mean([t.tree_.n_leaves for t in fitted.estimators_])),
                "max_depth_bound": parameters["max_depth"], "min_samples_leaf": parameters["min_samples_leaf"]}
    if name.startswith("ebm"):
        return {"terms": len(model.term_features_), "interaction_terms": int(sum(len(t) > 1 for t in model.term_features_)),
                "configured_max_rounds": parameters["max_rounds"]}
    if name == "catboost":
        return {"trees": int(model.tree_count_), "depth_bound": parameters["depth"]}
    if name == "xgboost":
        return {"trees": parameters["n_estimators"], "depth_bound": parameters["max_depth"]}
    return {"strategy": "prior"}


def _rank(config: dict, name: str, parameters: dict) -> tuple:
    order = config["selection"]["complexity_order"].index(name)
    if name == "rf_regularized":
        return (order, parameters["max_depth"], -parameters["min_samples_leaf"], parameters["n_estimators"])
    if name in ("logistic", "spline_logistic"):
        return (order, parameters.get("n_knots", 0), parameters["C"])
    return (order,)


def _choose(config: dict, rows: list[dict]) -> dict:
    best_ap = max(row["inner_ap"] for row in rows)
    close_ap = [row for row in rows if best_ap - row["inner_ap"] <= config["selection"]["ap_practical_tolerance"]]
    best_brier = min(row["inner_brier"] for row in close_ap)
    close_brier = [row for row in close_ap if row["inner_brier"] - best_brier <= config["selection"]["brier_practical_tolerance"]]
    return min(close_brier, key=lambda row: (_rank(config, row["family"], row["parameters"]), row["config_index"]))


def run_outer_fold(config: dict, X: pd.DataFrame, y: np.ndarray, fold: dict) -> dict:
    train, validation = fold["train"], fold["validation"]
    inner_rows = []
    failures = []
    for family, specification in config["candidates"].items():
        if family == "historical_rf_reference":
            continue
        for index, parameters in enumerate(specification["configurations"]):
            scores = []
            try:
                for inner in fold["inner"]:
                    scored = _fit_score(family, parameters, X, y, inner["train"], inner["validation"],
                                        config["seeds"]["estimator"], include_train=True)
                    scores.append({"ap": scored["metrics"]["average_precision"],
                                   "roc_auc": scored["metrics"]["roc_auc"],
                                   "brier": scored["metrics"]["brier_score"],
                                   "train_ap": scored["train_metrics"]["average_precision"],
                                   "train_roc_auc": scored["train_metrics"]["roc_auc"],
                                   "fit_seconds": scored["fit_seconds"]})
                inner_rows.append({"family": family, "config_index": index, "parameters": parameters,
                                   "inner_ap": float(np.mean([s["ap"] for s in scores])),
                                   "inner_ap_sd": float(np.std([s["ap"] for s in scores], ddof=1)),
                                   "inner_roc_auc": float(np.mean([s["roc_auc"] for s in scores])),
                                   "inner_brier": float(np.mean([s["brier"] for s in scores])),
                                   "inner_train_ap": float(np.mean([s["train_ap"] for s in scores])),
                                   "inner_train_roc_auc": float(np.mean([s["train_roc_auc"] for s in scores])),
                                   "inner_fit_seconds": float(sum(s["fit_seconds"] for s in scores))})
            except Exception as exc:
                failures.append({"family": family, "config_index": index, "stage": "inner", "error": repr(exc)})
    available = {row["family"] for row in inner_rows}
    eligible = set(config["selection"]["eligible_candidates"])
    if available != eligible:
        raise RuntimeError(f"Prespecified candidate family incomplete: {sorted(eligible - available)}; failures={failures}")
    family_best = {family: _choose(config, [row for row in inner_rows if row["family"] == family])
                   for family in config["selection"]["eligible_candidates"]}
    selected = _choose(config, list(family_best.values()))
    outer_candidates = []
    for family in config["candidates"]:
        row = family_best.get(family)
        if family == "historical_rf_reference":
            row = {"family": family, "config_index": 0, "parameters": config["candidates"][family]["configurations"][0],
                   "inner_ap": None, "inner_brier": None, "selection_eligible": False}
        try:
            scored = _fit_score(family, row["parameters"], X, y, train, validation, config["seeds"]["estimator"])
            outer_candidates.append({"family": family, "fold_identity": fold["identity"], "repeat": fold["repeat"],
                                     "fold": fold["fold"], "selected_configuration": row,
                                     "metrics": scored["metrics"], "train_metrics": scored["train_metrics"],
                                     "fit_seconds": scored["fit_seconds"], "predict_seconds": scored["predict_seconds"],
                                     "complexity": scored["complexity"],
                                     "predictions": [{"row_id": int(i), "y": int(y[i]), "probability": float(p)}
                                                     for i, p in zip(validation, scored["probability"])],
                                     "selection_eligible": family != "historical_rf_reference"})
        except Exception as exc:
            failures.append({"family": family, "stage": "outer", "error": repr(exc)})
            if family != "historical_rf_reference":
                raise
    selected_outer = next(row for row in outer_candidates if row["family"] == selected["family"])
    return {"fold_identity": fold["identity"], "repeat": fold["repeat"], "fold": fold["fold"],
            "inner_results": inner_rows, "family_selected": family_best, "complete_selection": selected,
            "complete_procedure_metrics": selected_outer["metrics"], "candidates": outer_candidates,
            "failures": failures}


def validate_evaluation(config: dict, registry: dict, folds: list[dict]) -> None:
    verify_registry(registry, [item["y"] for item in sorted(
        (p for f in folds if f["repeat"] == 0 for p in f["candidates"][0]["predictions"]),
        key=lambda p: p["row_id"])])
    if [f["fold_identity"] for f in folds] != [f["identity"] for f in registry["outer"]]:
        raise ValueError("Evaluation fold identities mismatch")
    for fold, recorded in zip(registry["outer"], folds):
        expected = set(fold["validation"])
        if {c["family"] for c in recorded["candidates"]} != set(config["candidates"]):
            raise ValueError("Incomplete candidate benchmark")
        for candidate in recorded["candidates"]:
            if set(p["row_id"] for p in candidate["predictions"]) != expected:
                raise ValueError("Candidate OOF coverage mismatch")
            if candidate["fold_identity"] != fold["identity"]:
                raise ValueError("Candidate fold identity mismatch")
