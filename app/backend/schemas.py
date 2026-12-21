from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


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


class HypotheticalScenarioInput(BaseModel):
    Gender: Literal["Female", "Male"]
    Age: int = Field(ge=15, le=100)
    Family_background: Literal["Lower Middle class", "Middle class", "Rich class"]
    Relationship_status: Literal["Single", "In a Relationship", "Complicated"]
    Marital_status: Literal["Unmarried", "Married", "Separated"]
    Living_style: Literal["Bachelor", "Family"]
    Current_semester: int = Field(ge=0, le=13)
    CGPA: float = Field(ge=0.0, le=4.0)
    friend_circle: Literal["No", "Yes"]
    Cost_without_study: float = Field(ge=0.0, le=500000.0, allow_inf_nan=False)


class SyntheticBehaviorRequest(BaseModel):
    profile_id: str | None = Field(default=None, min_length=1, max_length=64)
    features: HypotheticalScenarioInput | None = None

    @model_validator(mode="after")
    def require_profile_or_features(self) -> "SyntheticBehaviorRequest":
        if self.profile_id is None and self.features is None:
            raise ValueError("Either profile_id or features must be provided.")
        return self


class SyntheticBehaviorResponse(BaseModel):
    status: str = "synthetic_model_behavior"
    inference_enabled: bool = True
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
    inference_enabled: bool = True
    screening_mode: str = "hypothetical_behavior_explorer"
    probability_boundaries: list[float] = Field(default_factory=lambda: [0.20, 0.35])
    metrics: dict[str, float] = Field(default_factory=dict)
    candidate_rf_metrics: dict[str, float] = Field(default_factory=dict)
    historical_v1_holdout: dict[str, Any] = Field(default_factory=dict)
    final_research_model: dict[str, Any] = Field(default_factory=dict)
    message: str
