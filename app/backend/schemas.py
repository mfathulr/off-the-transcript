from typing import Any, Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"] = "ok"
    service: str = "off-the-transcript-api"
    research_status: str = "canonical_aggregate_only"


class ResearchStatus(BaseModel):
    status: str = "canonical_aggregate_only"
    source: str = "canonical_research_export"
    schema_version: str | None = None
    message: str
    dataset_connected: bool = True
    findings_available: bool = True
    validated_model_available: bool = False
    external_validation_performed: bool = False


class ResearchObservatoryResponse(BaseModel):
    status: str = "canonical_aggregate_only"
    provenance: dict[str, Any]
    observatory: dict[str, Any]


class SyntheticExampleProfile(BaseModel):
    id: str
    name: str
    subtitle: str
    context: dict[str, str]
    features: dict[str, Any] = Field(default_factory=dict)
    fictional: Literal[True] = True
    synthetic: Literal[True] = True


class DemoProfilesResponse(BaseModel):
    notice: str
    profiles: list[SyntheticExampleProfile]


class SyntheticBehaviorRequest(BaseModel):
    profile_id: str = Field(..., min_length=1, max_length=64)


class SyntheticBehaviorResponse(BaseModel):
    status: str = "synthetic_model_behavior"
    inference_enabled: bool = False
    personalized_screening_enabled: Literal[False] = False
    clinical_diagnosis: Literal[False] = False
    prediction: dict[str, Any] | None = None
    profile_id: str | None = None
    message: str


class ModelMetadata(BaseModel):
    status: str = "canonical_research_artifact"
    model_name: str = "Regularized Random Forest with sigmoid calibration (10 baseline predictors)"
    version: str | None = None
    validated: bool = False
    external_validation_performed: bool = False
    inference_enabled: bool = False
    screening_mode: str = "synthetic_behavior_examples_only"
    probability_boundaries: list[float] = Field(default_factory=lambda: [0.20, 0.35])
    metrics: dict[str, float] = Field(default_factory=dict)
    candidate_rf_metrics: dict[str, float] = Field(default_factory=dict)
    historical_v1_holdout: dict[str, Any] = Field(default_factory=dict)
    final_research_model: dict[str, Any] = Field(default_factory=dict)
    message: str
