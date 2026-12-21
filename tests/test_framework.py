from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.research.legacy_methods import load_prepared_data
from src.research.integrity import load_run_model, save_run, validate_run
from src.research.config import digest, load_config
from src.research.metrics import bootstrap_interval, fold_distribution, paired_fold_difference, probability_metrics, subgroup_table
from src.research.quality import audit_data
from src.research.baseline import (choose_calibration, fit_locked, make_candidate, run_fixed_ablation,
                           run_nested, select_candidate, select_decision_policy,
                           validate_fixed_ablation)
from sklearn.linear_model import LogisticRegression
from src.research.splits import assert_matching_folds, build_registry, verify_registry


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def prepared():
    return load_prepared_data(ROOT)


@pytest.fixture(scope="module")
def smoke_config():
    return load_config(ROOT, smoke=True)


def small_data(prepared):
    ids = np.r_[np.flatnonzero(prepared.y_train.to_numpy() == 0)[:70],
                np.flatnonzero(prepared.y_train.to_numpy() == 1)[:50]]
    return prepared.X_train.iloc[ids].reset_index(drop=True), prepared.y_train.iloc[ids].reset_index(drop=True)


def test_data_quality_and_config_contract(prepared, smoke_config):
    report = audit_data(prepared.train, prepared.test, smoke_config["predictors"])
    assert report["exact_full_row_duplicates"] == 0
    assert report["approved_profile_duplicate_excess"] == 11
    assert report["conflicting_label_profiles"] == 4
    assert report["cross_partition_profile_overlap"] == 4
    assert report["male_in_relationship"]["positive_n"] == 0
    assert "Health_condition" not in smoke_config["predictors"]
    bad = prepared.train.copy()
    bad.loc[0, "Age"] = np.nan
    with pytest.raises(ValueError, match="Missing values"):
        audit_data(bad, prepared.test, smoke_config["predictors"])


def test_split_registry_deterministic_and_independent(prepared, smoke_config):
    _, y = small_data(prepared)
    args = (y, 2, 2, 43, 42)
    registry = build_registry(*args)
    assert registry == build_registry(*args)
    verify_registry(registry, y)
    assert sorted(i for fold in registry["outer"] for i in fold["validation"]) == list(range(len(y)))
    for fold in registry["outer"]:
        assert not set(fold["train"]) & set(fold["validation"])
        assert all(set(inner["train"] + inner["validation"]) == set(fold["train"]) for inner in fold["inner"])
    corrupted = copy.deepcopy(registry)
    corrupted["outer"][0]["validation"][0] = corrupted["outer"][0]["train"][0]
    with pytest.raises(ValueError):
        verify_registry(corrupted, y)


def test_pipeline_preprocessing_and_outer_label_isolation(prepared, smoke_config):
    X, y = small_data(prepared)
    registry = build_registry(y, 2, 2, 43, 42)
    outer = registry["outer"][0]
    train = outer["train"]
    model = make_candidate(smoke_config, "logistic", "original", {"C": 1.0, "class_weight": None})
    model.fit(X.iloc[train], y.iloc[train])
    scaler = model.named_steps["pipeline"].named_steps["preprocessing"].named_transformers_["numeric"]
    assert np.isclose(scaler.mean_[0], X.iloc[train]["Age"].mean())
    changed_y = y.copy()
    changed_y.iloc[outer["validation"]] = 1 - changed_y.iloc[outer["validation"]]
    a, _ = select_candidate(smoke_config, X, y, outer["inner"])
    b, _ = select_candidate(smoke_config, X, changed_y, outer["inner"])
    assert a == b


def test_nested_coverage_reproducibility_and_calibration(prepared, smoke_config):
    X, y = small_data(prepared)
    registry = build_registry(y, 2, 2, 43, 42)
    first = run_nested(smoke_config, X, y, registry)
    second = run_nested(smoke_config, X, y, registry)
    assert digest(first) == digest(second)
    assert first["evaluation_kind"] == "smoke_non_final"
    assert sorted(p["row_id"] for p in first["predictions"]) == list(range(len(y)))
    assert len(first["complete_procedure_folds"]) == 2
    assert len(first["candidate_benchmarks"]) == 6
    for fold in first["complete_procedure_folds"]:
        assert fold["calibration"] in smoke_config["calibration_options"]
        assert fold["policy"]["objective"] == "descriptive_only"
        assert all(not set(part["fit_ids"]) & set(part["validation_ids"]) for part in fold["crossfit_selections"])


def test_fair_ablation_and_paired_identity(smoke_config):
    a = {"family": "rf_regularized", "parameters": {"max_depth": 4}, "seed": 42,
         "split_identity": "same", "scoring": "average_precision", "feature_name": "original"}
    b = {**a, "feature_name": "drop_relationship"}
    validate_fixed_ablation(smoke_config, a, b)
    with pytest.raises(ValueError, match="parameters"):
        validate_fixed_ablation(smoke_config, a, {**b, "parameters": {"max_depth": 8}})
    with pytest.raises(ValueError, match="Incompatible"):
        assert_matching_folds(["a"], ["b"])
    left = [{"fold_identity": "a", "ap": 0.5}, {"fold_identity": "b", "ap": 0.6}]
    right = [{"fold_identity": "a", "ap": 0.4}, {"fold_identity": "b", "ap": 0.5}]
    assert paired_fold_difference(left, right, "ap", 2)["mean_difference"] == pytest.approx(0.1)
    assert fold_distribution([{"metrics": {"ap": 0.5}}, {"metrics": {"ap": 0.6}}], "ap")["mean"] == pytest.approx(0.55)
    with pytest.raises(ValueError, match="Incompatible"):
        paired_fold_difference(left, right[::-1], "ap", 2)


def test_fixed_ablation_uses_same_estimator_and_folds(prepared, smoke_config):
    X, y = small_data(prepared)
    registry = build_registry(y, 2, 2, 43, 42)
    rows = run_fixed_ablation(smoke_config, LogisticRegression(C=1.0, random_state=42),
                              "logistic", ("original", "eda_bridged"), X, y, registry["outer"])
    assert len(rows) == 4
    assert rows[0]["parameters"] == rows[1]["parameters"]
    assert rows[0]["split_identity"] == rows[1]["split_identity"]
    assert rows[2]["split_identity"] == rows[3]["split_identity"]
    for recipe in smoke_config["fixed_ablation_recipes"].values():
        assert recipe["feature_configurations"] == ["original", "eda_bridged"]


def test_calibration_and_policy_selection_use_supplied_development_predictions(smoke_config):
    y = np.array([0, 1] * 20)
    p = np.linspace(0.05, 0.95, len(y))
    config = copy.deepcopy(smoke_config)
    config["calibration_options"] = ["uncalibrated", "sigmoid", "isotonic"]
    config["selection_rules"]["isotonic_min_positive"] = 5
    method, mapping, scores, held = choose_calibration(config, p, y, 123)
    assert method in config["calibration_options"]
    assert len(scores) == 3 and np.isfinite(held).all()
    assert len(held) == len(y)


def test_undefined_subgroup_and_probability_metrics():
    X = pd.DataFrame({"group": ["zero"] * 10 + ["both"] * 10})
    y = np.array([0] * 10 + [0, 1] * 5)
    p = np.linspace(0.1, 0.8, len(y))
    rows = subgroup_table(X, y, p, "group", minimum_n=2, minimum_events=2)
    zero = next(row for row in rows if row["group"] == "zero")
    assert zero["sensitivity"] is None and zero["sensitivity_ci_95"] is None
    assert zero["roc_auc"] is None and zero["insufficient_data"]
    overall = probability_metrics(y, p)
    assert overall["brier_skill_score"] is not None
    external_reference = probability_metrics(y, p, reference_prevalence=0.3)
    assert external_reference["reference_prevalence"] == 0.3
    assert len(bootstrap_interval(y, p, "brier_score", draws=20)["ci_95"]) == 2
    policy_config = {"decision_policy": {"objective": "max_balanced_accuracy", "clinical_operating_point": False}}
    policy = select_decision_policy(policy_config, y, p)
    assert 0.1 <= policy["threshold"] <= 0.9
    assert not policy["clinical_operating_point"]


def test_artifact_integrity_and_compatibility(prepared, smoke_config, tmp_path):
    X, y = small_data(prepared)
    registry = build_registry(y, 2, 2, 43, 42)
    evaluation = run_nested(smoke_config, X, y, registry)
    locked = fit_locked(smoke_config, X, y)
    directory = save_run(tmp_path, "small_smoke", smoke_config, registry, evaluation, locked)
    assert validate_run(directory)["split_registry_identity"] == registry["identity"]
    assert load_run_model(directory)["model"] is not None
    with pytest.raises(FileExistsError):
        save_run(tmp_path, "small_smoke", smoke_config, registry, evaluation, locked)
    incompatible = copy.deepcopy(smoke_config)
    incompatible["experiment_version"] = "wrong"
    with pytest.raises(ValueError, match="configuration mismatch"):
        validate_run(directory, incompatible)
    (directory / "evaluation.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="Corrupted"):
        validate_run(directory)
