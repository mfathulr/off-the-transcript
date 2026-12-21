from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit, logit
from sklearn.dummy import DummyClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline


def load_plan(root: Path):
    path = root / "configs/history/calibration.json"
    lock = json.loads((root / "configs/history/calibration.lock.json").read_text(encoding="utf-8"))
    if hashlib.sha256(path.read_bytes()).hexdigest() != lock["config_sha256"]:
        raise ValueError("Phase 04 plan changed after freeze")
    config = json.loads(path.read_text(encoding="utf-8"))
    data = root / config["development_file"]
    if hashlib.sha256(data.read_bytes()).hexdigest() != config["development_sha256"]:
        raise ValueError("Development data identity changed")
    frame = pd.read_csv(data)
    if len(frame) != config["development_rows"] or frame.isna().any().any():
        raise ValueError("Development data integrity mismatch")
    if set(config["predictors"]) & set(config["excluded"]):
        raise ValueError("Excluded predictor in scope")
    X = frame[config["predictors"]].copy()
    y = frame.Depression.eq("Yes").to_numpy(dtype=int)
    cv = config["cv"]
    seeds = config["seeds"]
    from src.research.splits import build_registry, verify_registry

    registry = build_registry(y, cv["outer_folds"], cv["inner_folds"], seeds["outer"], seeds["inner"], cv["outer_repeats"])
    verify_registry(registry, y)
    if registry["identity"] != lock["split_registry_identity"] or len(registry["outer"]) != lock["outer_fold_count"]:
        raise ValueError("Phase 04 split identity changed")
    if [c["family"] for c in config["candidates"]] != lock["candidate_order"]:
        raise ValueError("Candidate order changed")
    if sum(len(c["phase02_config_indices"]) for c in config["candidates"]) != lock["candidate_configurations"]:
        raise ValueError("Candidate budget changed")
    phase02 = json.loads((root / "configs/history/candidates.json").read_text(encoding="utf-8"))
    return config, lock, X, y, registry, phase02


def parameters_for(phase02: dict, candidate: dict) -> list[dict]:
    family = candidate["family"]
    source = "spline_logistic" if family == "spline_logistic_combined" else family
    return [phase02["candidates"][source]["configurations"][i] for i in candidate["phase02_config_indices"]]


def make_model(candidate: dict, parameters: dict, seed: int):
    family = candidate["family"]
    if family == "spline_logistic_combined":
        from src.research.features import make_interaction_model

        return make_interaction_model("spline_logistic", "combined", parameters, seed)
    if family == "dummy":
        return Pipeline([("model", DummyClassifier(**parameters))])
    from src.research.candidates import make_estimator

    return make_estimator(family, parameters, seed)


def _folds(ids, y, folds: int, seed: int):
    local = np.asarray(ids, dtype=int)
    cv = StratifiedKFold(folds, shuffle=True, random_state=seed)
    return [(local[a], local[b]) for a, b in cv.split(local, y[local])]


def _basic(y, p):
    return {"ap": float(average_precision_score(y, p)), "brier": float(brier_score_loss(y, p)),
            "log_loss": float(log_loss(y, np.clip(p, 1e-12, 1-1e-12), labels=[0, 1]))}


def _select(rows: list[dict], config: dict, key: str) -> dict:
    rule = config["selection"]
    ap_best = max(r["ap"] for r in rows)
    eligible = [r for r in rows if ap_best-r["ap"] <= rule["ap_tolerance"]]
    brier_best = min(r["brier"] for r in eligible)
    eligible = [r for r in eligible if r["brier"]-brier_best <= rule["brier_tolerance"]]
    if key == "parameters":
        return min(eligible, key=lambda r: (r["log_loss"], r["parameter_index"]))
    if key == "method":
        return min(eligible, key=lambda r: (r["log_loss"], config["calibration"]["methods"].index(r["method"])))
    return min(eligible, key=lambda r: (r["log_loss"], rule["complexity_order"].index(r["family"]),
                                        config["calibration"]["methods"].index(r["method"])))


def tune(config, phase02, candidate, X, y, ids, folds=None, seed=None):
    if folds is None:
        folds = _folds(ids, y, config["cv"]["inner_folds"], seed)
    rows = []
    for index, parameters in enumerate(parameters_for(phase02, candidate)):
        metrics = []
        for train, validation in folds:
            model = make_model(candidate, parameters, config["seeds"]["estimator"])
            model.fit(X.iloc[train], y[train])
            metrics.append(_basic(y[validation], model.predict_proba(X.iloc[validation])[:, 1]))
        rows.append({"parameter_index": index, "parameters": parameters,
                     **{k: float(np.mean([m[k] for m in metrics])) for k in ("ap", "brier", "log_loss")}})
    return _select(rows, config, "parameters"), rows


def crossfit_probability(config, phase02, candidate, X, y, ids, seed):
    ids = np.asarray(ids, dtype=int)
    probability = np.full(len(y), np.nan)
    selections = []
    folds = _folds(ids, y, config["cv"]["calibration_crossfit_folds"], seed)
    for k, (train, validation) in enumerate(folds):
        selected, _ = tune(config, phase02, candidate, X, y, train, seed=seed+100+k)
        model = make_model(candidate, selected["parameters"], config["seeds"]["estimator"])
        model.fit(X.iloc[train], y[train])
        probability[validation] = model.predict_proba(X.iloc[validation])[:, 1]
        selections.append({"validation_ids": validation.tolist(), "parameter_index": selected["parameter_index"]})
    if not np.isfinite(probability[ids]).all() or np.isfinite(probability[np.setdiff1d(np.arange(len(y)), ids)]).any():
        raise ValueError("Calibration OOF coverage or isolation failure")
    return probability[ids], selections


def fit_calibrator(method, p, y):
    if method == "native":
        return None
    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1-1e-6)
    if method == "sigmoid":
        return LogisticRegression(C=1e6, max_iter=1000).fit(logit(p).reshape(-1, 1), y)
    if method == "isotonic":
        return IsotonicRegression(out_of_bounds="clip").fit(p, y)
    raise ValueError("Unregistered calibrator")


def apply_calibrator(method, calibrator, p):
    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1-1e-6)
    if method == "native":
        return p
    if method == "sigmoid":
        return calibrator.predict_proba(logit(p).reshape(-1, 1))[:, 1]
    if method == "isotonic":
        return calibrator.predict(p)
    raise ValueError("Unregistered calibrator")


class ProbabilityPipeline:
    def __init__(self, model, method, calibrator):
        self.model = model
        self.method = method
        self.calibrator = calibrator

    def predict_proba(self, X):
        p = apply_calibrator(self.method, self.calibrator, self.model.predict_proba(X)[:, 1])
        return np.column_stack([1-p, p])


def calibration_cv(config, y, p, seed):
    ids = np.arange(len(y))
    folds = _folds(ids, y, config["cv"]["calibration_method_folds"], seed)
    c = config["calibration"]
    feasible = (len(y) >= c["minimum_isotonic_n"] and int(y.sum()) >= c["minimum_isotonic_positive"]
                and int((1-y).sum()) >= c["minimum_isotonic_negative"])
    rows = []
    for method in c["methods"]:
        if method == "isotonic" and not feasible:
            continue
        scores = []
        for train, validation in folds:
            if method == "isotonic" and (y[train].sum() < c["minimum_isotonic_positive"] or
                                          (1-y[train]).sum() < c["minimum_isotonic_negative"]):
                raise ValueError("Insufficient isotonic calibration events")
            calibrator = fit_calibrator(method, p[train], y[train])
            scores.append(_basic(y[validation], apply_calibrator(method, calibrator, p[validation])))
        rows.append({"method": method, **{k: float(np.mean([m[k] for m in scores]))
                                           for k in ("ap", "brier", "log_loss")}})
    return _select(rows, config, "method"), rows


def run_outer_fold(config, phase02, X, y, fold):
    train = np.asarray(fold["train"], dtype=int)
    validation = np.asarray(fold["validation"], dtype=int)
    candidates = []
    for candidate in config["candidates"]:
        family = candidate["family"]
        start = time.perf_counter()
        selected, search = tune(config, phase02, candidate, X, y, train,
                                folds=[(np.asarray(i["train"]), np.asarray(i["validation"])) for i in fold["inner"]])
        oof, crossfit_selections = crossfit_probability(
            config, phase02, candidate, X, y, train,
            config["seeds"]["calibration_crossfit"] + fold["repeat"]*100 + fold["fold"])
        method_selected, method_cv = calibration_cv(
            config, y[train], oof, config["seeds"]["calibration_method"] + fold["repeat"]*100 + fold["fold"])
        calibrators = {method: fit_calibrator(method, oof, y[train]) for method in config["calibration"]["methods"]}
        model = make_model(candidate, selected["parameters"], config["seeds"]["estimator"])
        model.fit(X.iloc[train], y[train])
        fit_seconds = time.perf_counter()-start
        prediction_start = time.perf_counter()
        native = model.predict_proba(X.iloc[validation])[:, 1]
        train_native = model.predict_proba(X.iloc[train])[:, 1]
        from src.research.metrics import probability_metrics

        methods = {}
        for method in config["calibration"]["methods"]:
            p = apply_calibrator(method, calibrators[method], native)
            train_p = apply_calibrator(method, calibrators[method], train_native)
            methods[method] = {"metrics": probability_metrics(y[validation], p, reference_prevalence=float(y[train].mean())),
                               "train_ap": float(average_precision_score(y[train], train_p)),
                               "predictions": p.tolist()}
            methods[method]["ap_gap"] = methods[method]["train_ap"] - methods[method]["metrics"]["average_precision"]
        elapsed_predict = time.perf_counter()-prediction_start
        from src.research.candidates import model_complexity

        complexity_family = "spline_logistic" if family == "spline_logistic_combined" else family
        complexity = model_complexity(complexity_family, model, selected["parameters"])
        candidates.append({"family": family, "representation": candidate["representation"],
                           "selected_hyperparameter": selected, "hyperparameter_search": search,
                           "calibration_crossfit_selections": crossfit_selections,
                           "selected_method": method_selected["method"], "calibration_cv": method_cv,
                           "complexity": complexity, "fit_seconds": fit_seconds,
                           "predict_seconds": elapsed_predict, "methods": methods})
    selection_rows = [{"family": c["family"], **next(m for m in c["calibration_cv"] if m["method"] == c["selected_method"])}
                      for c in candidates]
    selected = _select(selection_rows, config, "candidate")
    return {"fold_identity": fold["identity"], "repeat": fold["repeat"], "fold": fold["fold"],
            "validation_ids": validation.tolist(), "validation_y": y[validation].tolist(),
            "candidate_results": candidates,
            "complete_selection": {"family": selected["family"], "method": selected["method"],
                                   "calibration_cv": selected}}


def validate_folds(config, registry, y, folds):
    from src.research.splits import verify_registry

    verify_registry(registry, y)
    if len(folds) != len(registry["outer"]):
        raise ValueError("Incomplete Phase 04 outer evaluation")
    for expected, actual in zip(registry["outer"], folds):
        if actual["fold_identity"] != expected["identity"] or actual["validation_ids"] != expected["validation"]:
            raise ValueError("Outer fold identity mismatch")
        if actual["validation_y"] != y[expected["validation"]].tolist():
            raise ValueError("Outer labels mismatch")
        if [c["family"] for c in actual["candidate_results"]] != [c["family"] for c in config["candidates"]]:
            raise ValueError("Candidate registry incomplete")
        for c in actual["candidate_results"]:
            if set(c["methods"]) != set(config["calibration"]["methods"]):
                raise ValueError("Calibration matrix incomplete")
            if any(len(m["predictions"]) != len(expected["validation"]) for m in c["methods"].values()):
                raise ValueError("Prediction coverage mismatch")
            train = set(expected["train"])
            sets = c["calibration_crossfit_selections"]
            if sorted(i for s in sets for i in s["validation_ids"]) != sorted(train):
                raise ValueError("Calibration crossfit coverage mismatch")
        selected = actual["complete_selection"]
        if selected["family"] not in [c["family"] for c in actual["candidate_results"]]:
            raise ValueError("Complete selection family missing")
