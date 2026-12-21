import copy
import hashlib
import json
from pathlib import Path

import nbformat
import numpy as np
import pytest

from src.research.export import build_export, validate_export, validate_publication_manifest
from src.research.notebook import load_observatory


ROOT = Path(__file__).resolve().parents[1]


def test_public_export_schema_sources_and_procedures():
    export = load_observatory(ROOT)
    assert validate_export(ROOT, export)
    assert export["model_version"] == "v2.0 research artifact"
    assert export["final_research_model"]["evaluated_on_historical_holdout"] is False
    assert export["repeated_nested_cv"]["complete_procedure"]["procedure"].startswith("complete")
    assert len(export["repeated_nested_cv"]["candidates"]) == 6
    assert export["clustering_context"]["source_phase"].startswith("historical v1")
    assert export["historical_v1_holdout"]["source_phase"].startswith("v1 historical")
    assert export["historical_v1_holdout"]["average_precision"] == 0.4795
    assert validate_publication_manifest(ROOT)["baseline_files_verified"] == 21


def test_export_matches_verified_aggregate_sources():
    saved = load_observatory(ROOT)
    assert validate_export(ROOT, saved)
    if (ROOT / "experiments/v2/phase02_full_5x3_001").exists():
        rebuilt = build_export(ROOT)
        assert saved == rebuilt
    assert saved["repeated_nested_cv"]["complete_procedure"]["mean_across_repeats"]["average_precision"] != next(
        c for c in saved["repeated_nested_cv"]["candidates"] if c["family"] == "rf_regularized"
    )["mean_across_repeats"]["average_precision"]


def test_export_rejects_row_data_and_small_cells():
    export = load_observatory(ROOT)
    contaminated = copy.deepcopy(export)
    contaminated["row_id"] = [1]
    with pytest.raises(ValueError, match="Row-level"):
        validate_export(ROOT, contaminated)
    contaminated = copy.deepcopy(export)
    contaminated["descriptive_bands"]["repeats"][0]["rows"][0]["relationship_composition"]["small"] = 2
    with pytest.raises(ValueError, match="small band cell"):
        validate_export(ROOT, contaminated)


def test_explanation_uses_heldout_rf_candidate_and_has_stable_ranks():
    export = load_observatory(ROOT)
    explanation = export["explainability"]["rf_permutation"]
    assert "RF candidate only" in explanation["scope"]
    rows = {r["feature"]: r for r in explanation["rows"]}
    assert rows["Relationship_status"]["top_three_repeats"] == 3
    assert rows["group_social"]["ap_drop_mean"] > rows["Relationship_status"]["ap_drop_mean"]
    assert explanation["single_feature_rank_by_repeat"]["0"][0] == "Relationship_status"
    ebm = export["explainability"]["ebm_reference"]
    assert ebm["representative_functions"][0]["term"] == "Relationship_status"
    assert all(f["representative_points"] for f in ebm["representative_functions"])


def test_notebooks_are_separate_executed_and_historical_intact():
    import subprocess

    baseline = json.loads((ROOT / "configs/history/baseline_reference.json").read_text())
    for item in baseline["files"]:
        raw = subprocess.check_output(["git", "show", f"v1.0-phase01-baseline:{item['path']}"], cwd=ROOT)
        expected = item["baseline_observed_sha256"]
        assert hashlib.sha256(raw).hexdigest() == expected or hashlib.sha256(raw.replace(b"\n", b"\r\n")).hexdigest() == expected
    paths = sorted((ROOT / "notebooks").glob("0*.ipynb"))
    assert len(paths) == 6
    for path in paths:
        notebook = nbformat.read(path, as_version=4)
        assert any(c.cell_type == "markdown" for c in notebook.cells)
        assert any(c.cell_type == "code" and c.get("outputs") for c in notebook.cells)
        assert not any(o.output_type == "error" for c in notebook.cells if c.cell_type == "code" for o in c.get("outputs", []))
        assert all("student_depression_test.csv" not in c.source for c in notebook.cells if c.cell_type == "code")


def test_band_counts_are_repeat_specific():
    export = load_observatory(ROOT)
    for repeat in export["descriptive_bands"]["repeats"]:
        assert sum(r["n"] for r in repeat["rows"]) == 3571
        assert sum(r["positive_n"] for r in repeat["rows"]) == 961
        assert repeat["rows"][0]["positive_n"] >= 100
    assert export["subgroup_limitations"]["zero_positive_intersection"]["sensitivity"] is None
