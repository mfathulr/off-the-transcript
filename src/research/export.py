from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np

from src.research.integrity import file_hash


VERSION = "2.0.0-phase05a"


def _mean(rows, metric):
    return float(np.mean([r["metrics"][metric] for r in rows]))


def _source(root, path):
    return {"path": path, "sha256": file_hash(root / path)}


def _historical_json(root: Path, tag: str, path: str):
    raw = subprocess.check_output(["git", "show", f"{tag}:{path}"], cwd=root)
    return json.loads(raw.decode("utf-8")), {"git_ref": f"{tag}:{path}", "sha256": hashlib.sha256(raw).hexdigest()}


def _archived_run(directory: Path):
    manifest = json.loads((directory / "manifest.json").read_text())
    if any(file_hash(directory / name) != expected for name, expected in manifest["files"].items()):
        raise ValueError(f"Archived run artifact changed: {directory}")
    return manifest


def build_export(root: Path):
    phase02 = root / "experiments/v2/phase02_full_5x3_001"
    phase03 = root / "experiments/v2/phase03_features_5x3_001"
    phase04 = root / "experiments/v2/phase04_robustness_3x5x3_001"
    phase05 = root / "experiments/v2/phase05a_evidence_001"
    for directory in (phase02, phase03, phase04):
        _archived_run(directory)
    eda, eda_source = _historical_json(root, "v1.0-phase01-baseline", "app/backend/data/eda_aggregates.json")
    legacy, legacy_source = _historical_json(root, "v1.0-phase01-baseline", "app/backend/data/model_observatory.json")
    p03 = json.loads((phase03 / "summary.json").read_text())
    p04 = json.loads((phase04 / "summary.json").read_text())
    final = json.loads((phase04 / "final_config.json").read_text())
    explanation = json.loads((phase05 / "explainability.json").read_text())
    phase03_comparison = __import__("pandas").read_csv(phase03 / "comparison.csv")
    group = phase03_comparison.loc[phase03_comparison.stage.eq("group")]
    ablation = [{"family": r.family, "representation": r.representation,
                 "mean_outer_fold_ap": float(r.ap_mean), "mean_outer_fold_brier": float(r.brier_mean)}
                for r in group.itertuples(index=False)]
    candidates = []
    for family, rows in p04["candidates"].items():
        candidates.append({"family": family, "procedure": "candidate-specific, training-selected calibration",
                           "within_repeat_pooled": [{"repeat": r["repeat"],
                                                     **{m: r["metrics"][m] for m in ("average_precision", "roc_auc", "brier_score", "brier_skill_score", "log_loss")}}
                                                    for r in rows],
                           "mean_across_repeats": {m: _mean(rows, m) for m in ("average_precision", "roc_auc", "brier_score", "brier_skill_score", "log_loss")},
                           "outer_fold_ap_sd": p04["fold_diagnostics"][family]["selected_method_outer_ap_sd"],
                           "train_validation_ap_gap_mean": p04["fold_diagnostics"][family]["train_validation_ap_gap_mean"],
                           "mean_selection_and_fit_seconds": p04["fold_diagnostics"][family]["fit_seconds_mean"],
                           "complexity_example": p04["fold_diagnostics"][family]["complexity_examples"][0]})
    complete = {"procedure": "complete family, hyperparameter and calibration selection within outer training",
                "within_repeat_pooled": [{"repeat": r["repeat"],
                                          **{m: r["metrics"][m] for m in ("average_precision", "roc_auc", "brier_score", "brier_skill_score", "log_loss")}}
                                         for r in p04["complete_selection"]],
                "mean_across_repeats": {m: _mean(p04["complete_selection"], m) for m in ("average_precision", "roc_auc", "brier_score", "brier_skill_score", "log_loss")},
                "outer_fold_ap_sd": p04["complete_fold_diagnostics"]["outer_ap_sd"],
                "train_validation_ap_gap_mean": p04["complete_fold_diagnostics"]["train_validation_ap_gap_mean"],
                "family_selection_counts": p04["selection_stability"]["complete_family"],
                "calibration_selection_counts": p04["selection_stability"]["complete_method"]}
    calibration = {family: {method: {m: _mean(rows, m) for m in ("average_precision", "brier_score", "log_loss")}
                            for method, rows in methods.items()}
                   for family, methods in p04["calibration"].items()}
    public_subgroups = []
    for row in p04["subgroups"]["0"]:
        if row.get("details_suppressed") or row["group_feature"] not in ("Gender", "Relationship_status", "Marital_status", "Family_background", "Living_style", "friend_circle"):
            continue
        if row["n"] < 100 or min(row["positive_n"], row["negative_n"]) < 10:
            continue
        public_subgroups.append({k: row[k] for k in ("group_feature", "group", "n", "positive_n", "negative_n", "prevalence",
                                                         "observed_rate_ci_95", "mean_predicted_probability", "brier_score",
                                                         "average_precision", "roc_auc", "sensitivity", "sensitivity_ci_95",
                                                         "specificity", "specificity_ci_95", "false_negative", "false_positive")})
    bands = []
    for repeat, rows in p04["probability_bands"].items():
        bands.append({"repeat": int(repeat), "rows": [{"band": r["band"], "n": r["n"], "fraction": r["fraction"],
                     "positive_n": r["positive_n"], "observed_rate": r["observed_rate"],
                     "observed_rate_ci_95": r["observed_rate_ci_95"], "mean_probability": r["mean_probability"],
                     "calibration_discrepancy": r["calibration_discrepancy"],
                     "relationship_composition": {name: count for name, count in r["subgroup_distribution"]["Relationship_status"].items() if count >= 30},
                     "suppressed_relationship_cells": sum(count < 30 for count in r["subgroup_distribution"]["Relationship_status"].values())}
                    for r in rows]})
    clustering = legacy["clustering"]
    export = {
        "schema_version": VERSION,
        "title": "Off the Transcript — An Exploratory Machine Learning Study of Student Mental Health",
        "model_version": "v2.0 research artifact",
        "research_scope": {"outcome": "recorded Depression=Yes survey label; clinical construction unverified",
                           "development_n": 3571, "development_positive_n": 961,
                           "historical_holdout_n": 893, "historical_holdout_used_in_v2_development": False,
                           "predictors": json.loads((root / "configs/history/calibration.json").read_text())["predictors"],
                           "excluded_predictors": ["Health_condition", "Home_division"],
                           "study_adaptation": "Phase 02–04 candidate and representation decisions were informed by repeated use of the same development set."},
        "data_quality": {"source_rows": eda["dataset_overview"]["full_rows"],
                         "development_rows": eda["dataset_overview"]["train_rows"],
                         "missing_values": 0, "exact_duplicate_rows": 0,
                         "boundary_flagged_development_rows": eda["dataset_overview"]["boundary_flagged_train_rows"],
                         "coarse_profile_overlap": {"mixed_label_profiles": 311, "repeated_profiles": 684,
                                                    "interpretation": "Observed label disagreement among repeated coarse profiles; does not establish irreducible noise."}},
        "statistical_eda": {"scope": "historical v1 descriptive analysis on the same 3,571 development observations; not model performance",
                            "relationship_gender_counts": [r for r in eda["interactions"]["gender_relationship"]["rows"]
                                                           if r["n"] >= 100 and min(r["yes_n"], r["n"]-r["yes_n"]) >= 10],
                            "cgpa_friend_counts": eda["interactions"]["cgpa_friend_circle"]["rows"],
                            "interaction_tests": [{"pair": r["interaction_pair"], "likelihood_ratio": r["likelihood_ratio"],
                                                   "holm_p": r["p_value_holm"]} for r in eda["interaction_lrt"]],
                            "caution": "Cross-sectional associations only. Gender × relationship quasi-complete separation makes coefficient interpretation unstable."},
        "feature_ablation": {"source_phase": "v2 Phase 03", "estimand": "fixed estimator within matched outer folds", "rows": ablation},
        "repeated_nested_cv": {"source_phase": "v2 Phase 04", "outer_repeats": 3, "outer_folds": 5, "inner_folds": 3,
                               "candidates": candidates, "complete_procedure": complete,
                               "uncertainty": "Repeated predictions share respondents. Bootstrap intervals in private summary condition on fitted predictions; no independent validation."},
        "historical_v1_holdout": {"source_phase": "v1 historical notebook evaluation; different uncalibrated RF artifact",
                                  "n": 893,
                                  "average_precision": legacy["holdout_metrics"]["average_precision"],
                                  "roc_auc": legacy["holdout_metrics"]["roc_auc"],
                                  "brier_score": legacy["holdout_metrics"]["brier_score"],
                                  "log_loss": legacy["holdout_metrics"]["log_loss"],
                                  "interpretation": "Archived v1 result only. Do not combine with v2 nested CV or treat as an independent evaluation of the final v2 artifact."},
        "calibration": {"source_phase": "v2 Phase 04", "mean_within_repeat_pooled": calibration,
                        "reliability_repeat_0": {family: p04["reliability"][f"{family}:0"]
                                                 for family in ("rf_regularized", "xgboost", "ebm_additive", "spline_logistic")},
                        "reliability_note": "Probability quality and ranking are reported separately; no clinical calibration claim."},
        "learning_curve": {"source_phase": "v2 Phase 04", **p04["learning_curve"],
                           "interpretation": "One training-side split; no absolute performance ceiling can be inferred."},
        "regularization_context": {"source_phase": "historical v1 development CV; contextual only, not part of v2 repeated nested CV",
                                   "rf_sweep": legacy["overfit_root_cause"]["regularization_sweep"]},
        "explainability": {"source_phase": "v2 Phase 05A", **explanation},
        "subgroup_limitations": {"source_phase": "v2 Phase 04 complete procedure; first repeat for public aggregate table",
                                 "rows": public_subgroups,
                                 "relationship_dependency": {"rf_candidate_in_relationship_n": 1173,
                                                             "positive_n": 134,
                                                             "sensitivity_at_descriptive_0_5": 0,
                                                             "sensitivity_numerator": 0,
                                                             "sensitivity_denominator": 134,
                                                             "repeat_count_same_result": 3},
                                 "zero_positive_intersection": {"group": "Male × In a Relationship", "n": 214,
                                                                "positive_n": 0, "within_group_ap": None,
                                                                "within_group_roc_auc": None, "sensitivity": None,
                                                                "warning": "Observed zero positive labels in this development subgroup do not imply zero individual risk."}},
        "descriptive_bands": {"source_phase": "v2 Phase 04 complete procedure", "boundaries": [0.2, 0.35],
                              "repeats": bands, "interpretation": "Descriptive score ranges only; positive labels occur below 0.20."},
        "clustering_context": {"source_phase": "historical v1 unsupervised development analysis, not v2 predictive validation",
                               "selected_k": clustering["selected_k"],
                               "k_diagnostics": clustering["k_diagnostics"],
                               "clusters": [{k: c[k] for k in ("cluster", "n", "yes_count", "yes_rate_percent", "wilson_95_percent")}
                                            for c in clustering["clusters"]],
                               "interpretation": "Subsample ARI measures partition stability; silhouette near 0.16 indicates weak separation. Outcome rates are post-hoc overlays, not evidence that clustering improves prediction."},
        "final_research_model": {"source_phase": "v2 Phase 04 full-development fit", "family": final["selected_family"],
                                 "calibration": final["selected_method"], "parameters": final["selected_parameters"],
                                 "training_n": final["training_rows"],
                                 "model_artifact_sha256": file_hash(root / "models/research_pipeline.joblib"),
                                 "archived_phase04_pipeline_sha256": final["pipeline_sha256"],
                                 "config_sha256": final["config_sha256"], "split_registry_identity": final["split_registry_identity"],
                                 "evaluated_on_historical_holdout": False,
                                 "performance_claim": "Use complete-procedure repeated nested CV results for internal procedure performance; final artifact itself has no independent evaluation."},
        "external_validation": {"status": "not performed; no documented independent compatible dataset available",
                                "required": "Prospectively specified target population, source and label documentation, predictor timing, recruitment, compatibility, calibration, subgroup and shift audits before transport claims."},
        "intended_use": {"allowed": "Educational research discussion of survey-label associations and model behavior",
                         "prohibited": ["clinical diagnosis", "individual screening", "professional-assessment replacement", "operational decisions", "future-incidence prediction", "causal inference"]},
        "sources": {"v2_phase02_manifest": _source(root, "experiments/v2/phase02_full_5x3_001/manifest.json"),
                    "v2_phase03_manifest": _source(root, "experiments/v2/phase03_features_5x3_001/manifest.json"),
                    "v2_phase04_manifest": _source(root, "experiments/v2/phase04_robustness_3x5x3_001/manifest.json"),
                    "v2_phase05_explainability": _source(root, "experiments/v2/phase05a_evidence_001/explainability.json"),
                    "historical_eda": eda_source,
                    "historical_clustering": legacy_source,
                    "historical_split_manifest": _source(root, "data/processed/student_depression_split_manifest.json"),
                    "v1_baseline_reference": _source(root, "configs/history/baseline_reference.json")}
    }
    return export


def validate_export(root: Path, export: dict):
    if export["schema_version"] != VERSION or export["model_version"] != "v2.0 research artifact":
        raise ValueError("Wrong export schema or version")
    scope = export["research_scope"]
    if scope["development_n"] != 3571 or scope["development_positive_n"] != 961 or scope["historical_holdout_used_in_v2_development"]:
        raise ValueError("Research scope mismatch")
    for name, source in export["sources"].items():
        if "path" in source:
            if (root / source["path"]).exists() and file_hash(root / source["path"]) != source["sha256"]:
                raise ValueError(f"Stale export source: {name}")
        elif "git_ref" in source:
            try:
                raw = subprocess.check_output(["git", "show", source["git_ref"]], cwd=root)
            except (FileNotFoundError, subprocess.CalledProcessError):
                raw = None
            if raw is not None and hashlib.sha256(raw).hexdigest() != source["sha256"]:
                raise ValueError(f"Stale historical source: {name}")
        else:
            raise ValueError(f"Missing export source identity: {name}")
    final = export["final_research_model"]
    if file_hash(root / "models/research_pipeline.joblib") != final["model_artifact_sha256"]:
        raise ValueError("Final model hash mismatch")
    complete = export["repeated_nested_cv"]["complete_procedure"]
    if len(complete["within_repeat_pooled"]) != 3 or len(export["repeated_nested_cv"]["candidates"]) != 6:
        raise ValueError("Evaluation registry incomplete")
    for metric, mean in complete["mean_across_repeats"].items():
        if not np.isclose(mean, np.mean([r[metric] for r in complete["within_repeat_pooled"]]), atol=1e-12):
            raise ValueError("Mixed or inconsistent complete-procedure metric")
    for candidate in export["repeated_nested_cv"]["candidates"]:
        for metric, mean in candidate["mean_across_repeats"].items():
            if not np.isclose(mean, np.mean([r[metric] for r in candidate["within_repeat_pooled"]]), atol=1e-12):
                raise ValueError("Mixed candidate metric")
    for repeat in export["descriptive_bands"]["repeats"]:
        rows = repeat["rows"]
        if sum(r["n"] for r in rows) != 3571 or sum(r["positive_n"] for r in rows) != 961:
            raise ValueError("Band population inconsistency")
        if any(count < 30 for r in rows for count in r["relationship_composition"].values()):
            raise ValueError("Unapproved small band cell")
    if any(r["n"] < 100 or min(r["positive_n"], r["negative_n"]) < 10 for r in export["subgroup_limitations"]["rows"]):
        raise ValueError("Unapproved small subgroup cell")
    if any(r["n"] < 100 or min(r["yes_n"], r["n"]-r["yes_n"]) < 10
           for r in export["statistical_eda"]["relationship_gender_counts"]):
        raise ValueError("Unapproved small EDA cell")
    forbidden = ("validation_ids", "row_id", "predictions", "survey_records", "individual_records")
    def walk(value):
        if isinstance(value, dict):
            if any(k in forbidden for k in value): raise ValueError("Row-level field in export")
            for item in value.values(): walk(item)
        elif isinstance(value, list):
            for item in value: walk(item)
    walk(export)
    if export["clustering_context"]["source_phase"].startswith("v2"):
        raise ValueError("Historical clustering mislabeled")
    if export["historical_v1_holdout"]["source_phase"].startswith("v2") or export["historical_v1_holdout"]["n"] != 893:
        raise ValueError("Historical holdout mislabeled")
    return True


def write_export(root: Path):
    export = build_export(root)
    validate_export(root, export)
    directory = root / "data/research"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "observatory.json"
    path.write_text(json.dumps(export, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    write_publication_manifest(root)
    return path


def write_publication_manifest(root: Path):
    import nbformat

    export_path = root / "data/research/observatory.json"
    export = json.loads(export_path.read_text(encoding="utf-8"))
    validate_export(root, export)
    notebooks = sorted((root / "notebooks").glob("0*.ipynb"))
    if len(notebooks) != 6:
        raise ValueError("Incomplete v2 notebook sequence")
    for notebook_path in notebooks:
        notebook = nbformat.read(notebook_path, as_version=4)
        if any(output.output_type == "error" for cell in notebook.cells if cell.cell_type == "code"
               for output in cell.get("outputs", [])):
            raise ValueError(f"Notebook execution error: {notebook_path}")
        if not any(cell.cell_type == "code" and cell.get("outputs") for cell in notebook.cells):
            raise ValueError(f"Notebook not executed: {notebook_path}")
    baseline = json.loads((root / "configs/history/baseline_reference.json").read_text())
    for item in baseline["files"]:
        raw = subprocess.check_output(["git", "show", f"v1.0-phase01-baseline:{item['path']}"], cwd=root)
        expected = item["baseline_observed_sha256"]
        if hashlib.sha256(raw).hexdigest() != expected and hashlib.sha256(raw.replace(b"\n", b"\r\n")).hexdigest() != expected:
            raise ValueError("Historical baseline changed")
    files = [export_path, root / "models/research_pipeline.joblib", *notebooks]
    manifest = {"schema_version": VERSION,
                "export_path": str(export_path.relative_to(root)).replace("\\", "/"),
                "export_sha256": file_hash(export_path),
                "files": {str(p.relative_to(root)).replace("\\", "/"): file_hash(p) for p in files},
                "source_code": {str(p.relative_to(root)).replace("\\", "/"): file_hash(p) for p in
                                [root / "src/research/explainability.py", root / "src/research/export.py", root / "src/research/notebook.py"]},
                "baseline_files_verified": len(baseline["files"]),
                "final_model_sha256": export["final_research_model"]["model_artifact_sha256"],
                "holdout_evaluated_in_v2": False}
    path = root / "data/research/manifest.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return path


def validate_publication_manifest(root: Path):
    manifest = json.loads((root / "data/research/manifest.json").read_text())
    if manifest["schema_version"] != VERSION or manifest["holdout_evaluated_in_v2"]:
        raise ValueError("Wrong publication manifest")
    for relative, expected in {**manifest["files"], **manifest["source_code"]}.items():
        if file_hash(root / relative) != expected:
            raise ValueError(f"Publication artifact changed: {relative}")
    export = json.loads((root / "data/research/observatory.json").read_text(encoding="utf-8"))
    validate_export(root, export)
    if export["final_research_model"]["model_artifact_sha256"] != manifest["final_model_sha256"]:
        raise ValueError("Final model identity mismatch")
    return manifest
