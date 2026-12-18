from pathlib import Path
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

from backend.data_access import ResearchDataAccess
from backend.main import app


def test_health_and_analytics_endpoints():
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    status = client.get("/api/analytics/status")
    assert status.status_code == 200
    status_data = status.json()
    assert status_data["dataset_connected"] is True
    assert status_data["findings_available"] is True
    assert status_data["validated_model_available"] is False

    overview = client.get("/api/analytics/overview")
    assert overview.status_code == 200
    ov_data = overview.json()
    assert len(ov_data["distributions"]) == 7
    assert "gender_relationship" in ov_data["interactions"]
    assert "cgpa_friend_circle" in ov_data["interactions"]
    assert ov_data["dataset_overview"]["train_rows"] == 3571

    findings = client.get("/api/analytics/findings")
    assert findings.status_code == 200
    f_data = findings.json()
    assert len(f_data["key_findings"]) >= 4
    assert len(f_data["adjusted_odds_ratios"]) >= 10
    assert len(f_data["interaction_lrt"]) == 6
    assert len(f_data["clusters"]) == 3


def test_demo_profiles_and_probabilistic_screening():
    client = TestClient(app)

    profiles = client.get("/api/demo/profiles")
    assert profiles.status_code == 200
    items = profiles.json()["profiles"]
    assert len(items) == 3
    assert all(p["fictional"] is True for p in items)

    # Preset 1: Raka -> Gray Zone (20% - 35%)
    inf = client.post("/api/demo/inference", json={"profile_id": "raka_gray_zone"})
    assert inf.status_code == 200
    inf_data = inf.json()
    assert inf_data["status"] == "probabilistic_screening"
    assert inf_data["inference_enabled"] is True
    assert inf_data["clinical_diagnosis"] is False
    pred = inf_data["prediction"]
    assert pred is not None
    assert pred["risk_band_key"] == "gray_zone"
    assert 20.0 <= pred["probability_percent"] < 35.0

    # Preset 2: Amira -> Lower Relative Risk + In a Relationship subgroup warning
    inf_low = client.post("/api/demo/inference", json={"profile_id": "amira_lower_rel"})
    assert inf_low.status_code == 200
    pred_low = inf_low.json()["prediction"]
    assert pred_low["risk_band_key"] == "lower"
    assert pred_low["subgroup_warning"] is not None

    # Custom 10-feature input directly
    custom_res = client.post(
        "/api/demo/inference",
        json={
            "features": {
                "Gender": "Female",
                "Age": 22,
                "Family_background": "Lower Middle class",
                "Relationship_status": "Single",
                "Marital_status": "Unmarried",
                "Living_style": "Bachelor",
                "Current_semester": 5,
                "CGPA": 2.85,
                "friend_circle": "No",
                "Cost_without_study": 14500,
            }
        },
    )
    assert custom_res.status_code == 200
    assert custom_res.json()["prediction"]["risk_band_key"] == "elevated"

    missing = client.post("/api/demo/inference", json={"profile_id": "nonexistent_student"})
    assert missing.status_code == 404


def test_model_metadata_and_observatory_experiments():
    client = TestClient(app)

    meta = client.get("/api/models/metadata")
    assert meta.status_code == 200
    m_data = meta.json()
    assert m_data["validated"] is False
    assert m_data["inference_enabled"] is True
    assert m_data["screening_mode"] == "probabilistic_3_zone"
    assert m_data["frozen_threshold"] == 0.29
    assert m_data["metrics"]["holdout_roc_auc"] < 0.90
    assert len(m_data["risk_bands"]["holdout"]) == 3

    exp = client.get("/api/models/experiments")
    assert exp.status_code == 200
    e_data = exp.json()
    repeated_names = [row["model"] for row in e_data["repeated_cv"]]
    assert "dummy_prior" not in repeated_names
    assert len(repeated_names) == 8
    assert len(e_data["experiments"]) == 5
    assert len(e_data["permutation_importance"]) == 10
    assert len(e_data["treeshap_importance"]) == 10
    assert len(e_data["eda_bridged_experiments"]["paired_significance"]) == 4
    assert len(e_data["cv_overfitting_audit"]["train_val_gaps"]) == 9
    assert len(e_data["learning_curves"]) == 24
    assert e_data["overfit_root_cause"]["encoded_feature_count"] == 19


def test_research_data_access_fallback_when_exports_missing(tmp_path: Path):
    adapter = ResearchDataAccess(
        eda_path=tmp_path / "missing_eda.json",
        observatory_path=tmp_path / "missing_obs.json",
    )
    status = adapter.research_status()
    assert status.source == "mock_demo"
    assert status.dataset_connected is False
    assert status.validated_model_available is False

    meta = adapter.model_metadata()
    assert meta.status == "not_available"
    assert meta.inference_enabled is False

    exp = adapter.experiments()
    assert exp.experiments == []


def test_living_cost_currency_conversion_to_bdt():
    client = TestClient(app)

    cur_res = client.get("/api/demo/currencies")
    assert cur_res.status_code == 200
    codes = {c["code"] for c in cur_res.json()["currencies"]}
    assert {"BDT", "IDR", "USD"}.issubset(codes)

    base_feats = {
        "Gender": "Male",
        "Age": 22,
        "Family_background": "Middle class",
        "Relationship_status": "Single",
        "Marital_status": "Unmarried",
        "Living_style": "Family",
        "Current_semester": 5,
        "CGPA": 3.45,
        "friend_circle": "Yes",
    }

    # 1,500,000 IDR * 0.0073 = 10,950.00 BDT -> must produce exact same probability as 10,950 BDT.
    bdt_res = client.post(
        "/api/demo/inference",
        json={"features": dict(base_feats, Cost_currency="BDT", Cost_without_study=10950)},
    )
    idr_res = client.post(
        "/api/demo/inference",
        json={"features": dict(base_feats, Cost_currency="IDR", Cost_without_study=1500000)},
    )
    assert bdt_res.status_code == 200 and idr_res.status_code == 200
    pred_bdt = bdt_res.json()["prediction"]
    pred_idr = idr_res.json()["prediction"]
    assert pred_idr["living_cost_currency"] == "IDR"
    assert pred_idr["living_cost_input"] == 1500000.0
    assert pred_idr["living_cost_bdt"] == 10950.0
    assert pred_idr["probability"] == pred_bdt["probability"]

    # High living costs (> 100,000 BDT after conversion, e.g., 20,000,000 IDR) must succeed without an upper cap.
    high_idr_res = client.post(
        "/api/demo/inference",
        json={"features": dict(base_feats, Cost_currency="IDR", Cost_without_study=20000000)},
    )
    assert high_idr_res.status_code == 200
    assert high_idr_res.json()["prediction"]["living_cost_bdt"] == 146000.0

    # Negative living costs must still fail Pydantic validation with HTTP 422.
    neg_res = client.post(
        "/api/demo/inference",
        json={"features": dict(base_feats, Cost_currency="USD", Cost_without_study=-1)},
    )
    assert neg_res.status_code == 422


def test_threshold_bands_and_boundary_cases():
    sample_feats = {
        "Gender": "Male",
        "Age": 22,
        "Family_background": "Middle class",
        "Relationship_status": "Single",
        "Marital_status": "Unmarried",
        "Living_style": "Family",
        "Current_semester": 5,
        "CGPA": 3.45,
        "friend_circle": "Yes",
        "Cost_without_study": 9500,
    }

    class BoundaryModel:
        def __init__(self, prob: float) -> None:
            self.prob = prob

        def predict_proba(self, _df):
            return np.array([[1.0 - self.prob, self.prob]])

    rda = ResearchDataAccess()
    expected_cases = [
        (0.199999, "lower"),
        (0.200000, "gray_zone"),
        (0.200001, "gray_zone"),
        (0.349999, "gray_zone"),
        (0.350000, "elevated"),
        (0.350001, "elevated"),
    ]
    for prob_in, exp_band in expected_cases:
        with patch.object(rda, "_load_model", return_value=BoundaryModel(prob_in)):
            pred = rda.predict_screening(sample_feats)
            assert pred is not None
            assert pred["risk_band_key"] == exp_band


def test_scenario_comparison_baseline_parity():
    client = TestClient(app)
    base_feats = {
        "Gender": "Male",
        "Age": 22,
        "Family_background": "Middle class",
        "Relationship_status": "Single",
        "Marital_status": "Unmarried",
        "Living_style": "Family",
        "Current_semester": 5,
        "CGPA": 3.45,
        "friend_circle": "Yes",
        "Cost_currency": "IDR",
        "Cost_without_study": 1300000,
    }
    mod_feats = dict(base_feats, CGPA=2.90, friend_circle="No")
    pred_a = client.post("/api/demo/inference", json={"profile_id": "scenario_a", "features": base_feats}).json()["prediction"]
    pred_b = client.post("/api/demo/inference", json={"profile_id": "scenario_b", "features": mod_feats}).json()["prediction"]
    assert pred_a["probability_percent"] == 31.0 and pred_a["risk_band_key"] == "gray_zone"
    assert pred_b["probability_percent"] == 49.4 and pred_b["risk_band_key"] == "elevated"
    assert round(pred_b["probability_percent"] - pred_a["probability_percent"], 1) == 18.4
