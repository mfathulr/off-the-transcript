import copy
import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.data_access import ResearchDataAccess
from backend.main import app


def test_health_and_canonical_observatory_endpoints():
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["research_status"] == "canonical_aggregate_only"

    status = client.get("/api/research/status")
    assert status.status_code == 200
    s_data = status.json()
    assert s_data["dataset_connected"] is True
    assert s_data["findings_available"] is True
    assert s_data["validated_model_available"] is False
    assert s_data["external_validation_performed"] is False

    obs_res = client.get("/api/research/observatory")
    assert obs_res.status_code == 200
    payload = obs_res.json()
    assert payload["provenance"]["holdout_evaluated_in_v2"] is False
    obs = payload["observatory"]
    assert obs["research_scope"]["development_n"] == 3571
    assert obs["research_scope"]["development_positive_n"] == 961
    assert obs["final_research_model"]["evaluated_on_historical_holdout"] is False
    assert obs["subgroup_limitations"]["relationship_dependency"]["sensitivity_numerator"] == 0
    assert obs["subgroup_limitations"]["relationship_dependency"]["sensitivity_denominator"] == 134


def test_model_metadata_presents_complete_procedure_and_historical_separately():
    client = TestClient(app)

    meta = client.get("/api/models/metadata")
    assert meta.status_code == 200
    m_data = meta.json()
    assert m_data["validated"] is False
    assert m_data["external_validation_performed"] is False
    assert m_data["inference_enabled"] is True
    assert m_data["screening_mode"] == "hypothetical_behavior_explorer"

    metrics = m_data["metrics"]
    assert round(metrics["complete_cv_average_precision"], 3) == 0.503
    assert round(metrics["complete_cv_roc_auc"], 3) == 0.744
    assert round(metrics["complete_cv_brier_score"], 4) == 0.1679
    assert round(metrics["complete_cv_brier_skill_score"], 3) == 0.146
    assert round(metrics["complete_cv_log_loss"], 4) == 0.5012

    assert m_data["historical_v1_holdout"]["n"] == 893
    assert m_data["historical_v1_holdout"]["average_precision"] == 0.4795


def test_synthetic_behavior_examples_and_arbitrary_inference_disabled():
    client = TestClient(app)

    profiles = client.get("/api/demo/profiles")
    assert profiles.status_code == 200
    items = profiles.json()["profiles"]
    assert len(items) == 4
    assert all(p["fictional"] is True and p["synthetic"] is True for p in items)

    res = client.post("/api/demo/behavior", json={"profile_id": "amira_in_relationship"})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "synthetic_model_behavior"
    assert data["personalized_screening_enabled"] is False
    assert data["clinical_diagnosis"] is False
    assert data["prediction"]["descriptive_range_key"] == "lower"
    assert "134" in data["prediction"]["subgroup_warning"]

    # Custom hypothetical 10-feature scenario via canonical model artifact
    custom = client.post(
        "/api/demo/behavior",
        json={
            "features": {
                "Gender": "Female",
                "Age": 22,
                "Family_background": "Lower Middle class",
                "Relationship_status": "Single",
                "Marital_status": "Unmarried",
                "Living_style": "Bachelor",
                "Current_semester": 5,
                "CGPA": 2.75,
                "friend_circle": "No",
                "Cost_without_study": 15000,
            }
        },
    )
    assert custom.status_code == 200
    c_data = custom.json()
    assert c_data["status"] == "hypothetical_model_behavior"
    assert c_data["personalized_screening_enabled"] is False
    assert c_data["clinical_diagnosis"] is False
    assert c_data["prediction"]["descriptive_range_key"] == "elevated"
    assert 0.0 <= c_data["prediction"]["probability"] <= 1.0

    missing = client.post("/api/demo/behavior", json={"profile_id": "nonexistent_student"})
    assert missing.status_code == 404


def test_missing_or_incompatible_research_artifacts_handled_cleanly(tmp_path: Path):
    # Missing files
    missing_access = ResearchDataAccess(
        observatory_path=tmp_path / "missing_obs.json",
        manifest_path=tmp_path / "missing_manifest.json",
    )
    status = missing_access.research_status()
    assert status.status == "artifact_unavailable"
    assert status.dataset_connected is False

    # Checksum mismatch / row-level contamination
    root = Path(__file__).resolve().parents[1]
    obs = json.loads((root / "data/research/observatory.json").read_text(encoding="utf-8"))
    manifest = json.loads((root / "data/research/manifest.json").read_text(encoding="utf-8"))
    bad_obs = copy.deepcopy(obs)
    bad_obs["row_id"] = [1, 2, 3]
    obs_path = tmp_path / "observatory.json"
    man_path = tmp_path / "manifest.json"
    obs_path.write_text(json.dumps(bad_obs), encoding="utf-8")
    man_path.write_text(json.dumps(manifest), encoding="utf-8")

    tampered_access = ResearchDataAccess(observatory_path=obs_path, manifest_path=man_path)
    tampered_status = tampered_access.research_status()
    assert tampered_status.dataset_connected is False
    assert tampered_status.status == "artifact_unavailable"
