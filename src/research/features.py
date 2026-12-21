from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from interpret.glassbox import ExplainableBoostingClassifier
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import (FunctionTransformer, KBinsDiscretizer, OneHotEncoder,
                                   PolynomialFeatures, SplineTransformer, StandardScaler)
from xgboost import XGBClassifier

from src.research.candidates import _choose as phase02_choose
from src.research.candidates import model_complexity as phase02_complexity
from src.research.metrics import probability_metrics, subgroup_table
from src.research.splits import build_registry, verify_registry


NUMERIC = {"Age", "Current_semester", "CGPA", "Cost_without_study"}


def load_plan(root: Path) -> tuple[dict, dict, pd.DataFrame, np.ndarray, dict, list[dict]]:
    path = root / "configs/history/features.json"
    lock = json.loads((root / "configs/history/features.lock.json").read_text(encoding="utf-8"))
    if hashlib.sha256(path.read_bytes()).hexdigest() != lock["config_sha256"]:
        raise ValueError("Phase 03 configuration changed after freeze")
    config = json.loads(path.read_text(encoding="utf-8"))
    data_path = root / config["development_file"]
    if hashlib.sha256(data_path.read_bytes()).hexdigest() != config["development_sha256"]:
        raise ValueError("Development data identity mismatch")
    frame = pd.read_csv(data_path)
    if len(frame) != config["development_rows"] or frame.isna().any().any():
        raise ValueError("Development data integrity mismatch")
    X = frame.loc[:, config["predictors"]].copy()
    y = frame.Depression.eq("Yes").to_numpy(dtype=int)
    registry = build_registry(y, 5, 3, config["seeds"]["outer"], config["seeds"]["inner"])
    if registry["identity"] != config["split_registry_identity"] or registry["identity"] != lock["split_registry_identity"]:
        raise ValueError("Split identity mismatch")
    phase02_rel = f"{config['phase02_reference']['run']}/evaluation.json"
    phase02_path = root / phase02_rel
    if phase02_path.exists():
        raw_phase02 = phase02_path.read_bytes()
    else:
        import zipfile

        archive_path = root / "archives/phase05a-research-checkpoint.zip"
        with zipfile.ZipFile(archive_path, "r") as zf:
            raw_phase02 = zf.read(phase02_rel)
    if hashlib.sha256(raw_phase02).hexdigest() != config["phase02_reference"]["evaluation_sha256"]:
        raise ValueError("Phase 02 reference changed")
    reference = json.loads(raw_phase02.decode("utf-8"))["folds"]
    phase02_config = json.loads((root / "configs/history/candidates.json").read_text(encoding="utf-8"))
    if [f["fold_identity"] for f in reference] != [f["identity"] for f in registry["outer"]]:
        raise ValueError("Phase 02 outer fold mismatch")
    for fold in reference:
        for family in config["candidate_scope"]:
            selected = fold["family_selected"][family]
            recomputed = phase02_choose(phase02_config, [r for r in fold["inner_results"] if r["family"] == family])
            if selected != recomputed:
                raise ValueError("Phase 02 reference was not selected from inner folds")
    return config, lock, X, y, registry, reference


def columns_for(config: dict, representation: str) -> list[str]:
    all_columns = config["predictors"]
    groups = config["feature_groups"]
    if representation == "all":
        return list(all_columns)
    if representation.startswith("drop_") and representation[5:] in groups:
        return [c for c in all_columns if c not in groups[representation[5:]]]
    if representation.startswith("only_") and representation[5:] in groups:
        return [c for c in all_columns if c in groups[representation[5:]]]
    drops = {"drop_relationship": ["Relationship_status"], "drop_marital": ["Marital_status"],
             "drop_both_relationship_marital": ["Relationship_status", "Marital_status"],
             "drop_gender": ["Gender"]}
    if representation in drops:
        return [c for c in all_columns if c not in drops[representation]]
    if representation == "social_economic":
        return [c for c in all_columns if c in groups["social"] + groups["economic"]]
    raise ValueError(f"Unregistered representation: {representation}")


def make_group_model(name: str, parameters: dict, columns: list[str], seed: int):
    if name == "ebm_additive":
        return ExplainableBoostingClassifier(**parameters, n_jobs=1, random_state=seed,
                                             validation_size=0.15, early_stopping_rounds=30)
    numeric = [c for c in columns if c in NUMERIC]
    categorical = [c for c in columns if c not in NUMERIC]
    parts = []
    if numeric:
        parts.append(("numeric", "passthrough", numeric))
    if categorical:
        parts.append(("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical))
    preprocessing = ColumnTransformer(parts, sparse_threshold=0)
    if name == "rf_regularized":
        estimator = RandomForestClassifier(**parameters, random_state=seed, n_jobs=1)
    elif name == "xgboost":
        estimator = XGBClassifier(**parameters, random_state=seed, n_jobs=1, eval_metric="logloss", tree_method="hist")
    else:
        raise ValueError(f"Unsupported group model: {name}")
    return Pipeline([("preprocessing", preprocessing), ("model", estimator)])


class InteractionEngineer(TransformerMixin, BaseEstimator):
    def __init__(self, representation: str, quantiles: int = 4):
        self.representation = representation
        self.quantiles = quantiles

    def fit(self, X, y=None):
        if self.representation in ("family_cost", "combined"):
            self.cost_edges_ = np.unique(np.quantile(X["Cost_without_study"],
                                                     np.linspace(0, 1, self.quantiles + 1)[1:-1]))
        return self

    def transform(self, X):
        out = X.copy()
        if self.representation in ("cgpa_friend", "combined"):
            out["CGPA_x_friend_circle"] = out.CGPA.astype(float) * out.friend_circle.eq("Yes").astype(float)
        if self.representation in ("gender_relationship", "combined"):
            out["Gender_x_Relationship_status"] = out.Gender.astype(str) + "__" + out.Relationship_status.astype(str)
        if self.representation in ("family_cost", "combined"):
            band = np.searchsorted(self.cost_edges_, out.Cost_without_study.to_numpy(), side="right")
            out["Family_background_x_cost_quantile"] = out.Family_background.astype(str) + "__q" + pd.Series(band, index=out.index).astype(str)
        return out


def _spline(n_knots: int):
    return Pipeline([("basis", SplineTransformer(n_knots=n_knots, degree=3, include_bias=False,
                                                  extrapolation="linear")), ("scale", StandardScaler())])


def make_numerical_model(representation: str, parameters: dict, seed: int):
    age_mode = "spline"
    cost_mode = "spline"
    cgpa_mode = "continuous"
    if representation == "age_cost_linear":
        age_mode = cost_mode = "linear"
    elif representation == "age_quadratic_cost_spline":
        age_mode = "quadratic"
    elif representation == "age_spline_cost_linear":
        cost_mode = "linear"
    elif representation == "age_spline_cost_log":
        cost_mode = "log"
    elif representation == "age_spline_cost_quantile":
        cost_mode = "quantile"
    elif representation == "age_cost_spline_cgpa_quantile":
        cgpa_mode = "quantile"
    elif representation != "age_cost_spline":
        raise ValueError(f"Unregistered numeric representation: {representation}")
    age = {"spline": _spline(parameters["n_knots"]), "linear": StandardScaler(),
           "quadratic": Pipeline([("quadratic", PolynomialFeatures(degree=2, include_bias=False)),
                                  ("scale", StandardScaler())])}[age_mode]
    cost = {"spline": _spline(parameters["n_knots"]), "linear": StandardScaler(),
            "log": Pipeline([("log", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
                             ("scale", StandardScaler())]),
            "quantile": KBinsDiscretizer(n_bins=4, encode="onehot-dense", strategy="quantile")}[cost_mode]
    cgpa = StandardScaler() if cgpa_mode == "continuous" else KBinsDiscretizer(n_bins=4, encode="onehot-dense", strategy="quantile")
    preprocessor = ColumnTransformer([
        ("age", age, ["Age"]), ("cost", cost, ["Cost_without_study"]),
        ("cgpa", cgpa, ["CGPA"]), ("semester", StandardScaler(), ["Current_semester"]),
        ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False),
         ["Gender", "Family_background", "Relationship_status", "Marital_status", "Living_style", "friend_circle"]),
    ], sparse_threshold=0)
    return Pipeline([("preprocessing", preprocessor),
                     ("model", LogisticRegression(C=parameters["C"], max_iter=2000, random_state=seed))])


def make_interaction_model(name: str, representation: str, parameters: dict, seed: int):
    if representation not in ("none", "cgpa_friend", "gender_relationship", "family_cost", "combined"):
        raise ValueError("Unregistered interaction")
    extra_numeric = ["CGPA_x_friend_circle"] if representation in ("cgpa_friend", "combined") else []
    extra_categorical = []
    if representation in ("gender_relationship", "combined"):
        extra_categorical.append("Gender_x_Relationship_status")
    if representation in ("family_cost", "combined"):
        extra_categorical.append("Family_background_x_cost_quantile")
    categorical = ["Gender", "Family_background", "Relationship_status", "Marital_status", "Living_style", "friend_circle"] + extra_categorical
    if name == "rf_regularized":
        preprocessor = ColumnTransformer([
            ("numeric", "passthrough", ["Age", "Current_semester", "CGPA", "Cost_without_study"] + extra_numeric),
            ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical),
        ], sparse_threshold=0)
        estimator = RandomForestClassifier(**parameters, random_state=seed, n_jobs=1)
    elif name == "spline_logistic":
        preprocessor = ColumnTransformer([
            ("spline", _spline(parameters["n_knots"]), ["Age", "Cost_without_study"]),
            ("numeric", StandardScaler(), ["Current_semester", "CGPA"] + extra_numeric),
            ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical),
        ], sparse_threshold=0)
        estimator = LogisticRegression(C=parameters["C"], max_iter=2000, random_state=seed)
    else:
        raise ValueError("Unsupported interaction model")
    return Pipeline([("interactions", InteractionEngineer(representation)),
                     ("preprocessing", preprocessor), ("model", estimator)])


def _score(model, X: pd.DataFrame, y: np.ndarray, train: list[int], validation: list[int],
           family: str, parameters: dict) -> dict:
    start = time.perf_counter()
    model.fit(X.iloc[train], y[train])
    fit_seconds = time.perf_counter() - start
    start = time.perf_counter()
    probability = model.predict_proba(X.iloc[validation])[:, 1]
    predict_seconds = time.perf_counter() - start
    train_probability = model.predict_proba(X.iloc[train])[:, 1]
    metrics = probability_metrics(y[validation], probability, reference_prevalence=float(y[train].mean()))
    train_ap = float(average_precision_score(y[train], train_probability))
    train_roc = float(roc_auc_score(y[train], train_probability))
    try:
        complexity = phase02_complexity(family, model, parameters)
    except (AttributeError, KeyError):
        fitted = model.named_steps["model"]
        complexity = {"encoded_features": int(fitted.coef_.shape[1]), "C": parameters.get("C")}
    result = {"metrics": metrics, "train_ap": train_ap, "train_roc_auc": train_roc,
              "ap_gap": train_ap - metrics["average_precision"], "roc_auc_gap": train_roc - metrics["roc_auc"],
              "fit_seconds": fit_seconds, "predict_seconds": predict_seconds, "complexity": complexity,
              "predictions": [[int(i), float(p)] for i, p in zip(validation, probability)]}
    return result


def _row(fold: dict, stage: str, family: str, representation: str, parameters: dict, result: dict,
         reference_source: str) -> dict:
    return {"stage": stage, "family": family, "representation": representation,
            "fold_identity": fold["identity"], "repeat": fold["repeat"], "fold": fold["fold"],
            "parameters": parameters, "reference_source": reference_source, **result}


def _with_subgroups(row: dict, X: pd.DataFrame, y: np.ndarray) -> dict:
    ids = [i for i, _ in row["predictions"]]
    probability = np.asarray([p for _, p in row["predictions"]])
    frame = X.iloc[ids].copy().reset_index(drop=True)
    frame["Gender_x_Relationship_status_audit"] = frame.Gender.astype(str) + " × " + frame.Relationship_status.astype(str)
    subgroups = {column: subgroup_table(frame, y[ids], probability, column, threshold=0.5,
                                       minimum_n=30, minimum_events=5)
                 for column in ("Gender", "Relationship_status", "Gender_x_Relationship_status_audit")}
    distribution = {"mean": float(np.mean(probability)), "median": float(np.median(probability)),
                    "q10": float(np.quantile(probability, 0.1)), "q90": float(np.quantile(probability, 0.9))}
    return {**row, "stage": "relationship", "subgroups": subgroups, "probability_distribution": distribution}


def run_fixed_fold(config: dict, X: pd.DataFrame, y: np.ndarray, fold: dict, phase02_fold: dict) -> dict:
    if fold["identity"] != phase02_fold["fold_identity"]:
        raise ValueError("Phase 02 and Phase 03 folds differ")
    seed = config["seeds"]["estimator"]
    train, validation = fold["train"], fold["validation"]
    rows = []
    cache = {}

    def group(family: str, representation: str, stage: str):
        key = (family, representation)
        if key not in cache:
            parameters = phase02_fold["family_selected"][family]["parameters"]
            columns = columns_for(config, representation)
            model = make_group_model(family, parameters, columns, seed)
            scored = _score(model, X[columns], y, train, validation, family, parameters)
            cache[key] = _row(fold, stage, family, representation, parameters, scored,
                              "Phase 02 inner-selected fold-specific configuration")
        return {**cache[key], "stage": stage}

    for family in config["group_matrix"]["models"]:
        for representation in config["group_matrix"]["representations"]:
            rows.append(group(family, representation, "group"))
    for family in config["relationship_matrix"]["models"]:
        for representation in config["relationship_matrix"]["representations"]:
            rows.append(_with_subgroups(group(family, representation, "relationship"), X, y))
    numeric_parameters = config["numerical_matrix"]["fixed_parameters"]
    for representation in config["numerical_matrix"]["representations"]:
        model = make_numerical_model(representation, numeric_parameters, seed)
        scored = _score(model, X, y, train, validation, "spline_logistic", numeric_parameters)
        rows.append(_row(fold, "numerical", "spline_logistic", representation, numeric_parameters, scored,
                         "prespecified fixed C and spline knots"))
    for family in config["interaction_matrix"]["models"]:
        parameters = (phase02_fold["family_selected"][family]["parameters"] if family == "rf_regularized"
                      else numeric_parameters)
        for representation in config["interaction_matrix"]["representations"]:
            if representation == "none" and family == "rf_regularized":
                # Reference already exists in group matrix; reuse its output with a stage label.
                base = group(family, "all", "group")
                rows.append({**base, "stage": "interaction", "representation": "none"})
                continue
            if representation == "none" and family == "spline_logistic":
                base = next(r for r in rows if r["stage"] == "numerical" and r["representation"] == "age_cost_spline")
                rows.append({**base, "stage": "interaction", "representation": "none"})
                continue
            model = make_interaction_model(family, representation, parameters, seed)
            scored = _score(model, X, y, train, validation, family, parameters)
            rows.append(_row(fold, "interaction", family, representation, parameters, scored,
                             "fixed estimator settings; fold-fitted interaction encoding"))
    return {"fold_identity": fold["identity"], "repeat": fold["repeat"], "fold": fold["fold"], "rows": rows}


def _retuned_parameters(phase02_config: dict, family: str) -> list[dict]:
    indices = [1, 2] if family == "rf_regularized" else [0, 1]
    return [phase02_config["candidates"][family]["configurations"][i] for i in indices]


def _select(config: dict, rows: list[dict]) -> dict:
    best_ap = max(r["inner_ap"] for r in rows)
    eligible = [r for r in rows if best_ap - r["inner_ap"] <= config["practical_criteria"]["ap_difference"]]
    best_brier = min(r["inner_brier"] for r in eligible)
    eligible = [r for r in eligible if r["inner_brier"] - best_brier <= config["practical_criteria"]["brier_difference"]]
    return min(eligible, key=lambda r: (len(columns_for(config, r["representation"])),
                                        config["retuned_matrix"]["models"].index(r["family"]),
                                        r["parameter_index"]))


def run_retuned_fold(config: dict, phase02_config: dict, X: pd.DataFrame, y: np.ndarray, fold: dict) -> dict:
    seed = config["seeds"]["estimator"]
    inner_rows = []
    for family in config["retuned_matrix"]["models"]:
        for representation in config["retuned_matrix"]["representations"]:
            columns = columns_for(config, representation)
            for parameter_index, parameters in enumerate(_retuned_parameters(phase02_config, family)):
                ap, brier, train_ap = [], [], []
                for inner in fold["inner"]:
                    model = make_group_model(family, parameters, columns, seed)
                    scored = _score(model, X[columns], y, inner["train"], inner["validation"], family, parameters)
                    ap.append(scored["metrics"]["average_precision"])
                    brier.append(scored["metrics"]["brier_score"])
                    train_ap.append(scored["train_ap"])
                inner_rows.append({"family": family, "representation": representation,
                                   "parameter_index": parameter_index, "parameters": parameters,
                                   "inner_ap": float(np.mean(ap)), "inner_ap_sd": float(np.std(ap, ddof=1)),
                                   "inner_brier": float(np.mean(brier)), "inner_train_ap": float(np.mean(train_ap))})
    candidate_rows = []
    for family in config["retuned_matrix"]["models"]:
        for representation in config["retuned_matrix"]["representations"]:
            subset = [r for r in inner_rows if r["family"] == family and r["representation"] == representation]
            selected = _select(config, subset)
            parameters = selected["parameters"]
            columns = columns_for(config, representation)
            model = make_group_model(family, parameters, columns, seed)
            scored = _score(model, X[columns], y, fold["train"], fold["validation"], family, parameters)
            candidate_rows.append({**_row(fold, "retuned_candidate", family, representation, parameters, scored,
                                           "representation-specific inner CV"), "inner_selection": selected})
    complete_selection = _select(config, [row["inner_selection"] for row in candidate_rows])
    complete_row = next(r for r in candidate_rows if r["family"] == complete_selection["family"]
                        and r["representation"] == complete_selection["representation"])
    if complete_row["parameters"] != complete_selection["parameters"]:
        raise ValueError("Complete selection and candidate refit disagree")
    return {"fold_identity": fold["identity"], "repeat": fold["repeat"], "fold": fold["fold"],
            "inner_results": inner_rows, "candidate_rows": candidate_rows,
            "complete_selection": complete_selection,
            "complete_metrics": complete_row["metrics"], "complete_predictions": complete_row["predictions"]}


def validate_outputs(config: dict, registry: dict, fixed: list[dict], retuned: list[dict]) -> None:
    if [f["fold_identity"] for f in fixed] != [f["identity"] for f in registry["outer"]]:
        raise ValueError("Fixed experiments use incompatible folds")
    if [f["fold_identity"] for f in retuned] != [f["identity"] for f in registry["outer"]]:
        raise ValueError("Retuned experiments use incompatible folds")
    for fold, a, b in zip(registry["outer"], fixed, retuned):
        expected = set(fold["validation"])
        if any({i for i, _ in row["predictions"]} != expected for row in a["rows"]):
            raise ValueError("Fixed OOF coverage mismatch")
        if any({i for i, _ in row["predictions"]} != expected for row in b["candidate_rows"]):
            raise ValueError("Retuned OOF coverage mismatch")
        if {i for i, _ in b["complete_predictions"]} != expected:
            raise ValueError("Complete OOF coverage mismatch")
