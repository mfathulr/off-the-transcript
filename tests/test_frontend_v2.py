"""Behavioral regression tests covering Frontend V2.1 remediation (F-01 through F-10)."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]
APP_DIR = REPO_ROOT / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))


def test_v2_palette_canonical_routes_and_local_fonts():
    from frontend.config import NAV_GROUPS, PALETTE, PREDICTOR_FIELD_META, SCORE_BANDS

    assert PALETTE["canvas"] == "#F5F6F2"
    assert PALETTE["primary"] == "#214E44"
    assert SCORE_BANDS["lower_cutoff"] == 0.20
    assert SCORE_BANDS["elevated_cutoff"] == 0.35

    canonical_paths = [item["path"] for group in NAV_GROUPS for item in group["items"]]  # type: ignore[index]
    assert canonical_paths == [
        "/",
        "/screening",
        "/explore",
        "/findings",
        "/observatory",
        "/responsible-ai",
        "/methodology",
    ]
    assert len(PREDICTOR_FIELD_META) == 10

    fonts_dir = APP_DIR / "frontend" / "assets" / "fonts"
    assert (fonts_dir / "instrument-serif-latin-400-normal.woff2").exists()
    assert (fonts_dir / "dm-sans-latin-400-normal.woff2").exists()
    assert (fonts_dir / "jetbrains-mono-latin-400-normal.woff2").exists()
    assert (fonts_dir / "OFL-1.1-LICENSE.txt").exists()


def test_score_spectrum_routes_and_non_causal_overrides():
    frontend_main = importlib.import_module("frontend.main")
    from frontend.components.score_spectrum import band_pill_class
    from frontend.content.strings import NON_CAUSAL_FINDING_OVERRIDES, SCREENING_COPY

    assert band_pill_class("lower") == "v2-pill v2-pill-lower"
    assert band_pill_class("gray_zone") == "v2-pill v2-pill-gray"
    assert band_pill_class("elevated") == "v2-pill v2-pill-elevated"

    override_title = NON_CAUSAL_FINDING_OVERRIDES["cgpa_buffering"]["title"].lower()
    assert "buffer" not in override_title
    assert "associated with" in override_title
    assert "diagnosis" not in SCREENING_COPY["score_label"].lower()

    for attr in [
        "overview_route",
        "screening_route",
        "explore_route",
        "findings_route",
        "observatory_route",
        "responsible_ai_route",
        "methodology_route",
        "playground_alias_route",
        "between_the_lines_alias_route",
        "under_the_hood_alias_route",
    ]:
        assert hasattr(frontend_main, attr)


def test_findings_chart_resolution_and_missing_data_handling():
    importlib.import_module("frontend.main")
    from backend.main import app as api_app
    from frontend.charts import distribution_figure, interaction_heatmap_figure
    from frontend.pages.findings import resolve_finding_chart_payloads

    client = TestClient(api_app)
    overview_res = client.get("/api/analytics/overview").json()
    payloads = resolve_finding_chart_payloads(overview_res)

    assert payloads["relationship"] is not None and len(payloads["relationship"]["points"]) > 0
    assert payloads["gender_relationship"] is not None and len(payloads["gender_relationship"]["rows"]) > 0
    assert payloads["cgpa_friend_circle"] is not None and len(payloads["cgpa_friend_circle"]["rows"]) > 0

    assert len(distribution_figure(payloads["relationship"]).data) >= 1
    assert len(interaction_heatmap_figure(payloads["gender_relationship"]).data) >= 1
    assert len(interaction_heatmap_figure(payloads["cgpa_friend_circle"]).data) >= 1

    # Missing or malformed payloads cleanly yield None rather than throwing or fabricating.
    assert resolve_finding_chart_payloads(None) == {"relationship": None, "gender_relationship": None, "cgpa_friend_circle": None}
    assert resolve_finding_chart_payloads({"distributions": [], "interactions": {}}) == {
        "relationship": None,
        "gender_relationship": None,
        "cgpa_friend_circle": None,
    }


def test_methodology_provenance_references_real_files_only():
    importlib.import_module("frontend.main")
    from frontend.pages.methodology import PIPELINE_STAGES, SYSTEM_LAYERS, VERIFIED_PROVENANCE_ARTIFACTS

    assert len(PIPELINE_STAGES) == 7
    assert len(SYSTEM_LAYERS) == 6
    paths = [row["path"] for row in VERIFIED_PROVENANCE_ARTIFACTS]
    assert all((REPO_ROOT / p).exists() for p in paths)
    assert all("model_registry.json" not in p for p in paths)


def test_threshold_boundary_formatting_and_backend_authoritative_bands():
    importlib.import_module("frontend.main")
    import numpy as np
    from backend.data_access import ResearchDataAccess
    from frontend.components.score_spectrum import format_score_display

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
        (0.199999, "lower", "< 20.0% (near boundary)", None),
        (0.200000, "gray_zone", "20.0%", 20.0),
        (0.200001, "gray_zone", "20.0%", 20.0),
        (0.349999, "gray_zone", "< 35.0% (near boundary)", None),
        (0.350000, "elevated", "35.0%", 35.0),
        (0.350001, "elevated", "35.0%", 35.0),
        (0.1997, "lower", "19.97%", 19.97),
    ]
    for prob_in, exp_band, exp_text, exp_marker in expected_cases:
        with patch.object(rda, "_load_model", return_value=BoundaryModel(prob_in)):
            pred = rda.predict_screening(sample_feats)
            assert pred is not None
            assert pred["risk_band_key"] == exp_band
            formatted = format_score_display(pred["probability"], pred["probability_percent"], pred["risk_band_key"])
            assert formatted["display_text"] == exp_text
            assert formatted["marker_percent"] == exp_marker


def test_screening_validation_and_real_scenario_comparison():
    importlib.import_module("frontend.main")
    from backend.main import app as api_app
    from frontend.pages.screening import validate_screening_values

    valid_base = {
        "Gender": "Male",
        "Age": 22,
        "Family_background": "Middle class",
        "Relationship_status": "Single",
        "Marital_status": "Unmarried",
        "Living_style": "Family",
        "Current_semester": 5,
        "CGPA": 3.45,
        "friend_circle": "Yes",
        "Cost_currency": "BDT",
        "Cost_without_study": 9500,
    }
    cleaned, err = validate_screening_values(valid_base)
    assert err is None and cleaned is not None and cleaned["CGPA"] == 3.45 and cleaned["Cost_currency"] == "BDT"

    # IDR amount > 100,000 numeric raw value is valid prior to backend BDT conversion.
    idr_cleaned, idr_err = validate_screening_values(dict(valid_base, Cost_currency="IDR", Cost_without_study=1500000))
    assert idr_err is None and idr_cleaned is not None and idr_cleaned["Cost_currency"] == "IDR"

    # Invalid CGPA 4.50 must fail validation without silent clamping to 4.00.
    bad_cgpa = dict(valid_base, CGPA=4.50)
    res_bad, err_bad = validate_screening_values(bad_cgpa)
    assert res_bad is None and err_bad is not None and "0.00 and 4.00" in err_bad

    # Invalid category / missing field / missing currency / non-integer age
    assert validate_screening_values(dict(valid_base, Age=22.5))[0] is None
    assert validate_screening_values(dict(valid_base, CGPA=None))[0] is None
    assert validate_screening_values(dict(valid_base, Gender="Other"))[0] is None
    assert validate_screening_values(dict(valid_base, Cost_currency=None))[0] is None

    # Real inference Scenario A/B regression check (non-hardcoded baseline parity check)
    client = TestClient(api_app)
    mod_feats = dict(valid_base, CGPA=2.90, friend_circle="No")
    pred_a = client.post("/api/demo/inference", json={"profile_id": "scenario_a", "features": valid_base}).json()["prediction"]
    pred_b = client.post("/api/demo/inference", json={"profile_id": "scenario_b", "features": mod_feats}).json()["prediction"]
    assert pred_a["probability_percent"] == 31.0 and pred_a["risk_band_key"] == "gray_zone"
    assert pred_b["probability_percent"] == 49.4 and pred_b["risk_band_key"] == "elevated"
    assert round(pred_b["probability_percent"] - pred_a["probability_percent"], 1) == 18.4


def test_cold_start_timeout_budget_and_overview_preview_rows():
    importlib.import_module("frontend.main")
    from backend.main import app as api_app
    from frontend.api import INFERENCE_TIMEOUT_SECONDS
    from frontend.pages.overview import _context_preview_rows

    assert INFERENCE_TIMEOUT_SECONDS >= 15.0
    overview_res = TestClient(api_app).get("/api/analytics/overview").json()
    rows = _context_preview_rows(overview_res)
    assert len(rows) == 5
    assert rows[0]["Sample Size (n)"] == 607 and rows[2]["Sample Size (n)"] == 3571


def test_screening_manual_entry_without_presets():
    importlib.import_module("frontend.main")
    from frontend.pages import screening as screening_mod

    assert not hasattr(screening_mod, "build_profile_selector_options")
    assert all(v is None for v in screening_mod.EMPTY_FEATURES.values())

    cmp_defaults = screening_mod._comparison_default_features([])
    assert cmp_defaults["Cost_currency"] == "IDR"
    assert cmp_defaults["Cost_without_study"] == 1300000

    res_empty, err_empty = screening_mod.validate_screening_values(screening_mod.EMPTY_FEATURES)
    assert res_empty is None and err_empty is not None and "required" in err_empty.lower()

    cgpa_check = screening_mod._number_validator(0.0, 4.0, integer_only=False)
    assert cgpa_check(None) is True and cgpa_check("") is True
    assert cgpa_check(3.45) is True and cgpa_check(4.50) is False


def test_single_page_pdf_report_generation():
    importlib.import_module("frontend.main")
    from backend.main import app as api_app
    from frontend.report_pdf import build_screening_report_pdf

    feats = {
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
        "Cost_without_study": 1500000,
    }
    client = TestClient(api_app)
    res = client.post("/api/demo/inference", json={"profile_id": "custom", "features": feats}).json()
    meta = client.get("/api/models/metadata").json()

    pdf_bytes = build_screening_report_pdf(
        participant_name="Budi Santoso",
        university_name="Universitas Indonesia",
        submitted_features=feats,
        result=res,
        metadata=meta,
    )
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 10000
    assert (pdf_bytes.count(b"/Type /Page") - pdf_bytes.count(b"/Type /Pages")) == 1
