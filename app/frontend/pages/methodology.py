"""Page 7 — Methodology & Architecture: responsive semantic diagrams, pipeline matrix, and verified provenance."""

from __future__ import annotations

from nicegui import ui

from frontend.api import api_get
from frontend.components.cards import card_heading, make_aggrid, page_header
from frontend.components.notices import error_banner
from frontend.content.strings import METHODOLOGY_COPY
from frontend.layouts.app_shell import app_shell

PIPELINE_STAGES: list[dict[str, str]] = [
    {
        "step": "01 · NB 00",
        "title": "Data Preparation & Holdout Split",
        "detail": "Audits 4,464 raw records, locks 80/20 stratified split (3,571 train / 893 holdout), and excludes Health_condition & Home_division.",
        "variant": "accent",
    },
    {
        "step": "02 · NB 01",
        "title": "Exploratory & Statistical Analysis",
        "detail": "Computes train-only distributions with 95% Wilson CIs, multivariate HC3 GLM odds ratios, and Holm-Bonferroni LRTs.",
        "variant": "accent",
    },
    {
        "step": "03 · NB 02-03",
        "title": "ML Experiments & Evaluation",
        "detail": "Benchmarks 8 model families (Repeated CV & 5x3 Nested CV), freezes Random Forest (@0.29 ref), and defines 3 score bands.",
        "variant": "default",
    },
    {
        "step": "04 · NB 04",
        "title": "Explainability & Fairness Audits",
        "detail": "Runs permutation importance, TreeSHAP (n=1,000), and 1-way / 2-way subgroup sensitivity audits.",
        "variant": "default",
    },
    {
        "step": "05 · NB 05",
        "title": "Unsupervised Clustering",
        "detail": "Benchmarks 9 clustering algorithms across centroid, density, distribution, spectral, and Gower families (KMeans K=3).",
        "variant": "warm",
    },
    {
        "step": "06 · Exports",
        "title": "Frozen Research Artifacts",
        "detail": "Freezes aggregate JSON exports, split manifests, and the joblib preprocessing + classifier pipeline.",
        "variant": "accent",
    },
    {
        "step": "07 · Web App",
        "title": "Application Integration",
        "detail": "Serves verified read-only research artifacts and stateless simulation scores over FastAPI -> NiceGUI V2.",
        "variant": "accent",
    },
]

SYSTEM_LAYERS: list[dict[str, str]] = [
    {
        "badge": "PRESENTATION",
        "name": "NiceGUI V2 Frontend",
        "role": "Editorial UI, Plotly, ECharts, AG Grid, and non-clinical warnings.",
    },
    {
        "badge": "HTTP CLIENT",
        "name": "Server-Side API Client (frontend.api)",
        "role": "Async httpx calls with explicit error & loading handling; zero browser storage.",
    },
    {
        "badge": "API LAYER",
        "name": "FastAPI REST Backend",
        "role": "Pydantic schema validation, ephemeral inference, and aggregate endpoints.",
    },
    {
        "badge": "BOUNDARY",
        "name": "ResearchDataAccess Adapter",
        "role": "Decouples API routes from file I/O with synthetic fallback support.",
    },
    {
        "badge": "EXPORTS",
        "name": "Verified JSON Exports",
        "role": "eda_aggregates.json & model_observatory.json from notebooks 00-05.",
    },
    {
        "badge": "MODEL",
        "name": "Frozen RF Pipeline (.joblib)",
        "role": "Read-only preprocessing + Scikit-learn classifier weights.",
    },
]

VERIFIED_PROVENANCE_ARTIFACTS: list[dict[str, str]] = [
    {
        "path": "app/backend/data/eda_aggregates.json",
        "Artifact": "app/backend/data/eda_aggregates.json",
        "Role": "Verified univariate rates, 95% Wilson CIs, 2-way interactions, HC3 GLM ORs, and Holm LRTs.",
    },
    {
        "path": "app/backend/data/model_observatory.json",
        "Artifact": "app/backend/data/model_observatory.json",
        "Role": "Pinned model metadata (cutoffs 0.20 / 0.29 / 0.35), CV benchmarks, learning curves, SHAP, fairness audits, and clustering.",
    },
    {
        "path": "data/processed/frozen_rf_pipeline.joblib",
        "Artifact": "data/processed/frozen_rf_pipeline.joblib",
        "Role": "Frozen Random Forest preprocessing + estimator pipeline used for stateless simulation.",
    },
    {
        "path": "data/processed/student_depression_split_manifest.json",
        "Artifact": "data/processed/student_depression_split_manifest.json",
        "Role": "Deterministic 80/20 stratified split manifest and SHA-256 dataset lock.",
    },
    {
        "path": "data/processed/frozen_oof_predictions.npz",
        "Artifact": "data/processed/frozen_oof_predictions.npz",
        "Role": "Frozen out-of-fold probabilities archived for reproducible threshold & subgroup evaluation.",
    },
]


def _render_flow_step(stage: dict[str, str]) -> None:
    variant_cls = {
        "accent": "v2-flow-step v2-flow-step-accent",
        "warm": "v2-flow-step v2-flow-step-warm",
    }.get(stage["variant"], "v2-flow-step")
    with ui.element("li").classes(variant_cls):
        ui.label(stage["step"]).classes("v2-flow-badge")
        ui.label(stage["title"]).classes("font-semibold text-[14px] text-[#183F3B]")
        ui.label(stage["detail"]).classes("text-[12px] leading-relaxed text-[#3F5049]")


def _render_process_flow(stages: list[dict[str, str]]) -> None:
    """Render two aligned pipeline rows with strictly directional inter-step arrows (-> desktop, ↓ mobile)."""
    with ui.column().classes("w-full gap-2 q-mt-sm"):
        with ui.element("ol").props('aria-label="Research pipeline stages 1 to 4"').classes("v2-flow-tier-4 m-0 p-0 list-none"):
            for idx, stage in enumerate(stages[:4]):
                _render_flow_step(stage)
                if idx < 3:
                    ui.label("->").props('aria-hidden="true"').classes("v2-arch-arrow")

        ui.label("↓ Continues to Stage 05 (Clustering & Exports)").props('aria-hidden="true"').classes(
            "v2-flow-connector-down text-[12px]"
        )

        with ui.element("ol").props('aria-label="Research pipeline stages 5 to 7"').classes("v2-flow-tier-3 m-0 p-0 list-none"):
            for idx, stage in enumerate(stages[4:]):
                _render_flow_step(stage)
                if idx < len(stages[4:]) - 1:
                    ui.label("->").props('aria-hidden="true"').classes("v2-arch-arrow")


def _render_architecture_diagram(layers: list[dict[str, str]]) -> None:
    """Render a responsive two-tier system architecture diagram with directional connectors."""
    with ui.column().classes("w-full gap-2 q-mt-sm"):
        with ui.element("div").classes("v2-arch-tier"):
            for i, node in enumerate(layers[:3]):
                with ui.element("div").classes("v2-flow-step v2-flow-step-accent"):
                    ui.label(node["badge"]).classes("v2-flow-badge")
                    ui.label(node["name"]).classes("font-semibold text-[14px] text-[#183F3B]")
                    ui.label(node["role"]).classes("text-[12px] leading-relaxed text-[#3F5049]")
                if i < 2:
                    ui.label("->").props('aria-hidden="true"').classes("v2-arch-arrow")

        ui.label("↓ Adapter reads verified exports & frozen model").props('aria-hidden="true"').classes(
            "v2-flow-connector-down text-[12px]"
        )

        with ui.element("div").classes("v2-arch-tier"):
            for i, node in enumerate(layers[3:]):
                with ui.element("div").classes("v2-flow-step v2-flow-step-accent"):
                    ui.label(node["badge"]).classes("v2-flow-badge")
                    ui.label(node["name"]).classes("font-semibold text-[14px] text-[#183F3B]")
                    ui.label(node["role"]).classes("text-[12px] leading-relaxed text-[#3F5049]")
                if i < 2:
                    ui.label("->").props('aria-hidden="true"').classes("v2-arch-arrow")


async def render_methodology_page(active_path: str = "/methodology") -> None:
    health, health_err = await api_get("/api/health")
    metadata, _ = await api_get("/api/models/metadata")

    with app_shell(active_path):
        page_header(
            METHODOLOGY_COPY["eyebrow"],
            METHODOLOGY_COPY["title"],
            METHODOLOGY_COPY["subtitle"],
        )

        with ui.tabs().classes("v2-tabs q-mt-sm") as tabs:
            t_pipeline = ui.tab("Research Pipeline")
            t_arch = ui.tab("System Architecture")
            t_repro = ui.tab("Reproducibility")

        with ui.tab_panels(tabs, value=t_pipeline).classes("w-full bg-transparent q-mt-md"):
            # Tab 1: Research Pipeline
            with ui.tab_panel(t_pipeline).classes("p-0"):
                with ui.card().classes("v2-card p-6 w-full min-w-0"):
                    ui.label("VERIFIED NOTEBOOK LINEAGE (NB 00 -> NB 05 -> FROZEN EXPORTS)").classes("v2-eyebrow")
                    card_heading("End-to-end separation between split isolation, statistical testing, modeling, and web serving.", level=2)
                    _render_process_flow(PIPELINE_STAGES)

                nb_rows = [
                    {"Notebook": "00 · Preparation & Audit", "Scope": "Full survey (n=4,464)", "Key Output": "80/20 stratified holdout lock; blocks Health_condition & Home_division."},
                    {"Notebook": "01 · EDA & Statistics", "Scope": "Train only (n=3,571)", "Key Output": "Wilson 95% CI strata, HC3 GLM odds ratios, Holm-Bonferroni interaction tests."},
                    {"Notebook": "02 · Benchmarking", "Scope": "Train CV (15 splits / 5x3)", "Key Output": "8 supervised families, learning curves, overfitting root-cause audit."},
                    {"Notebook": "03 · Holdout & 3-Zone", "Scope": "OOF & Holdout (n=893)", "Key Output": "Frozen Random Forest (@0.29 ref), 3 score bands (0.20 / 0.35)."},
                    {"Notebook": "04 · Explainability & Bias", "Scope": "Train / OOF / Holdout", "Key Output": "Permutation importance, TreeSHAP (n=1,000), 1-way & 2-way subgroup audits."},
                    {"Notebook": "05 · Unsupervised Clustering", "Scope": "Train (n=3,571)", "Key Output": "Benchmark of 9 clustering families; KMeans K=3 student archetypes."},
                ]
                with ui.card().classes("v2-card p-6 q-mt-md w-full min-w-0"):
                    ui.label("NOTEBOOK STAGE MATRIX").classes("v2-eyebrow")
                    card_heading("Notebook stage deliverables and split boundaries.", level=3)
                    make_aggrid(
                        [
                            {"headerName": "Notebook Stage", "field": "Notebook", "minWidth": 175, "wrapText": True, "autoHeight": True},
                            {"headerName": "Data Scope", "field": "Scope", "width": 155, "wrapText": True, "autoHeight": True},
                            {"headerName": "Verified Output", "field": "Key Output", "minWidth": 260, "wrapText": True, "autoHeight": True},
                        ],
                        nb_rows,
                        height=320,
                    )

            # Tab 2: System Architecture
            with ui.tab_panel(t_arch).classes("p-0"):
                with ui.card().classes("v2-card p-6 w-full min-w-0"):
                    ui.label("TWO-SERVICE APPLICATION TOPOLOGY").classes("v2-eyebrow")
                    card_heading("Decoupled NiceGUI interface, FastAPI REST contracts, and read-only research artifacts.", level=2)
                    _render_architecture_diagram(SYSTEM_LAYERS)

                with ui.card().classes("v2-card p-6 q-mt-md w-full min-w-0"):
                    card_heading("Technical API Health & Endpoint Contracts", level=3, classes="v2-eyebrow q-mb-sm")
                    with ui.expansion("Inspect live API health status & REST endpoints", icon="api").classes("w-full bg-[#EDF1EC] rounded-xl px-3"):
                        with ui.column().classes("w-full gap-3 py-2"):
                            if health_err or not health:
                                error_banner("Backend API status check failed", health_err or "API health endpoint unavailable.")
                            else:
                                with ui.row().classes("items-center gap-3 flex-wrap"):
                                    ui.label("API Connected").classes("v2-pill v2-pill-lower")
                                    ui.label(
                                        f"Service: {health.get('service')} · Status: {health.get('status')} · Research: {health.get('research_status')}"
                                    ).classes("v2-body")
                            endpoint_rows = [
                                {"Method": "GET", "Endpoint": "/api/health", "Purpose": "Backend liveness & research artifact readiness"},
                                {"Method": "GET", "Endpoint": "/api/analytics/overview", "Purpose": "Train-split distributions, 95% Wilson CI & 2-way interactions"},
                                {"Method": "GET", "Endpoint": "/api/analytics/findings", "Purpose": "HC3 Adjusted Odds Ratios, Holm LRT tests & caveats"},
                                {"Method": "GET", "Endpoint": "/api/models/metadata", "Purpose": "Holdout evaluation metrics, cutoffs & three-zone outcome rates"},
                                {"Method": "GET", "Endpoint": "/api/models/experiments", "Purpose": "CV benchmarks, learning curves, SHAP, fairness audits & clustering"},
                                {"Method": "GET", "Endpoint": "/api/demo/profiles", "Purpose": "Hypothetical non-identifying example presets"},
                                {"Method": "POST", "Endpoint": "/api/demo/inference", "Purpose": "Stateless three-zone score inference via frozen RF pipeline"},
                            ]
                            make_aggrid(
                                [
                                    {"headerName": "Method", "field": "Method", "width": 90},
                                    {"headerName": "Endpoint", "field": "Endpoint", "width": 220},
                                    {"headerName": "Contract Role", "field": "Purpose", "minWidth": 260, "wrapText": True, "autoHeight": True},
                                ],
                                endpoint_rows,
                                height=300,
                            )

            # Tab 3: Reproducibility
            with ui.tab_panel(t_repro).classes("p-0"):
                with ui.element("div").classes("v2-grid-2"):
                    with ui.card().classes("v2-card p-6 min-w-0"):
                        ui.label("ARTIFACT PROVENANCE").classes("v2-eyebrow")
                        card_heading("Verified repository exports powering this interface.", level=2)
                        version = (metadata or {}).get("version", "1.0.0")
                        prov_rows = [
                            {
                                "Artifact": row["Artifact"],
                                "Role": f"{row['Role']} (v{version})" if "joblib" in row["Artifact"] else row["Role"],
                            }
                            for row in VERIFIED_PROVENANCE_ARTIFACTS
                        ]
                        make_aggrid(
                            [
                                {"headerName": "Artifact Path", "field": "Artifact", "minWidth": 215, "wrapText": True, "autoHeight": True},
                                {"headerName": "Verified Responsibility", "field": "Role", "minWidth": 240, "wrapText": True, "autoHeight": True},
                            ],
                            prov_rows,
                            height=310,
                        )

                    with ui.card().classes("v2-card p-6 min-w-0"):
                        ui.label("TECHNOLOGY STACK & ENGINEERING PRINCIPLES").classes("v2-eyebrow")
                        card_heading("Preserved reproducibility & separation of concerns.", level=2)
                        with ui.column().classes("gap-2 q-mt-sm"):
                            for label, desc in [
                                ("Frontend UI:", "NiceGUI 2.x multipage application shell, locally hosted OFL Instrument Serif + DM Sans + JetBrains Mono."),
                                ("Visualizations:", "Plotly for statistical charts/Wilson heatmaps, Apache ECharts for benchmarks, AG Grid for inspectable tables, responsive CSS flows for architecture."),
                                ("API Backend:", "FastAPI + Pydantic v2 serving read-only frozen exports and stateless model inference."),
                                ("Privacy & Logging:", "Simulation profiles remain ephemeral in memory; neither the frontend nor backend writes request payloads to logs or browser storage."),
                            ]:
                                with ui.row().classes("items-start gap-2 no-wrap"):
                                    ui.label(label).classes("font-semibold text-[13px] text-[#183F3B] shrink-0")
                                    ui.label(desc).classes("v2-body")
