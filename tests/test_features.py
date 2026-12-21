from __future__ import annotations

import copy
import hashlib
from pathlib import Path

import numpy as np

from src.research.features import (InteractionEngineer, columns_for, load_plan,
                                    make_numerical_model, run_fixed_fold)
from src.research.splits import build_registry


ROOT = Path(__file__).resolve().parents[1]


def test_phase03_plan_freeze_and_phase02_inner_provenance():
    config, lock, X, y, registry, reference = load_plan(ROOT)
    assert hashlib.sha256((ROOT / "configs/history/features.json").read_bytes()).hexdigest() == lock["config_sha256"]
    assert registry["identity"] == lock["split_registry_identity"]
    assert len(X) == 3571 and int(y.sum()) == 961
    assert not set(config["excluded"]) & set(X.columns)
    assert [f["fold_identity"] for f in reference] == [f["identity"] for f in registry["outer"]]


def test_registered_feature_groups_preserve_order_and_scope():
    config, _, _, _, _, _ = load_plan(ROOT)
    assert columns_for(config, "all") == config["predictors"]
    assert columns_for(config, "drop_social") == [c for c in config["predictors"] if c not in config["feature_groups"]["social"]]
    assert columns_for(config, "social_economic") == [c for c in config["predictors"] if c in config["feature_groups"]["social"] + config["feature_groups"]["economic"]]
    assert "Relationship_status" not in columns_for(config, "drop_relationship")


def test_fold_fitted_numeric_and_interaction_transformations():
    config, _, X, y, _, _ = load_plan(ROOT)
    model = make_numerical_model("age_spline_cost_quantile", {"C": 1.0, "n_knots": 4}, 42)
    model.fit(X.iloc[:200], y[:200])
    cost_transform = model.named_steps["preprocessing"].named_transformers_["cost"]
    assert len(cost_transform.bin_edges_[0]) >= 2
    assert np.isfinite(model.predict_proba(X.iloc[200:205])).all()
    engineered = InteractionEngineer("family_cost", quantiles=4).fit(X.iloc[:200])
    expected = np.unique(np.quantile(X.iloc[:200].Cost_without_study, [0.25, 0.5, 0.75]))
    assert np.array_equal(engineered.cost_edges_, expected)
    assert "Family_background_x_cost_quantile" in engineered.transform(X.iloc[200:205])


def test_fixed_ablation_uses_same_phase02_settings_on_matching_fold():
    config, _, X, y, _, reference = load_plan(ROOT)
    ids = np.r_[np.flatnonzero(y == 0)[:70], np.flatnonzero(y == 1)[:50]]
    X, y = X.iloc[ids].reset_index(drop=True), y[ids]
    fold = build_registry(y, 2, 2, 43, 42)["outer"][0]
    prior = copy.deepcopy(reference[0])
    prior["fold_identity"] = fold["identity"]
    result = run_fixed_fold(config, X, y, fold, prior)
    rf = [r for r in result["rows"] if r["stage"] == "group" and r["family"] == "rf_regularized"]
    assert len(rf) == 9
    assert all(r["parameters"] == rf[0]["parameters"] and r["fold_identity"] == fold["identity"] for r in rf)
    assert all({i for i, _ in r["predictions"]} == set(fold["validation"]) for r in rf)
