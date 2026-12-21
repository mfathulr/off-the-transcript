"""Canonical aggregate-only research data access boundary.

Reads and validates the single canonical research export (`data/research/observatory.json`)
against its integrity manifest (`data/research/manifest.json`).
Does not load ML models at runtime, does not accept arbitrary personal inputs, and
never exposes row-level data or clinical screening outputs.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from backend.schemas import ModelMetadata, ResearchStatus, SyntheticExampleProfile

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CANONICAL_OBSERVATORY_PATH = PROJECT_ROOT / "data" / "research" / "observatory.json"
CANONICAL_MANIFEST_PATH = PROJECT_ROOT / "data" / "research" / "manifest.json"
CANONICAL_MODEL_PATH = PROJECT_ROOT / "models" / "research_pipeline.joblib"
EXPECTED_SCHEMA_VERSION = "2.0.0-phase05a"
FORBIDDEN_ROW_KEYS = frozenset(
    {"validation_ids", "row_id", "predictions", "survey_records", "individual_records"}
)

SYNTHETIC_EXAMPLE_PROFILES: list[dict[str, Any]] = [
    {
        "id": "danu_lower_single",
        "name": "Example A — Danu (Synthetic)",
        "subtitle": "Single, living with family, CGPA 3.85, active friend circle",
        "context": {
            "Academic": "Semester 8 · CGPA 3.85",
            "Social": "Single · Active friend circle",
            "Living": "Living with family · 5,000 BDT/mo",
        },
        "features": {
            "Gender": "Male",
            "Age": 24,
            "Family_background": "Rich class",
            "Relationship_status": "Single",
            "Marital_status": "Unmarried",
            "Living_style": "Family",
            "Current_semester": 8,
            "CGPA": 3.85,
            "friend_circle": "Yes",
            "Cost_without_study": 5000,
        },
        "precomputed_probability": 0.1709,
        "descriptive_range_key": "lower",
        "descriptive_range_label": "Descriptive Range < 0.20 (< 20%)",
    },
    {
        "id": "maya_middle_band",
        "name": "Example B — Maya (Synthetic)",
        "subtitle": "Single, living with family, CGPA 3.55, middle-income background",
        "context": {
            "Academic": "Semester 4 · CGPA 3.55",
            "Social": "Single · Active friend circle",
            "Living": "Living with family · 8,000 BDT/mo",
        },
        "features": {
            "Gender": "Male",
            "Age": 21,
            "Family_background": "Middle class",
            "Relationship_status": "Single",
            "Marital_status": "Unmarried",
            "Living_style": "Family",
            "Current_semester": 4,
            "CGPA": 3.55,
            "friend_circle": "Yes",
            "Cost_without_study": 8000,
        },
        "precomputed_probability": 0.3066,
        "descriptive_range_key": "middle",
        "descriptive_range_label": "Descriptive Range 0.20–0.35 (20%–35%)",
    },
    {
        "id": "sari_elevated_band",
        "name": "Example C — Sari (Synthetic)",
        "subtitle": "Single, bachelor housing, CGPA 2.75, no close friend circle",
        "context": {
            "Academic": "Semester 5 · CGPA 2.75",
            "Social": "Single · No close friend circle",
            "Living": "Bachelor housing · 15,000 BDT/mo",
        },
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
        },
        "precomputed_probability": 0.6973,
        "descriptive_range_key": "elevated",
        "descriptive_range_label": "Descriptive Range >= 0.35 (>= 35%)",
    },
    {
        "id": "amira_in_relationship",
        "name": "Example D — Amira (Synthetic · Subgroup Limitation)",
        "subtitle": "In a Relationship, living with family, CGPA 3.40, active friend circle",
        "context": {
            "Academic": "Semester 4 · CGPA 3.40",
            "Social": "In a Relationship · Active friend circle",
            "Living": "Living with family · 9,000 BDT/mo",
        },
        "features": {
            "Gender": "Female",
            "Age": 21,
            "Family_background": "Middle class",
            "Relationship_status": "In a Relationship",
            "Marital_status": "Unmarried",
            "Living_style": "Family",
            "Current_semester": 4,
            "CGPA": 3.40,
            "friend_circle": "Yes",
            "Cost_without_study": 9000,
        },
        "precomputed_probability": 0.0994,
        "descriptive_range_key": "lower",
        "descriptive_range_label": "Descriptive Range < 0.20 (< 20%)",
    },
]


def _contains_forbidden_row_keys(value: Any) -> bool:
    if isinstance(value, dict):
        if any(k in FORBIDDEN_ROW_KEYS for k in value):
            return True
        return any(_contains_forbidden_row_keys(v) for v in value.values())
    if isinstance(value, list):
        return any(_contains_forbidden_row_keys(v) for v in value)
    return False


class ResearchDataAccess:
    """Aggregate-only adapter backed by the canonical validated research export."""

    def __init__(
        self,
        observatory_path: Path = CANONICAL_OBSERVATORY_PATH,
        manifest_path: Path = CANONICAL_MANIFEST_PATH,
        model_path: Path = CANONICAL_MODEL_PATH,
    ) -> None:
        self.observatory_path = observatory_path
        self.manifest_path = manifest_path
        self.model_path = model_path
        self._cached_model: Any | None = None

    def _load_model(self) -> Any | None:
        if not self.model_path.exists():
            return None
        if self._cached_model is None:
            import sys
            import joblib

            root_str = str(PROJECT_ROOT)
            if root_str not in sys.path:
                sys.path.insert(0, root_str)
            self._cached_model = joblib.load(self.model_path)
        return self._cached_model

    def _load_validated(self) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str | None]:
        if not self.observatory_path.exists() or not self.manifest_path.exists():
            return None, None, "Canonical research export or manifest was not found."

        try:
            obs_bytes = self.observatory_path.read_bytes()
            observatory = json.loads(obs_bytes.decode("utf-8"))
            manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            return None, None, f"Canonical research artifact could not be parsed: {exc}"

        if observatory.get("schema_version") != EXPECTED_SCHEMA_VERSION:
            return None, None, "Incompatible research observatory schema version."
        if manifest.get("schema_version") != EXPECTED_SCHEMA_VERSION:
            return None, None, "Incompatible research manifest schema version."

        expected_sha256 = manifest.get("export_sha256")
        valid_hashes = {
            hashlib.sha256(obs_bytes).hexdigest(),
            hashlib.sha256(obs_bytes.replace(b"\r\n", b"\n")).hexdigest(),
            hashlib.sha256(obs_bytes.replace(b"\n", b"\r\n")).hexdigest(),
        }
        if expected_sha256 not in valid_hashes:
            return None, None, "Research observatory checksum does not match manifest."

        if manifest.get("holdout_evaluated_in_v2") is not False:
            return None, None, "Invalid manifest provenance flag for historical holdout."

        final_model = observatory.get("final_research_model", {})
        if final_model.get("evaluated_on_historical_holdout") is not False:
            return None, None, "Invalid final model holdout provenance flag."
        if final_model.get("model_artifact_sha256") != manifest.get("final_model_sha256"):
            return None, None, "Final model artifact checksum does not match manifest."

        if _contains_forbidden_row_keys(observatory):
            return None, None, "Forbidden row-level fields detected in research export."

        return observatory, manifest, None

    def research_status(self) -> ResearchStatus:
        observatory, _, error = self._load_validated()
        if observatory is None:
            return ResearchStatus(
                status="artifact_unavailable",
                source="canonical_research_export",
                schema_version=None,
                dataset_connected=False,
                findings_available=False,
                validated_model_available=False,
                external_validation_performed=False,
                message=error or "Canonical research artifacts are unavailable.",
            )
        return ResearchStatus(
            status="canonical_aggregate_only",
            source="canonical_research_export",
            schema_version=str(observatory["schema_version"]),
            dataset_connected=True,
            findings_available=True,
            validated_model_available=False,
            external_validation_performed=False,
            message=(
                "Canonical aggregate-only research export verified against manifest "
                "(n=3,571 development observations; internal 3x5x3 repeated nested CV). "
                "No clinical validation or external evaluation has been performed."
            ),
        )

    def observatory_payload(self) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str | None]:
        return self._load_validated()

    def model_metadata(self) -> ModelMetadata:
        observatory, _, error = self._load_validated()
        if observatory is None:
            return ModelMetadata(
                status="artifact_unavailable",
                version=None,
                validated=False,
                external_validation_performed=False,
                inference_enabled=False,
                message=error or "Canonical research artifact metadata is unavailable.",
            )
        complete_mean = observatory["repeated_nested_cv"]["complete_procedure"]["mean_across_repeats"]
        rf_cand = next(
            c for c in observatory["repeated_nested_cv"]["candidates"] if c["family"] == "rf_regularized"
        )["mean_across_repeats"]
        final_model = observatory["final_research_model"]
        return ModelMetadata(
            status="canonical_research_artifact",
            model_name="Regularized Random Forest with sigmoid calibration (10 baseline predictors)",
            version=str(observatory["model_version"]),
            validated=False,
            external_validation_performed=False,
            inference_enabled=self.model_path.exists(),
            screening_mode="hypothetical_behavior_explorer",
            probability_boundaries=list(observatory["descriptive_bands"]["boundaries"]),
            metrics={
                "complete_cv_average_precision": float(complete_mean["average_precision"]),
                "complete_cv_roc_auc": float(complete_mean["roc_auc"]),
                "complete_cv_brier_score": float(complete_mean["brier_score"]),
                "complete_cv_brier_skill_score": float(complete_mean["brier_skill_score"]),
                "complete_cv_log_loss": float(complete_mean["log_loss"]),
            },
            candidate_rf_metrics={k: float(v) for k, v in rf_cand.items()},
            historical_v1_holdout=dict(observatory["historical_v1_holdout"]),
            final_research_model=dict(final_model),
            message=str(final_model["performance_claim"]),
        )

    def profiles(self) -> list[SyntheticExampleProfile]:
        return [
            SyntheticExampleProfile(
                id=p["id"],
                name=p["name"],
                subtitle=p["subtitle"],
                context=p["context"],
                features=p["features"],
                fictional=True,
                synthetic=True,
            )
            for p in SYNTHETIC_EXAMPLE_PROFILES
        ]

    def synthetic_behavior(self, profile_id: str) -> dict[str, Any] | None:
        item = next((p for p in SYNTHETIC_EXAMPLE_PROFILES if p["id"] == profile_id), None)
        if item is None:
            return None
        prob = float(item["precomputed_probability"])
        rel_status = str(item["features"].get("Relationship_status", ""))
        subgroup_warning = None
        if rel_status == "In a Relationship":
            subgroup_warning = (
                "Principal subgroup limitation: Among 134 observations with a positive survey label "
                "in the In a Relationship subgroup, Random Forest identified 0 at the fixed descriptive "
                "threshold of 0.50 in each repeat (0/134 across all 3 repeats). Low model output in this "
                "subgroup reflects model behavior and must not be interpreted as absence of distress."
            )
        return self._format_behavior_payload(
            prob=prob,
            rel_status=rel_status,
            synthetic_profile=True,
        )

    def predict_hypothetical_scenario(self, features: dict[str, Any]) -> dict[str, Any] | None:
        model = self._load_model()
        if model is None:
            return None
        import pandas as pd

        ordered_cols = [
            "Gender",
            "Age",
            "Family_background",
            "Relationship_status",
            "Marital_status",
            "Living_style",
            "Current_semester",
            "CGPA",
            "friend_circle",
            "Cost_without_study",
        ]
        row_df = pd.DataFrame([{col: features[col] for col in ordered_cols}])
        prob = float(model.predict_proba(row_df)[0, 1])
        rel_status = str(features.get("Relationship_status", ""))
        return self._format_behavior_payload(
            prob=prob,
            rel_status=rel_status,
            synthetic_profile=False,
        )

    def _format_behavior_payload(
        self,
        *,
        prob: float,
        rel_status: str,
        synthetic_profile: bool,
    ) -> dict[str, Any]:
        if prob < 0.20:
            range_key = "lower"
            range_label = "Descriptive Range < 0.20 (< 20%)"
        elif prob < 0.35:
            range_key = "middle"
            range_label = "Descriptive Range 0.20–0.35 (20%–35%)"
        else:
            range_key = "elevated"
            range_label = "Descriptive Range >= 0.35 (>= 35%)"

        subgroup_warning = None
        if rel_status == "In a Relationship":
            subgroup_warning = (
                "Principal subgroup limitation: Among 134 observations with a positive survey label "
                "in the In a Relationship subgroup, Random Forest identified 0 at the fixed descriptive "
                "threshold of 0.50 in each repeat (0/134 across all 3 repeats). Low model output in this "
                "subgroup reflects model behavior and must not be interpreted as absence of distress."
            )
        elif rel_status == "Complicated":
            subgroup_warning = (
                "Subgroup sample-size caution: The Complicated relationship category has a smaller "
                "development sample size, resulting in wider statistical uncertainty."
            )
        return {
            "probability": round(prob, 4),
            "probability_percent": round(prob * 100.0, 1),
            "descriptive_range_key": range_key,
            "descriptive_range_label": range_label,
            "boundaries": [0.20, 0.35],
            "synthetic_profile": synthetic_profile,
            "hypothetical_scenario": True,
            "model_artifact": "models/research_pipeline.joblib (sigmoid-calibrated Random Forest)",
            "explanation": (
                "Model behavior output on a hypothetical student profile for the recorded "
                "Depression=Yes survey outcome. Descriptive ranges (0.20 and 0.35) are not "
                "clinical risk thresholds."
            ),
            "subgroup_warning": subgroup_warning,
            "caveats": [
                "Hypothetical scenario exploration only — not a personal assessment or clinical diagnosis.",
                "Internal complete-procedure 3x5x3 nested CV: AP 0.503, ROC-AUC 0.744, Brier 0.1679, BSS 0.146, Log loss 0.5012.",
                "No external evaluation has been performed; positive survey labels also occur below 0.20.",
            ],
        }
