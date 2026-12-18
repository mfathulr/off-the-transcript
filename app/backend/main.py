import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.currency import list_supported_currencies
from backend.data_access import ResearchDataAccess
from backend.schemas import (
    AnalyticsFindingsResponse,
    AnalyticsResponse,
    DemoInferenceRequest,
    DemoInferenceResponse,
    DemoProfilesResponse,
    ExperimentList,
    HealthResponse,
    ModelMetadata,
    ResearchStatus,
)

app = FastAPI(
    title="Off the Transcript API",
    summary="Research and model-demo API backed by aggregate notebook outputs",
    description=(
        "Educational research & non-clinical probabilistic risk screening API backed by reviewed "
        "notebook exports (00-05) and the frozen Random Forest probability estimator."
    ),
    version="0.2.0",
)

_default_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
]
_extra_origins = [
    o.strip()
    for o in os.getenv("CORS_ALLOW_ORIGINS", "").split(",")
    if o.strip()
]
_origin_regex = os.getenv("CORS_ALLOW_ORIGIN_REGEX", "").strip() or None

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(dict.fromkeys(_default_origins + _extra_origins)),
    allow_origin_regex=_origin_regex,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

data_access = ResearchDataAccess()


@app.get("/api/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    status = data_access.research_status()
    return HealthResponse(research_status=status.status)


@app.get("/api/analytics/status", response_model=ResearchStatus, tags=["analytics"])
def analytics_status() -> ResearchStatus:
    return data_access.research_status()


@app.get("/api/analytics/overview", response_model=AnalyticsResponse, tags=["analytics"])
def analytics_overview() -> AnalyticsResponse:
    return AnalyticsResponse(
        research_status=data_access.research_status(),
        notice=data_access.analytics_notice(),
        caveats=data_access.analytics_caveats(),
        dataset_overview=data_access.dataset_overview(),
        distributions=data_access.distributions(),
        interactions=data_access.interactions(),
    )


@app.get("/api/analytics/findings", response_model=AnalyticsFindingsResponse, tags=["analytics"])
def analytics_findings() -> AnalyticsFindingsResponse:
    return data_access.findings()


@app.get("/api/demo/profiles", response_model=DemoProfilesResponse, tags=["demo"])
def demo_profiles() -> DemoProfilesResponse:
    return DemoProfilesResponse(
        notice="Fictional profiles only. They do not represent real students.",
        profiles=data_access.profiles(),
    )


@app.get("/api/demo/currencies", tags=["demo"])
def demo_currencies() -> dict[str, object]:
    return {
        "base_currency": "BDT",
        "notice": "Indicative deterministic reference FX rates converted server-side to BDT before frozen model scoring.",
        "currencies": list_supported_currencies(),
    }


@app.post("/api/demo/inference", response_model=DemoInferenceResponse, tags=["demo"])
def demo_inference(request: DemoInferenceRequest) -> DemoInferenceResponse:
    metadata = data_access.model_metadata()
    if request.features is not None:
        features_dict = request.features.model_dump()
        profile_id = request.profile_id or "custom_input"
    else:
        assert request.profile_id is not None
        profile = data_access.profile(request.profile_id)
        if profile is None:
            raise HTTPException(status_code=404, detail="Fictional demo profile not found.")
        features_dict = dict(profile.features)
        features_dict.setdefault("Cost_currency", "BDT")
        profile_id = profile.id

    prediction = data_access.predict_screening(features_dict) if features_dict else None
    if prediction is None:
        return DemoInferenceResponse(
            status="disabled",
            inference_enabled=False,
            clinical_diagnosis=False,
            prediction=None,
            profile_id=profile_id,
            message=f"Model artifact unavailable for screening. {metadata.message}",
        )
    return DemoInferenceResponse(
        status="probabilistic_screening",
        inference_enabled=True,
        clinical_diagnosis=False,
        prediction=prediction,
        profile_id=profile_id,
        message=(
            "Probabilistic 3-zone screening estimate generated (non-clinical triage only; "
            "moderate scores in the 20%-35% gray zone indicate overlap uncertainty)."
        ),
    )


@app.get("/api/models/metadata", response_model=ModelMetadata, tags=["models"])
def model_metadata() -> ModelMetadata:
    return data_access.model_metadata()


@app.get("/api/models/experiments", response_model=ExperimentList, tags=["models"])
def model_experiments() -> ExperimentList:
    return data_access.experiments()
