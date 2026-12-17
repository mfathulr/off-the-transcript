"""Page 3 — Data Explorer: verified training-split distributions, interactions, and unsupervised archetypes."""

from __future__ import annotations

from typing import Any

from nicegui import ui

from frontend.api import api_get
from frontend.charts import (
    cluster_figure,
    clustering_echart_options,
    distribution_figure,
    interaction_heatmap_figure,
)
from frontend.components.cards import card_heading, dispatch_chart_resize, kpi_card, make_aggrid, page_header
from frontend.components.notices import empty_banner, error_banner, non_clinical_banner, warning_callout
from frontend.content.strings import EXPLORER_COPY
from frontend.layouts.app_shell import app_shell


def _dist_table_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for p in payload.get("points", []):
        rows.append(
            {
                "Category": str(p.get("label", "")),
                "Sample n": int(p.get("count") or 0),
                "Depression=Yes": int(p.get("yes_count") or 0),
                "Observed Yes (%)": round(float(p.get("value") or 0.0), 1),
                "95% Wilson CI (%)": str(p.get("wilson_95_percent") or "-"),
            }
        )
    return rows


async def render_explorer_page(active_path: str = "/explore") -> None:
    overview_res, overview_err = await api_get("/api/analytics/overview")
    exp_res, exp_err = await api_get("/api/models/experiments")

    with app_shell(active_path):
        page_header(
            EXPLORER_COPY["eyebrow"],
            EXPLORER_COPY["title"],
            EXPLORER_COPY["subtitle"],
        )

        if overview_err or not overview_res:
            error_banner("Data Explorer API unavailable", overview_err or "Could not load overview analytics.")
            return

        non_clinical_banner(overview_res.get("notice") or "Descriptive patterns come strictly from the 3,571-row training split.")

        ds = overview_res.get("dataset_overview", {})
        distributions = overview_res.get("distributions", [])
        interactions = overview_res.get("interactions", {})
        clustering = (exp_res or {}).get("clustering", {}) if not exp_err else {}
        clusters = clustering.get("clusters", [])
        method_comparison = clustering.get("method_comparison", [])

        with ui.tabs().classes("v2-tabs q-mt-md") as tabs:
            t_overview = ui.tab("Dataset Overview")
            t_factors = ui.tab("Factor Explorer")
            t_interactions = ui.tab("Interactions")
            t_archetypes = ui.tab("Student Archetypes")

        with ui.tab_panels(tabs, value=t_overview, on_change=lambda _: dispatch_chart_resize()).classes("w-full bg-transparent q-mt-md"):
            # Tab 1: Dataset Overview
            with ui.tab_panel(t_overview).classes("p-0"):
                with ui.element("div").classes("v2-grid-4"):
                    kpi_card(
                        "TOTAL SURVEY",
                        f"{ds.get('full_rows', 4464):,}",
                        "0 missing rows · 0 exact duplicates removed",
                    )
                    kpi_card(
                        "TRAIN / HOLDOUT",
                        f"{ds.get('train_rows', 3571):,} / {ds.get('test_rows', 893):,}",
                        "80/20 stratified split locked before EDA",
                    )
                    kpi_card(
                        "TRAIN POSITIVE RATE",
                        f"{ds.get('train_yes_rate_percent', 26.9):.1f}%",
                        f"{ds.get('train_yes_count', 961):,} Yes vs {ds.get('train_no_count', 2610):,} No",
                    )
                    kpi_card(
                        "APPROVED PREDICTORS",
                        f"{ds.get('modeling_features_count', 10)}",
                        "2 columns excluded after leakage/bias audit",
                    )

                with ui.element("div").classes("v2-grid-2 q-mt-md"):
                    with ui.card().classes("v2-card p-6 min-w-0"):
                        ui.label("APPROVED MODELING PREDICTORS (10)").classes("v2-eyebrow")
                        card_heading("Baseline socio-academic inputs retained for modeling.", level=2)
                        predictor_rows = [
                            {"Feature": "Age", "Group": "Personal", "Type": "Numeric (15-100)"},
                            {"Feature": "Gender", "Group": "Personal", "Type": "Categorical (Female, Male)"},
                            {"Feature": "Family_background", "Group": "Personal", "Type": "Categorical (3 levels)"},
                            {"Feature": "Marital_status", "Group": "Personal", "Type": "Categorical (3 levels)"},
                            {"Feature": "CGPA", "Group": "Academic", "Type": "Numeric (0.00-4.00)"},
                            {"Feature": "Current_semester", "Group": "Academic", "Type": "Numeric (0-13)"},
                            {"Feature": "Relationship_status", "Group": "Social & Living", "Type": "Categorical (3 levels)"},
                            {"Feature": "friend_circle", "Group": "Social & Living", "Type": "Binary (Yes, No)"},
                            {"Feature": "Living_style", "Group": "Social & Living", "Type": "Categorical (Bachelor, Family)"},
                            {"Feature": "Cost_without_study", "Group": "Social & Living", "Type": "Numeric (BDT/month)"},
                        ]
                        make_aggrid(
                            [
                                {"headerName": "Feature", "field": "Feature", "minWidth": 150},
                                {"headerName": "Domain", "field": "Group", "width": 130},
                                {"headerName": "Format", "field": "Type", "minWidth": 160},
                            ],
                            predictor_rows,
                            height=340,
                        )

                    with ui.card().classes("v2-card p-6 min-w-0"):
                        ui.label("GOVERNANCE & EXCLUSIONS").classes("v2-eyebrow")
                        card_heading("Why two raw columns were blocked before modeling.", level=2)
                        ui.separator().classes("q-my-md bg-[#DFE5DF]")
                        with ui.column().classes("gap-4"):
                            warning_callout(
                                "Health_condition excluded — target leakage",
                                "Critical Health_condition responses carry 100.0% Depression=Yes (n=512; Abnormal 55.6%, n=692) in the survey, inflating linear/tree AUC to ~0.999 vs 0.735 without it. Kept out of supervised and clustering pipelines.",
                                icon="gpp_maybe",
                            )
                            with ui.card().classes("v2-card-muted p-4 w-full"):
                                ui.label("Home_division excluded — administrative & sparse proxy").classes("font-semibold text-[14px] text-[#183F3B]")
                                ui.label(
                                    "Excluded from predictive screening to reduce regional proxy bias and prevent sparse geographic overfitting across administrative divisions."
                                ).classes("v2-body q-mt-xs")
                            with ui.card().classes("v2-card-muted p-4 w-full"):
                                ui.label(f"Boundary-flagged records: {ds.get('boundary_flagged_train_rows', 37)} train rows").classes("font-semibold text-[14px] text-[#183F3B]")
                                ui.label(
                                    "Extreme boundary values (e.g., Age, Cost_without_study) were audited and preserved transparently without arbitrary post-hoc trimming."
                                ).classes("v2-body q-mt-xs")

            # Tab 2: Factor Explorer
            with ui.tab_panel(t_factors).classes("p-0"):
                if not distributions:
                    empty_banner("No distribution series available", "Overview analytics returned no categorical or quantile series.")
                else:
                    dist_map = {item["key"]: item for item in distributions}
                    with ui.card().classes("v2-card p-6 w-full min-w-0"):
                        with ui.row().classes("w-full items-end justify-between gap-4 flex-wrap"):
                            with ui.column().classes("gap-1"):
                                ui.label("UNIVARIATE STRATIFICATION (TRAIN n=3,571)").classes("v2-eyebrow")
                                card_heading("Compare Depression=Yes rates and 95% Wilson intervals.", level=2, classes="v2-section-title")
                            dist_select = ui.select(
                                options={item["key"]: item["title"] for item in distributions},
                                value=distributions[0]["key"],
                                label="Select survey variable",
                            ).classes("w-full sm:w-80")

                        dist_container = ui.column().classes("w-full q-mt-md gap-4")

                        def _render_factor(key: str | None) -> None:
                            selected = dist_map.get(key or distributions[0]["key"], distributions[0])
                            dist_container.clear()
                            with dist_container:
                                ui.label(selected.get("description", "")).classes("v2-body")
                                with ui.element("div").classes("v2-chart-box w-full"):
                                    ui.plotly(distribution_figure(selected)).classes("w-full")
                                if selected.get("key") == "health_condition_leakage":
                                    warning_callout(
                                        "Target leakage warning",
                                        "This distribution is shown strictly to document why Health_condition was excluded from the screening model.",
                                    )
                                table_rows = _dist_table_rows(selected)
                                if table_rows:
                                    with ui.expansion("Inspect exact category counts and 95% Wilson intervals", icon="table_chart").classes("w-full bg-[#EDF1EC] rounded-xl px-3"):
                                        make_aggrid(
                                            [
                                                {"headerName": "Category", "field": "Category", "minWidth": 150},
                                                {"headerName": "Sample n", "field": "Sample n", "width": 100},
                                                {"headerName": "Yes Count", "field": "Depression=Yes", "width": 110},
                                                {"headerName": "Observed Yes (%)", "field": "Observed Yes (%)", "width": 140},
                                                {"headerName": "95% Wilson CI (%)", "field": "95% Wilson CI (%)", "minWidth": 140},
                                            ],
                                            table_rows,
                                            height=min(320, 62 + 42 * len(table_rows)),
                                        )
                            dispatch_chart_resize()

                        dist_select.on_value_change(lambda e: _render_factor(e.value))
                        _render_factor(dist_select.value)

            # Tab 3: Interactions
            with ui.tab_panel(t_interactions).classes("p-0"):
                if not interactions:
                    empty_banner("No interaction matrices available", "Overview analytics returned no two-way interaction breakdowns.")
                else:
                    inter_keys = list(interactions.keys())
                    with ui.card().classes("v2-card p-6 w-full min-w-0"):
                        with ui.row().classes("w-full items-end justify-between gap-4 flex-wrap"):
                            with ui.column().classes("gap-1"):
                                ui.label("TWO-WAY STRATIFIED HEATMAPS").classes("v2-eyebrow")
                                card_heading("Inspect conditional associations and potential confounding.", level=2, classes="v2-section-title")
                            inter_select = ui.select(
                                options={k: interactions[k]["title"] for k in inter_keys},
                                value=inter_keys[0],
                                label="Select variable pair",
                            ).classes("w-full sm:w-80")

                        inter_container = ui.column().classes("w-full q-mt-md gap-4")

                        def _render_inter(ikey: str | None) -> None:
                            matrix = interactions.get(ikey or inter_keys[0], interactions[inter_keys[0]])
                            inter_container.clear()
                            with inter_container:
                                ui.label(matrix.get("description", "")).classes("v2-body")
                                with ui.element("div").classes("v2-chart-box w-full"):
                                    ui.plotly(interaction_heatmap_figure(matrix)).classes("w-full")
                                rows = matrix.get("rows", [])
                                if rows:
                                    grid_rows = [
                                        {
                                            "Stratum A": r["row"],
                                            "Stratum B": r["col"],
                                            "n": r["n"],
                                            "Yes Count": r["yes_n"],
                                            "Yes (%)": round(float(r["yes_rate_percent"]), 1),
                                            "95% Wilson CI (%)": r["wilson_95_percent"],
                                        }
                                        for r in rows
                                    ]
                                    with ui.expansion("Inspect subgroup matrix cells and Wilson intervals", icon="grid_on").classes("w-full bg-[#EDF1EC] rounded-xl px-3"):
                                        make_aggrid(
                                            [
                                                {"headerName": "Row", "field": "Stratum A", "minWidth": 130},
                                                {"headerName": "Column", "field": "Stratum B", "minWidth": 130},
                                                {"headerName": "n", "field": "n", "width": 85},
                                                {"headerName": "Yes", "field": "Yes Count", "width": 85},
                                                {"headerName": "Yes (%)", "field": "Yes (%)", "width": 100},
                                                {"headerName": "95% Wilson CI", "field": "95% Wilson CI (%)", "minWidth": 140},
                                            ],
                                            grid_rows,
                                            height=min(340, 62 + 40 * len(grid_rows)),
                                        )
                                ui.label(
                                    "Limitation: Subgroup cell counts vary substantially (watch small n cells); observational heatmaps cannot establish causal effects."
                                ).classes("v2-meta")
                            dispatch_chart_resize()

                        inter_select.on_value_change(lambda e: _render_inter(e.value))
                        _render_inter(inter_select.value)

            # Tab 4: Student Archetypes
            with ui.tab_panel(t_archetypes).classes("p-0"):
                if not clusters:
                    empty_banner("Clustering artifacts unavailable", exp_err or "Cluster diagnostics could not be loaded.")
                else:
                    non_clinical_banner(
                        "Student archetypes were formed completely unsupervised (without using the Depression label). "
                        "They describe broad survey context patterns, not clinical diagnostic types."
                    )
                    with ui.element("div").classes("v2-grid-2 q-mt-md"):
                        with ui.card().classes("v2-card p-6 min-w-0"):
                            ui.label("KMEANS ARCHETYPES (K=3, TRAIN n=3,571)").classes("v2-eyebrow")
                            card_heading("Post-hoc Depression=Yes rate vs. RF sensitivity @ 0.29", level=2)
                            with ui.element("div").classes("v2-chart-box w-full q-mt-sm"):
                                ui.plotly(cluster_figure(clusters, float(ds.get("train_yes_rate_percent", 26.9)))).classes("w-full")

                        with ui.card().classes("v2-card p-6 min-w-0"):
                            ui.label("ARCHETYPE PROFILES & OUTCOMES").classes("v2-eyebrow")
                            card_heading("Comparative cluster medians and observed prevalence", level=2)
                            cluster_rows = [
                                {
                                    "Cluster": f"Cluster {c['cluster']}",
                                    "Share": f"{c['n']:,} ({c['share_percent']:.1f}%)",
                                    "Yes (%)": round(float(c["yes_rate_percent"]), 1),
                                    "95% CI": str(c.get("wilson_95_percent", "-")),
                                    "Age / Sem": f"{c['age_median']:.0f}y / Sem {c['semester_median']:.0f}",
                                    "CGPA": round(float(c["cgpa_median"]), 2),
                                    "RF Sens (%)": round(100.0 * float(c["sensitivity_at_threshold"]), 1),
                                }
                                for c in sorted(clusters, key=lambda x: x["yes_rate_percent"], reverse=True)
                            ]
                            make_aggrid(
                                [
                                    {"headerName": "Cluster", "field": "Cluster", "width": 95},
                                    {"headerName": "Size", "field": "Share", "width": 125},
                                    {"headerName": "Yes (%)", "field": "Yes (%)", "width": 90},
                                    {"headerName": "95% CI", "field": "95% CI", "width": 115},
                                    {"headerName": "Median Age/Sem", "field": "Age / Sem", "width": 125},
                                    {"headerName": "CGPA", "field": "CGPA", "width": 75},
                                    {"headerName": "RF Sens (%)", "field": "RF Sens (%)", "width": 105},
                                ],
                                cluster_rows,
                                height=240,
                            )
                            ui.label(
                                "Note how Cluster sensitivity diverges even when groups differ modestly in median age or semester, reinforcing why archetypes cannot substitute for individual context."
                            ).classes("v2-meta q-mt-sm")

                    if method_comparison:
                        with ui.card().classes("v2-card p-6 q-mt-md w-full min-w-0"):
                            ui.label("BENCHMARK OF 9 CLUSTERING ALGORITHMS (NB 05)").classes("v2-eyebrow")
                            card_heading("Why KMeans (K=3) outperformed density, hierarchical, Gower, and GMM alternatives.", level=2)
                            ui.label(
                                "DBSCAN merged 3,408 rows into a single component and HDBSCAN assigned 64.9% to noise, indicating a continuous manifold rather than separated density islands. "
                                "KMeans (K=3) recorded the highest Calinski-Harabasz index (665.9) with 0% noise."
                            ).classes("v2-body q-mt-xs")
                            with ui.element("div").classes("v2-grid-2 q-mt-md"):
                                with ui.element("div").classes("v2-chart-box w-full").style("height: 310px"):
                                    ui.echart(clustering_echart_options(method_comparison)).classes("w-full h-full")
                                make_aggrid(
                                    [
                                        {"headerName": "Method", "field": "method", "minWidth": 165},
                                        {"headerName": "Family", "field": "family", "width": 125},
                                        {"headerName": "Noise %", "field": "noise_percent", "width": 85},
                                        {"headerName": "Silhouette", "field": "silhouette_score", "width": 95},
                                        {"headerName": "CH Index", "field": "calinski_harabasz", "width": 85},
                                        {"headerName": "ARI vs KM", "field": "ari_vs_kmeans", "width": 95},
                                        {"headerName": "Gap (pp)", "field": "yes_rate_range_pp", "width": 90},
                                    ],
                                    method_comparison,
                                    height=310,
                                )
