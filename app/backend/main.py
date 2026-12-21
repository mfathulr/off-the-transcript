import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.data_access import ResearchDataAccess
from backend.schemas import (
    DemoProfilesResponse,
    HealthResponse,
    ModelMetadata,
    ResearchObservatoryResponse,
    ResearchStatus,
    SyntheticBehaviorRequest,
    SyntheticBehaviorResponse,
)

app = FastAPI(
    title="Off the Transcript API",
    summary="Aggregate-only research observatory API backed by the canonical research export",
    description=(
        "Read-only research observatory API serving verified aggregate findings from "
        "data/research/observatory.json and predefined synthetic model-behavior examples. "
        "Personalized clinical prediction and arbitrary feature inference are disabled."
    ),
    version="2.0.0",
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
    return HealthResponse(
        status="ok" if status.dataset_connected else "degraded",
        research_status=status.status,
    )


@app.get("/api/research/status", response_model=ResearchStatus, tags=["research"])
@app.get("/api/analytics/status", response_model=ResearchStatus, tags=["research"])
def research_status() -> ResearchStatus:
    return data_access.research_status()


@app.get("/api/research/observatory", response_model=ResearchObservatoryResponse, tags=["research"])
def research_observatory() -> ResearchObservatoryResponse:
    observatory, manifest, error = data_access.observatory_payload()
    if observatory is None or manifest is None:
        raise HTTPException(
            status_code=503,
            detail=error or "Canonical research observatory export is unavailable or incompatible.",
        )
    return ResearchObservatoryResponse(
        status="canonical_aggregate_only",
        provenance={
            "schema_version": manifest["schema_version"],
            "export_sha256": manifest["export_sha256"],
            "final_model_sha256": manifest["final_model_sha256"],
            "holdout_evaluated_in_v2": manifest["holdout_evaluated_in_v2"],
            "baseline_files_verified": manifest["baseline_files_verified"],
        },
        observatory=observatory,
    )


@app.get("/api/models/metadata", response_model=ModelMetadata, tags=["models"])
def model_metadata() -> ModelMetadata:
    return data_access.model_metadata()


@app.get("/api/demo/profiles", response_model=DemoProfilesResponse, tags=["examples"])
def demo_profiles() -> DemoProfilesResponse:
    return DemoProfilesResponse(
        notice=(
            "Predefined synthetic example profiles only. They are not real research observations "
            "and must not be used for personal screening or clinical assessment."
        ),
        profiles=data_access.profiles(),
    )


@app.post("/api/demo/behavior", response_model=SyntheticBehaviorResponse, tags=["examples"])
def demo_behavior(req: SyntheticBehaviorRequest) -> SyntheticBehaviorResponse:
    if req.features is not None:
        result = data_access.predict_hypothetical_scenario(req.features.model_dump())
        if result is None:
            raise HTTPException(
                status_code=503,
                detail="Canonical research model artifact is currently unavailable.",
            )
        return SyntheticBehaviorResponse(
            status="hypothetical_model_behavior",
            inference_enabled=True,
            personalized_screening_enabled=False,
            clinical_diagnosis=False,
            prediction=result,
            profile_id=req.profile_id or "custom_hypothetical",
            message=(
                "Model behavior output on a hypothetical scenario for the recorded survey outcome "
                "(educational research demonstration only; not a clinical assessment)."
            ),
        )

    assert req.profile_id is not None
    result = data_access.synthetic_behavior(req.profile_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Predefined synthetic example profile not found.")

    return SyntheticBehaviorResponse(
        status="synthetic_model_behavior",
        inference_enabled=True,
        personalized_screening_enabled=False,
        clinical_diagnosis=False,
        prediction=result,
        profile_id=req.profile_id,
        message=(
            "Model behavior example on a predefined synthetic profile for the recorded survey outcome "
            "(non-clinical research demonstration only)."
        ),
    )
