from pathlib import Path

import numpy as np
import pandas as pd
import joblib
import hashlib
import json

from src.research.calibration import (ProbabilityPipeline, apply_calibrator, calibration_cv,
                                    crossfit_probability, load_plan, run_outer_fold)
from src.research.calibration_reports import _repeat_predictions, _subgroups


ROOT = Path(__file__).resolve().parents[1]


def test_phase04_frozen_registry_and_holdout_scope():
    config, lock, X, y, registry, _ = load_plan(ROOT)
    assert registry["identity"] == lock["split_registry_identity"]
    assert len(registry["outer"]) == 15
    assert len(X) == 3571 and len(X.columns) == 10
    assert not ({"Health_condition", "Home_division"} & set(X.columns))
    for repeat in range(3):
        ids = [i for f in registry["outer"] if f["repeat"] == repeat for i in f["validation"]]
        assert sorted(ids) == list(range(len(y)))


def test_plan_reads_only_development_csv(monkeypatch):
    original = pd.read_csv
    observed = []
    expected = (ROOT / "data/processed/student_depression_train.csv").resolve()

    def checked(path, *args, **kwargs):
        resolved = Path(path).resolve()
        assert resolved == expected
        observed.append(resolved)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(pd, "read_csv", checked)
    load_plan(ROOT)
    assert observed == [expected]


def test_calibration_crossfit_is_training_only():
    config, _, X, y, registry, phase02 = load_plan(ROOT)
    fold = registry["outer"][0]
    candidate = config["candidates"][-1]
    p, selections = crossfit_probability(config, phase02, candidate, X, y, fold["train"], 104)
    assert len(p) == len(fold["train"])
    assert sorted(i for s in selections for i in s["validation_ids"]) == fold["train"]
    assert all(not set(s["validation_ids"]) & set(fold["validation"]) for s in selections)
    selected, methods = calibration_cv(config, y[fold["train"]], p, 204)
    assert selected in methods and set(m["method"] for m in methods) == {"native", "sigmoid", "isotonic"}


def test_outer_validation_labels_cannot_change_selection_or_probabilities():
    config, _, X, y, registry, phase02 = load_plan(ROOT)
    config = {**config, "candidates": [config["candidates"][-1]]}
    fold = registry["outer"][0]
    original = run_outer_fold(config, phase02, X, y, fold)
    modified = y.copy()
    modified[fold["validation"]] = 1-modified[fold["validation"]]
    rerun = run_outer_fold(config, phase02, X, modified, fold)
    assert original["complete_selection"] == rerun["complete_selection"]
    left = original["candidate_results"][0]
    right = rerun["candidate_results"][0]
    assert left["selected_hyperparameter"] == right["selected_hyperparameter"]
    assert left["selected_method"] == right["selected_method"]
    for method in config["calibration"]["methods"]:
        assert left["methods"][method]["predictions"] == right["methods"][method]["predictions"]


def test_repeat_predictions_keep_repeat_identities_separate():
    folds = []
    for repeat in range(2):
        folds.append({"repeat": repeat, "validation_ids": [1, 0], "validation_y": [1, 0],
                      "complete_selection": {"family": "dummy", "method": "native"},
                      "candidate_results": [{"family": "dummy", "selected_method": "native",
                                             "methods": {"native": {"predictions": [.2+repeat*.1, .3+repeat*.1]}}}]})
    y0, p0 = _repeat_predictions(folds, 0, complete=True)
    y1, p1 = _repeat_predictions(folds, 1, complete=True)
    assert y0.tolist() == y1.tolist() == [0, 1]
    assert p0.tolist() == [.3, .2]
    assert np.allclose(p1, [.4, .3])


def test_zero_positive_intersection_is_explicitly_undefined():
    config, _, X, y, _, _ = load_plan(ROOT)
    rows = _subgroups(config, X, y, np.repeat(y.mean(), len(y)))
    item = next(r for r in rows if r["group_feature"] == "Gender_x_Relationship_status_audit"
                and r["group"] == "Male x In a Relationship")
    assert item["n"] == 214 and item["positive_n"] == 0
    assert item["average_precision"] is None and item["roc_auc"] is None
    assert item["sensitivity"] is None and item["sensitivity_ci_95"] is None


def test_probability_pipeline_native_shape():
    from sklearn.dummy import DummyClassifier
    model = DummyClassifier(strategy="prior").fit([[0], [1]], [0, 1])
    pipeline = ProbabilityPipeline(model, "native", None)
    p = pipeline.predict_proba([[2], [3]])
    assert p.shape == (2, 2) and np.allclose(p.sum(axis=1), 1)
    assert np.allclose(apply_calibrator("native", None, [.2, .8]), [.2, .8])


def test_frozen_pipeline_hash_and_prediction_compatibility():
    observatory = json.loads((ROOT / "data/research/observatory.json").read_text(encoding="utf-8"))
    canonical_path = ROOT / "models/research_pipeline.joblib"
    assert canonical_path.exists()
    assert hashlib.sha256(canonical_path.read_bytes()).hexdigest() == observatory["final_research_model"]["model_artifact_sha256"]
    model = joblib.load(canonical_path)
    _, _, X, _, _, _ = load_plan(ROOT)
    p = model.predict_proba(X.iloc[:25])
    assert p.shape == (25, 2) and np.isfinite(p).all()
    assert np.allclose(p.sum(axis=1), 1)
    assert hashlib.sha256(p.tobytes()).hexdigest() == "474a10fe6bfa5eaea82a4f70f6e86d9a42fda9320753e62f8b3b0148d6486d78"
