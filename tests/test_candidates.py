from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import numpy as np

from src.research.candidates import load_frozen_plan, make_estimator, run_outer_fold, validate_evaluation
from src.research.splits import build_registry


ROOT = Path(__file__).resolve().parents[1]


def test_phase02_plan_is_frozen_and_excludes_holdout():
    config, lock, X, y, registry = load_frozen_plan(ROOT)
    assert hashlib.sha256((ROOT / "configs/history/candidates.json").read_bytes()).hexdigest() == lock["config_sha256"]
    assert len(X) == 3571 and int(y.sum()) == 961
    assert X.columns.tolist() == config["predictors"]
    assert not set(config["excluded"]) & set(X.columns)
    assert registry["identity"] == lock["split_registry_identity"]
    assert config["cv"]["outer"] == 5 and config["cv"]["inner"] == 3
    assert config["candidates"]["historical_rf_reference"]["selection_eligible"] is False


def test_model_specific_preprocessing_and_native_probabilities():
    config, _, X, y, _ = load_frozen_plan(ROOT)
    for family in config["candidates"]:
        parameters = config["candidates"][family]["configurations"][0]
        model = make_estimator(family, parameters, config["seeds"]["estimator"])
        model.fit(X.iloc[:500], y[:500])
        p = model.predict_proba(X.iloc[500:505])[:, 1]
        assert p.shape == (5,) and np.isfinite(p).all()
        assert ((0 <= p) & (p <= 1)).all()


def test_outer_validation_labels_cannot_select_candidate():
    config, _, X, y, _ = load_frozen_plan(ROOT)
    ids = np.r_[np.flatnonzero(y == 0)[:70], np.flatnonzero(y == 1)[:50]]
    X, y = X.iloc[ids].reset_index(drop=True), y[ids]
    registry = build_registry(y, 2, 2, 43, 42)
    small = copy.deepcopy(config)
    small["candidates"] = {name: small["candidates"][name] for name in ("dummy", "logistic")}
    small["candidates"]["logistic"]["configurations"] = [{"C": 1.0}]
    small["selection"]["eligible_candidates"] = ["dummy", "logistic"]
    first = run_outer_fold(small, X, y, registry["outer"][0])
    changed = y.copy()
    changed[registry["outer"][0]["validation"]] = 1 - changed[registry["outer"][0]["validation"]]
    second = run_outer_fold(small, X, changed, registry["outer"][0])
    stable = lambda rows: [{k: v for k, v in row.items() if k != "inner_fit_seconds"} for row in rows]
    assert stable(first["inner_results"]) == stable(second["inner_results"])
    assert stable([first["complete_selection"]]) == stable([second["complete_selection"]])
    assert first["fold_identity"] == registry["outer"][0]["identity"]
