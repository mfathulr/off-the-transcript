from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold

from src.research.legacy_methods import (
    StudentFeatureEngineer,
    build_mixed_clustering_matrix,
    classify_risk_band,
    compute_gower_distance_matrix,
    compute_learning_curve_table,
    evaluate_clustering_methods,
    evaluate_kmeans_range,
    evaluate_train_val_gap,
    load_eda_handoff,
    load_frozen_training_artifacts,
    load_prepared_data,
    make_model_pipeline,
    subgroup_metrics,
    summarize_probability_bands,
    threshold_candidates,
    threshold_metrics,
    two_way_subgroup_metrics,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_load_prepared_data_contract_and_no_leakage():
    prepared = load_prepared_data(PROJECT_ROOT)
    assert len(prepared.X_train) == 3571
    assert len(prepared.X_test) == 893
    assert set(prepared.y_train.unique()) == {0, 1}
    assert set(prepared.y_test.unique()) == {0, 1}
    for forbidden in ("Health_condition", "Home_division", "Depression"):
        assert forbidden not in prepared.X_train.columns
        assert forbidden not in prepared.X_test.columns


def test_load_eda_handoff_verifies_checksum():
    import hashlib
    import json

    obs_path = PROJECT_ROOT / "data/research/observatory.json"
    man_path = PROJECT_ROOT / "data/research/manifest.json"
    manifest = json.loads(man_path.read_text(encoding="utf-8"))
    assert hashlib.sha256(obs_path.read_bytes()).hexdigest() == manifest["export_sha256"]
    observatory = json.loads(obs_path.read_text(encoding="utf-8"))
    assert observatory["data_quality"]["development_rows"] == 3571
    assert "historical_eda" in observatory["sources"]


def test_student_feature_engineer_transforms_and_feature_names():
    sample = pd.DataFrame(
        {
            "Gender": ["Female", "Male"],
            "Age": [21, 24],
            "Family_background": ["Middle class", "Rich class"],
            "Relationship_status": ["Single", "In a Relationship"],
            "Marital_status": ["Unmarried", "Married"],
            "Living_style": ["Bachelor", "Family"],
            "Current_semester": [0, 8],
            "CGPA": [3.2, 3.8],
            "friend_circle": ["No", "Yes"],
            "Cost_without_study": [0, 12000],
        }
    )
    engineer = StudentFeatureEngineer(
        add_age_squared=True,
        add_log_cost=True,
        add_boundary_flags=True,
        add_eda_interactions=True,
        drop_marital_status=True,
    )
    transformed = engineer.fit_transform(sample)
    expected_cols = list(engineer.get_feature_names_out(sample.columns))
    assert list(transformed.columns) == expected_cols
    assert "Marital_status" not in transformed.columns
    assert transformed["semester_outside_1_12"].tolist() == [1, 0]
    assert transformed["zero_cost"].tolist() == [1, 0]
    assert transformed["Gender_x_Relationship_status"].tolist() == [
        "Female__Single",
        "Male__In a Relationship",
    ]
    assert transformed["CGPA_x_friend_circle"].tolist() == [0.0, 3.8]

    bad = sample.copy()
    bad.loc[0, "Cost_without_study"] = -10
    with pytest.raises(ValueError, match="nonnegative"):
        StudentFeatureEngineer(add_log_cost=True).fit_transform(bad)


def test_pipeline_train_val_gap_and_learning_curve():
    prepared = load_prepared_data(PROJECT_ROOT)
    X_sub = prepared.X_train.iloc[:300].copy()
    y_sub = prepared.y_train.iloc[:300].copy()
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    pipe = make_model_pipeline(
        LogisticRegression(max_iter=1000, random_state=42),
        {"add_eda_interactions": True},
    )

    gap_df = evaluate_train_val_gap("logreg_sub", pipe, X_sub, y_sub, cv, cv_label="3-fold", n_jobs=1)
    assert gap_df.loc[0, "splits"] == 3
    assert 0.0 <= gap_df.loc[0, "val_pr_auc"] <= 1.0

    lc_df = compute_learning_curve_table(
        "logreg_sub",
        pipe,
        X_sub,
        y_sub,
        cv,
        train_sizes=(0.4, 0.7, 1.0),
        n_jobs=1,
    )
    assert len(lc_df) == 3
    assert lc_df["train_samples"].is_monotonic_increasing


def test_threshold_and_subgroup_audits():
    frame = pd.DataFrame(
        {
            "Gender": ["Female"] * 35 + ["Male"] * 35,
            "Relationship_status": ["Single"] * 40 + ["In a Relationship"] * 30,
        }
    )
    rng = np.random.default_rng(42)
    y_true = np.array(([0, 1] * 35))
    prob = np.clip(0.2 + 0.5 * y_true + rng.normal(0, 0.1, size=70), 0.01, 0.99)

    t_table = threshold_metrics(y_true, prob, thresholds=[0.25, 0.5, 0.75])
    assert len(t_table) == 3
    cands = threshold_candidates(t_table, recall_floor=0.7)
    assert "max_balanced_accuracy" in cands["selection_rule"].tolist()

    one_way = subgroup_metrics(frame, y_true, prob, "Gender", threshold=0.5, minimum_group_size=20)
    assert set(one_way["group"]) == {"Female", "Male"}

    two_way = two_way_subgroup_metrics(
        frame, y_true, prob, "Gender", "Relationship_status", threshold=0.5, minimum_group_size=15
    )
    assert not two_way.empty
    assert "positive_n" in two_way.columns


def test_mixed_clustering_matrix_and_kmeans_range():
    prepared = load_prepared_data(PROJECT_ROOT)
    X_sub = prepared.X_train.iloc[:200].copy()
    num_cols = ["Age", "Current_semester", "CGPA", "Cost_without_study"]
    cat_cols = [
        "Gender",
        "Family_background",
        "Relationship_status",
        "Marital_status",
        "Living_style",
        "friend_circle",
    ]
    matrix, names = build_mixed_clustering_matrix(X_sub, num_cols, cat_cols, log_cost=True)
    assert matrix.shape[0] == 200
    assert matrix.shape[1] == len(names)
    assert np.isfinite(matrix).all()

    diag = evaluate_kmeans_range(matrix, k_values=[2, 3], n_bootstrap=3, random_state=42)
    assert diag["k"].tolist() == [2, 3]
    assert diag["silhouette_score"].between(-1.0, 1.0).all()

    gower = compute_gower_distance_matrix(X_sub, num_cols, cat_cols, log_cost=True)
    assert gower.shape == (200, 200)
    assert np.all((gower >= 0.0) & (gower <= 1.0 + 1e-6))

    y_sub = prepared.y_train.iloc[:200].copy()
    comp = evaluate_clustering_methods(X_sub, matrix, y_sub, k=3, numeric_features=num_cols, categorical_features=cat_cols, random_state=42)
    assert len(comp) == 9
    assert {"KMeans (k=3)", "Agglomerative Ward (k=3)", "Agglomerative Gower Avg (k=3)", "HDBSCAN (min_size=20)"} <= set(comp["method"])


def test_load_frozen_training_artifacts_matches_contract():
    import joblib

    prepared = load_prepared_data(PROJECT_ROOT)
    model_path = PROJECT_ROOT / "models" / "research_pipeline.joblib"
    assert model_path.exists()
    model = joblib.load(model_path)
    probs = model.predict_proba(prepared.X_train.iloc[:10])[:, 1]
    assert probs.shape == (10,)
    assert np.all((probs >= 0.0) & (probs <= 1.0))

    assert classify_risk_band(0.10)["band_key"] == "lower"
    assert classify_risk_band(0.28)["band_key"] == "gray_zone"
    assert classify_risk_band(0.55)["band_key"] == "elevated"

    train_probs = model.predict_proba(prepared.X_train)[:, 1]
    bands_df = summarize_probability_bands(prepared.y_train, train_probs)
    assert bands_df["n"].sum() == len(prepared.y_train)
    assert bands_df["observed_yes_percent"].is_monotonic_increasing
