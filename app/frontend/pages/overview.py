"""Page 1 — Overview: compact top-aligned hero, context preview, KPI strip, and full-width data table."""

from __future__ import annotations

from typing import Any

from nicegui import ui

from frontend.api import api_get
from frontend.charts import preview_figure
from frontend.components.cards import (
    card_heading,
    insight_card,
    kpi_card,
    make_aggrid,
    section_header,
    semantic_heading,
)
from frontend.components.notices import non_clinical_banner
from frontend.content.strings import NON_CAUSAL_FINDING_OVERRIDES, OVERVIEW_COPY
from frontend.layouts.app_shell import app_shell


def _context_preview_rows(overview_res: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Build verified tabular companion rows matching the Overview hero chart from API aggregates."""
    if not overview_res:
        return []
    ds = overview_res.get("dataset_overview", {})
    rel_fc = (overview_res.get("interactions") or {}).get("relationship_friend_circle", {}).get("rows", [])
    wanted = [
        ("Single", "No", "Single · No friend circle"),
        ("Single", "Yes", "Single · Has friend circle"),
        ("In a Relationship", "No", "In a Relationship · No friend circle"),
        ("In a Relationship", "Yes", "In a Relationship · Has friend circle"),
    ]
    rows: list[dict[str, Any]] = []
    lookup = {(r.get("row"), r.get("col")): r for r in rel_fc}
    for rel_key, fc_key, label in wanted:
        cell = lookup.get((rel_key, fc_key))
        if cell:
            rows.append(
                {
                    "Stratum": label,
                    "Sample Size (n)": int(cell["n"]),
                    "Yes Count": int(cell["yes_n"]),
                    "Rate (%)": round(float(cell["yes_rate_percent"]), 1),
                    "95% Wilson CI (%)": str(cell.get("wilson_95_percent") or "-"),
                }
            )
    if ds.get("train_rows"):
        rows.insert(
            2 if len(rows) >= 2 else len(rows),
            {
                "Stratum": "Train overall baseline",
                "Sample Size (n)": int(ds["train_rows"]),
                "Yes Count": int(ds.get("train_yes_count", 0)),
                "Rate (%)": round(float(ds.get("train_yes_rate_percent", 26.9)), 1),
                "95% Wilson CI (%)": "Train reference",
            },
        )
    return rows


async def render_overview_page() -> None:
    status, _ = await api_get("/api/analytics/status")
    overview_res, _ = await api_get("/api/analytics/overview")
    findings_res, _ = await api_get("/api/analytics/findings")

    connected = bool(status and status.get("findings_available"))
    ds = (overview_res or {}).get("dataset_overview", {})
    key_findings = (findings_res or {}).get("key_findings", [])
    preview_table_rows = _context_preview_rows(overview_res)

    with app_shell("/"):
        # Hero split: top-aligned editorial copy + compact context chart (fits cleanly inside 1440x900)
        with ui.element("div").classes("v2-hero-grid"):
            with ui.column().classes("justify-start gap-3 q-pt-xs"):
                ui.label(OVERVIEW_COPY["eyebrow"]).classes("v2-eyebrow")
                semantic_heading("h1", OVERVIEW_COPY["hero_title"], "v2-hero-title")
                ui.label(OVERVIEW_COPY["hero_desc"]).classes("v2-lead")
                with ui.row().classes("items-center gap-3 q-pt-xs flex-wrap"):
                    ui.button(
                        OVERVIEW_COPY["primary_cta"],
                        on_click=lambda: ui.navigate.to("/screening"),
                        icon="tune",
                    ).classes("v2-btn-primary")
                    ui.button(
                        OVERVIEW_COPY["secondary_cta"],
                        on_click=lambda: ui.navigate.to("/findings"),
                        icon="arrow_forward",
                    ).classes("v2-btn-secondary")
                with ui.row().classes("items-center gap-2 flex-wrap"):
                    ui.label("Verified Artifacts Connected" if connected else "Fallback Demo Mode").classes("v2-pill v2-pill-neutral")
                    ui.label("Non-clinical educational demonstration").classes("v2-meta")

            with ui.card().classes("v2-card p-5 min-w-0"):
                ui.label("OBSERVED CONTEXT GRADIENT (TRAIN SPLIT, n=3,571)").classes("v2-eyebrow")
                card_heading("Recorded rates diverge across social strata.", level=2)
                ui.label(
                    "Observed Depression=Yes prevalence spans 8.6% to 44.5% across relationship and friend-circle strata in training data."
                ).classes("v2-body q-mt-xs")
                with ui.element("div").classes("v2-chart-box w-full q-mt-xs"):
                    ui.plotly(preview_figure()).classes("w-full")

        # Horizontal KPI Row (visible alongside hero on 1440x900 desktop)
        ui.element("div").classes("q-mt-md")
        with ui.element("div").classes("v2-grid-4"):
            kpi_card(
                "SURVEY RESPONDENTS",
                f"{ds.get('full_rows', 4464):,}",
                f"{ds.get('train_rows', 3571):,} train / {ds.get('test_rows', 893):,} holdout split",
            )
            kpi_card(
                "SUPERVISED FAMILIES",
                "8",
                "Logistic, RF, CatBoost, XGBoost, ET, HistGB, SVC, MLP",
            )
            kpi_card(
                "CLUSTERING METHODS",
                "9",
                "Centroid, GMM, Hierarchical/Gower, Spectral, Density",
            )
            kpi_card(
                "SCORE BANDS",
                "3 Zones",
                "Lower (<0.20), Gray (0.20-0.35), Elevated (>=0.35)",
            )

        # Collapsible full-width data table beneath KPI row (never distorts hero proportions)
        if preview_table_rows:
            with ui.expansion(
                "View context gradient data table (sample sizes & 95% Wilson CIs)",
                icon="table_chart",
            ).classes("w-full bg-[#EDF1EC] rounded-xl px-4 q-mt-md border border-[#DFE5DF]"):
                make_aggrid(
                    [
                        {"headerName": "Context Stratum", "field": "Stratum", "minWidth": 210},
                        {"headerName": "Sample (n)", "field": "Sample Size (n)", "minWidth": 115},
                        {"headerName": "Yes Count", "field": "Yes Count", "minWidth": 110},
                        {"headerName": "Rate (%)", "field": "Rate (%)", "minWidth": 105},
                        {"headerName": "95% Wilson CI (%)", "field": "95% Wilson CI (%)", "minWidth": 150},
                    ],
                    preview_table_rows,
                    height=255,
                )

        # Non-clinical disclosure banner
        ui.element("div").classes("q-mt-md")
        non_clinical_banner(OVERVIEW_COPY["notice"])

        # Selected Research Findings (with non-causal presentation normalization)
        section_header(
            "SELECTED EVIDENCE",
            "Academic vs. social context in focus.",
            "Every claim reflects observational associations in the 3,571-row training cohort with 95% Wilson intervals.",
        )
        if key_findings:
            with ui.element("div").classes("v2-grid-2"):
                for item in key_findings:
                    override = NON_CAUSAL_FINDING_OVERRIDES.get(str(item.get("id", "")), {})
                    insight_card(
                        override.get("kicker", item["kicker"]),
                        override.get("title", item["title"]),
                        override.get("summary", item["summary"]),
                    )

        # Brief Pipeline & Technical Navigation
        section_header(
            "EXPLORE FURTHER",
            "Reproducible research journey (Notebooks 00-05).",
            "Follow the pipeline from strict leakage controls to model explainability and fairness checks.",
        )
        with ui.element("div").classes("v2-grid-3"):
            with ui.card().classes("v2-card p-5"):
                ui.label("STEP 1 · NB 00-01").classes("v2-eyebrow")
                card_heading("Audit & Exploratory Statistics", level=3, classes="font-semibold text-[16px] text-[#183F3B] q-mt-xs m-0")
                ui.label("Excluded Health_condition for target leakage and resolved gender-relationship confounding.").classes("v2-body q-mt-xs")
                ui.link("Open Data Explorer ->", "/explore").classes("text-[13px] font-semibold text-[#214E44] q-mt-sm inline-block no-underline hover:underline")
            with ui.card().classes("v2-card p-5"):
                ui.label("STEP 2 · NB 02-04").classes("v2-eyebrow")
                card_heading("Benchmarking & Subgroup Fairness", level=3, classes="font-semibold text-[16px] text-[#183F3B] q-mt-xs m-0")
                ui.label("Evaluated Random Forest (holdout ROC-AUC 0.7346, Brier 0.1715) and surfaced a 6.1% sensitivity blind spot.").classes("v2-body q-mt-xs")
                ui.link("Open Model Observatory ->", "/observatory").classes("text-[13px] font-semibold text-[#214E44] q-mt-sm inline-block no-underline hover:underline")
            with ui.card().classes("v2-card p-5"):
                ui.label("STEP 3 · NB 05 & GUARDRAILS").classes("v2-eyebrow")
                card_heading("Archetypes & Responsible AI", level=3, classes="font-semibold text-[16px] text-[#183F3B] q-mt-xs m-0")
                ui.label("Identified 3 student context clusters and framed strict non-clinical intended-use boundaries.").classes("v2-body q-mt-xs")
                ui.link("Read Responsible AI ->", "/responsible-ai").classes("text-[13px] font-semibold text-[#214E44] q-mt-sm inline-block no-underline hover:underline")
