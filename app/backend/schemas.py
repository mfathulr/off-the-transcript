from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from backend.currency import MAX_COST_BDT, SupportedCurrency, convert_living_cost_to_bdt


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: str = "off-the-transcript-api"
    research_status: str = "notebook_verified_aggregate_only"


class ResearchStatus(BaseModel):
    status: str = "notebook_verified_aggregate_only"
    source: str = "notebook_aggregates"
    message: str
    dataset_connected: bool = True
    findings_available: bool = True
    validated_model_available: bool = False


class DemoPoint(BaseModel):
    label: str
    value: float = Field(ge=0)
    count: int | None = None
    yes_count: int | None = None
    yes_rate_percent: float | None = None
    wilson_95_percent: str | None = None


class DemoDistribution(BaseModel):
    key: str
    title: str
    description: str
    points: list[DemoPoint]
    unit: str = "Depression=Yes rate (%)"
    source: str = "notebook_aggregates"


class InteractionCell(BaseModel):
    row: str
    col: str
    n: int
    yes_n: int
    yes_rate_percent: float
    wilson_95_percent: str


class InteractionMatrix(BaseModel):
    title: str
    description: str
    rows: list[InteractionCell]


class AnalyticsResponse(BaseModel):
    research_status: ResearchStatus
    notice: str
    caveats: list[str] = Field(default_factory=list)
    dataset_overview: dict[str, Any] = Field(default_factory=dict)
    distributions: list[DemoDistribution]
    interactions: dict[str, InteractionMatrix] = Field(default_factory=dict)


class OddsRatioTerm(BaseModel):
    term: str
    adjusted_odds_ratio: float
    ci_95_low: float
    ci_95_high: float
    p_value_robust: float


class InteractionLRTResult(BaseModel):
    interaction_pair: str
    dof: int
    likelihood_ratio: float
    p_value_holm: float
    supported_at_0_05: bool


class FindingCard(BaseModel):
    id: str
    kicker: str
    title: str
    summary: str


class AnalyticsFindingsResponse(BaseModel):
    research_status: ResearchStatus
    scope: str
    caveats: list[str]
    key_findings: list[FindingCard]
    adjusted_odds_ratios: list[OddsRatioTerm]
    interaction_lrt: list[InteractionLRTResult]
    clusters: list[dict[str, Any]] = Field(default_factory=list)


class DemoProfile(BaseModel):
    id: str
    name: str
    subtitle: str
    context: dict[str, str]
    features: dict[str, Any] = Field(default_factory=dict)
    fictional: Literal[True] = True


class DemoProfilesResponse(BaseModel):
    notice: str
    profiles: list[DemoProfile]


class ScreeningInput(BaseModel):
    Gender: Literal["Female", "Male"]
    Age: int = Field(ge=15, le=100)
    Family_background: Literal["Lower Middle class", "Middle class", "Rich class"]
    Relationship_status: Literal["Single", "In a Relationship", "Complicated"]
    Marital_status: Literal["Unmarried", "Married", "Separated"]
    Living_style: Literal["Bachelor", "Family"]
    Current_semester: int = Field(ge=0, le=13)
    CGPA: float = Field(ge=0.0, le=4.0)
    friend_circle: Literal["No", "Yes"]
    Cost_currency: SupportedCurrency = "BDT"
    Cost_without_study: float = Field(ge=0.0)

    @model_validator(mode="after")
    def validate_converted_living_cost(self) -> "ScreeningInput":
        converted_bdt, _ = convert_living_cost_to_bdt(self.Cost_without_study, self.Cost_currency)
        if not (0.0 <= converted_bdt <= MAX_COST_BDT):
            raise ValueError(
                f"Converted monthly living cost ({converted_bdt:,.2f} BDT from {self.Cost_without_study:g} {self.Cost_currency}) "
                f"must be between 0 and {int(MAX_COST_BDT):,} BDT."
            )
        return self


class DemoInferenceRequest(BaseModel):
    profile_id: str | None = Field(default=None, min_length=1, max_length=40)
    features: ScreeningInput | None = None

    @model_validator(mode="after")
    def require_profile_or_features(self) -> "DemoInferenceRequest":
        if self.profile_id is None and self.features is None:
            raise ValueError("Either profile_id or features must be provided.")
        return self


class DemoInferenceResponse(BaseModel):
    status: str = "probabilistic_screening"
    inference_enabled: bool = True
    clinical_diagnosis: Literal[False] = False
    prediction: dict[str, Any] | None = None
    profile_id: str | None = None
    message: str


class ModelMetadata(BaseModel):
    status: str = "probabilistic_3_zone_screening"
    model_name: str = "Tuned Random Forest (uncalibrated, 10 baseline predictors)"
    version: str | None = None
    validated: bool = False
    inference_enabled: bool = False
    screening_mode: str = "probabilistic_3_zone"
    frozen_threshold: float | None = None
    probability_range_holdout: str | None = None
    metrics: dict[str, float] = Field(default_factory=dict)
    risk_bands: dict[str, Any] = Field(default_factory=dict)
    message: str


class ExperimentList(BaseModel):
    status: str = "notebook_verified_aggregate_only"
    experiments: list[dict[str, Any]] = Field(default_factory=list)
    repeated_cv: list[dict[str, Any]] = Field(default_factory=list)
    oof_threshold_comparison: list[dict[str, Any]] = Field(default_factory=list)
    permutation_importance: list[dict[str, Any]] = Field(default_factory=list)
    treeshap_importance: list[dict[str, Any]] = Field(default_factory=list)
    subgroup_audits: list[dict[str, Any]] = Field(default_factory=list)
    two_way_audits: list[dict[str, Any]] = Field(default_factory=list)
    eda_bridged_experiments: dict[str, Any] = Field(default_factory=dict)
    cv_overfitting_audit: dict[str, Any] = Field(default_factory=dict)
    learning_curves: list[dict[str, Any]] = Field(default_factory=list)
    overfit_root_cause: dict[str, Any] = Field(default_factory=dict)
    clustering: dict[str, Any] = Field(default_factory=dict)
    message: str
