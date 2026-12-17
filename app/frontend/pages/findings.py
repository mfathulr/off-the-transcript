"""Page 4 — Research Findings: lean editorial storytelling, unclipped Wilson CI tables, and HC3 GLM evidence."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from nicegui import ui

from frontend.api import api_get
from frontend.charts import distribution_figure, interaction_heatmap_figure, odds_ratio_figure
from frontend.components.cards import (
    card_heading,
    dispatch_chart_resize,
    make_aggrid,
    page_header,
    render_validated_chart,
    section_header,
    semantic_heading,
)
from frontend.components.notices import error_banner, non_clinical_banner
from frontend.content.strings import FINDINGS_COPY
from frontend.layouts.app_shell import app_shell

FINDING_ARTIFACT_KEYS = {
    "relationship": "relationship_status",
    "gender_relationship": "gender_relationship",
    "cgpa_friend_circle": "cgpa_friend_circle",
}


def resolve_finding_chart_payloads(overview_res: dict[str, Any] | None) -> dict[str, dict[str, Any] | None]:
    """Extract grounded finding chart payloads from /api/analytics/overview using authoritative keys."""
    if not isinstance(overview_res, dict):
        return {"relationship": None, "gender_relationship": None, "cgpa_friend_circle": None}
    distributions = {
        str(d["key"]): d
        for d in overview_res.get("distributions", [])
        if isinstance(d, dict) and "key" in d
    }
    interactions = overview_res.get("interactions") or {}
    return {
        "relationship": distributions.get(FINDING_ARTIFACT_KEYS["relationship"]),
        "gender_relationship": interactions.get(FINDING_ARTIFACT_KEYS["gender_relationship"]),
        "cgpa_friend_circle": interactions.get(FINDING_ARTIFACT_KEYS["cgpa_friend_circle"]),
    }


def _finding_block(
    kicker: str,
    title: str,
    question: str,
    observation: str,
    evidence: str,
    interpretation: str,
    limitation: str,
    chart_payload: dict[str, Any] | None,
    required_field: str,
    chart_builder: Callable[[dict[str, Any]], Any],
    chart_caption: str = "",
    table_columns: list[dict[str, Any]] | None = None,
    table_rows: list[dict[str, Any]] | None = None,
) -> None:
    with ui.card().classes("v2-card p-6 w-full min-w-0"):
        with ui.element("div").classes("v2-grid-2 items-start"):
            with ui.column().classes("gap-3 min-w-0"):
                ui.label(kicker).classes("v2-eyebrow")
                semantic_heading("h2", title, "v2-page-title text-[28px]")
                with ui.column().classes("gap-1 border-l-2 border-[#85A99C] pl-3 q-my-xs"):
                    ui.label("RESEARCH QUESTION").classes("v2-eyebrow")
                    ui.label(question).classes("font-medium text-[14px] text-[#183F3B]")
                ui.label("KEY OBSERVATION").classes("v2-eyebrow")
                ui.label(observation).classes("v2-body")
                ui.label("INTERPRETATION (NON-CAUSAL)").classes("v2-eyebrow")
                ui.label(interpretation).classes("v2-body")
                with ui.expansion("Statistical evidence & study limitations", icon="query_stats").classes("w-full bg-[#EDF1EC] rounded-xl px-3 q-mt-xs"):
                    with ui.column().classes("gap-2 py-2"):
                        card_heading("Statistical Evidence", level=3, classes="font-semibold text-[13px] text-[#183F3B] m-0")
                        ui.label(evidence).classes("text-[13px] text-[#3F5049]")
                        card_heading("Limitation", level=3, classes="font-semibold text-[13px] text-[#8F6522] q-mt-xs m-0")
                        ui.label(limitation).classes("text-[13px] text-[#5C4318]")

            # Direct chart placement without extra nested card border; full-width table sits below grid.
            with ui.column().classes("gap-2 min-w-0 w-full"):
                rendered = render_validated_chart(
                    payload=chart_payload,
                    required_field=required_field,
                    figure_builder=chart_builder,
                    unavailable_title=f"{kicker} visualization unavailable",
                    unavailable_detail="Expected aggregate chart data from /api/analytics/overview was absent or empty.",
                )
                if rendered and chart_caption:
                    ui.label(chart_caption).classes("v2-meta q-px-xs")

        if rendered and table_columns and table_rows:
            with ui.expansion("View chart data table (sample sizes & 95% Wilson CIs)", icon="table_chart").classes(
                "w-full bg-[#EDF1EC] rounded-xl px-4 q-mt-md border border-[#DFE5DF]"
            ):
                make_aggrid(
                    table_columns,
                    table_rows,
                    height=min(300, 66 + 42 * len(table_rows)),
                )


async def render_findings_page(active_path: str = "/findings") -> None:
    findings_res, findings_err = await api_get("/api/analytics/findings")
    overview_res, _overview_err = await api_get("/api/analytics/overview")

    with app_shell(active_path):
        page_header(
            FINDINGS_COPY["eyebrow"],
            FINDINGS_COPY["title"],
            FINDINGS_COPY["subtitle"],
        )

        if findings_err or not findings_res:
            error_banner("Research Findings API unavailable", findings_err or "Could not load statistical findings.")
            return

        non_clinical_banner(
            "Observational survey findings reflect statistical associations in the 3,571-row training split after HC3 and Holm-Bonferroni correction. "
            "No predictor should be interpreted as a direct cause or protective shield for depression."
        )

        payloads = resolve_finding_chart_payloads(overview_res)
        rel_dist = payloads["relationship"]
        gender_rel = payloads["gender_relationship"]
        cgpa_fc = payloads["cgpa_friend_circle"]
        ors = findings_res.get("adjusted_odds_ratios", [])
        lrts = findings_res.get("interaction_lrt", [])
        caveats = findings_res.get("caveats", [])

        ui.element("div").classes("q-mt-md")
        with ui.column().classes("w-full gap-6"):
            rel_rows = [
                {
                    "Category": str(p.get("label", "")),
                    "Sample Size (n)": int(p.get("count") or 0),
                    "Yes Count": int(p.get("yes_count") or 0),
                    "Rate (%)": round(float(p.get("value") or 0), 1),
                    "95% Wilson CI (%)": str(p.get("wilson_95_percent") or "-"),
                }
                for p in (rel_dist or {}).get("points", [])
            ]
            _finding_block(
                kicker="FINDING 01 — BEYOND THE GRADES",
                title="Academic grades show weak separation compared with social context.",
                question="How strongly do social and relationship categories separate recorded Depression=Yes outcomes relative to CGPA in the training cohort?",
                observation=(
                    "Across the 3,571 training survey records, median CGPA differs by -0.08 across outcome groups (rank-biserial -0.116), "
                    "while recorded Depression=Yes rates span 36.0% for Single students versus 11.4% for In a Relationship students."
                ),
                evidence=(
                    "Multivariate GLM (HC3 robust covariance) shows Relationship Status and Active Friend Circle retain large independent adjusted odds ratios, "
                    "whereas CGPA exhibits a modest adjusted slope (OR 0.810 per unit)."
                ),
                interpretation=(
                    "Academic transcripts reflect grading outcomes rather than interpersonal support or personal stressors. "
                    "Exploratory research focusing solely on GPA misses major correlates observed in the survey."
                ),
                limitation=(
                    "Cross-sectional survey responses cannot establish whether social circumstances preceded distress or vice versa."
                ),
                chart_payload=rel_dist,
                required_field="points",
                chart_builder=distribution_figure,
                chart_caption="Train split (n=3,571) observed Depression=Yes rate across relationship status categories.",
                table_columns=[
                    {"headerName": "Relationship Status", "field": "Category", "minWidth": 170},
                    {"headerName": "Sample (n)", "field": "Sample Size (n)", "minWidth": 115},
                    {"headerName": "Yes Count", "field": "Yes Count", "minWidth": 110},
                    {"headerName": "Rate (%)", "field": "Rate (%)", "minWidth": 105},
                    {"headerName": "95% Wilson CI (%)", "field": "95% Wilson CI (%)", "minWidth": 150},
                ],
                table_rows=rel_rows,
            )

            gr_rows = [
                {
                    "Gender": r["row"],
                    "Relationship Status": r["col"],
                    "Sample Size (n)": r["n"],
                    "Yes Count": r["yes_n"],
                    "Rate (%)": round(float(r["yes_rate_percent"]), 1),
                    "95% Wilson CI (%)": r["wilson_95_percent"],
                }
                for r in (gender_rel or {}).get("rows", [])
            ]
            _finding_block(
                kicker="FINDING 02 — THE HIDDEN GENDER PATTERN",
                title="Aggregate gender averages reverse once relationship status is stratified.",
                question="Are aggregate gender differences consistent across relationship strata, or masked by Simpson's confounding?",
                observation=(
                    "Marginal gender prevalence appears nearly balanced overall (Female 26.4% vs Male 27.6%), yet stratifying by relationship status "
                    "reveals higher recorded female rates within every relationship stratum (including 14.0% vs 0.0% in In a Relationship)."
                ),
                evidence=(
                    "Pre-specified Likelihood Ratio Test for Gender x Relationship_status remains statistically significant after Holm-Bonferroni correction (LR = 59.52, Holm p < 0.0001)."
                ),
                interpretation=(
                    "Because male respondents skew heavily toward the Single stratum (81.5% vs 47.0%), aggregate gender averages mask subgroup differences and necessitate two-way fairness audits."
                ),
                limitation=(
                    "Smaller cell sizes in Complicated strata widen Wilson confidence intervals and increase estimation variance."
                ),
                chart_payload=gender_rel,
                required_field="rows",
                chart_builder=interaction_heatmap_figure,
                chart_caption="Observed Depression=Yes (%) by Gender x Relationship Status (n=3,571 train).",
                table_columns=[
                    {"headerName": "Gender", "field": "Gender", "minWidth": 110},
                    {"headerName": "Relationship Status", "field": "Relationship Status", "minWidth": 165},
                    {"headerName": "Sample (n)", "field": "Sample Size (n)", "minWidth": 115},
                    {"headerName": "Yes Count", "field": "Yes Count", "minWidth": 110},
                    {"headerName": "Rate (%)", "field": "Rate (%)", "minWidth": 105},
                    {"headerName": "95% Wilson CI (%)", "field": "95% Wilson CI (%)", "minWidth": 150},
                ],
                table_rows=gr_rows,
            )

            cf_rows = [
                {
                    "CGPA Tier": r["row"],
                    "Friend Circle": r["col"],
                    "Sample Size (n)": r["n"],
                    "Yes Count": r["yes_n"],
                    "Rate (%)": round(float(r["yes_rate_percent"]), 1),
                    "95% Wilson CI (%)": r["wilson_95_percent"],
                }
                for r in (cgpa_fc or {}).get("rows", [])
            ]
            _finding_block(
                kicker="FINDING 03 — SOCIAL CONNECTIONS MATTER",
                title="Friend-circle presence correlates with a wide prevalence gap across CGPA strata.",
                question="How does recorded Depression=Yes prevalence vary across CGPA quartiles when stratified by active friend circle?",
                observation=(
                    "Students reporting no active friend circle show consistently higher recorded Depression=Yes prevalence across CGPA tiers, "
                    "with the largest gap reaching 17.6 percentage points (44.5% vs 26.9% in the lowest CGPA stratum)."
                ),
                evidence=(
                    "Interaction LRT for CGPA x friend_circle stays statistically significant after Holm-Bonferroni correction across the pre-specified test family (LR = 9.26, Holm p = 0.0117)."
                ),
                interpretation=(
                    "Friend-circle status is associated with substantial outcome differences alongside academic standing; however, observational patterns cannot establish causal protection."
                ),
                limitation=(
                    "Self-reported binary friend-circle status (Yes/No) does not measure relationship quality, support depth, or conflict."
                ),
                chart_payload=cgpa_fc,
                required_field="rows",
                chart_builder=interaction_heatmap_figure,
                chart_caption="Observed Depression=Yes (%) across CGPA tiers stratified by Active Friend Circle (n=3,571 train).",
                table_columns=[
                    {"headerName": "CGPA Tier", "field": "CGPA Tier", "minWidth": 155},
                    {"headerName": "Friend Circle", "field": "Friend Circle", "minWidth": 125},
                    {"headerName": "Sample (n)", "field": "Sample Size (n)", "minWidth": 115},
                    {"headerName": "Yes Count", "field": "Yes Count", "minWidth": 110},
                    {"headerName": "Rate (%)", "field": "Rate (%)", "minWidth": 105},
                    {"headerName": "95% Wilson CI (%)", "field": "95% Wilson CI (%)", "minWidth": 150},
                ],
                table_rows=cf_rows,
            )

        # Statistical Evidence Section
        section_header(
            "STATISTICAL EVIDENCE",
            "Multivariate GLM (HC3) & Holm-Bonferroni interaction tests.",
            "All p-values and 95% confidence intervals are computed strictly within the n=3,571 training subset without leakage from holdout records.",
        )

        with ui.element("div").classes("v2-grid-2"):
            with ui.card().classes("v2-card p-6 min-w-0"):
                ui.label("ADJUSTED ODDS RATIOS (HC3 95% CI)").classes("v2-eyebrow")
                card_heading("Independent associations controlling all 10 predictors simultaneously.", level=3)
                if ors:
                    with ui.element("div").classes("v2-chart-box w-full q-mt-sm"):
                        ui.plotly(odds_ratio_figure(ors)).classes("w-full")
                    or_rows = [
                        {
                            "Predictor Term": str(t["term"]),
                            "Adjusted OR": round(float(t["adjusted_odds_ratio"]), 3),
                            "95% CI": f"[{float(t['ci_95_low']):.3f}, {float(t['ci_95_high']):.3f}]",
                            "Robust p": round(float(t["p_value_robust"]), 4),
                        }
                        for t in sorted(ors, key=lambda x: abs(float(x["adjusted_odds_ratio"]) - 1.0), reverse=True)
                    ]
                    with ui.expansion("View HC3 Adjusted Odds Ratios table", icon="table_chart").classes("w-full bg-[#EDF1EC] rounded-xl px-3 q-mt-sm"):
                        make_aggrid(
                            [
                                {"headerName": "Predictor Term", "field": "Predictor Term", "minWidth": 180},
                                {"headerName": "Adjusted OR", "field": "Adjusted OR", "minWidth": 115},
                                {"headerName": "95% Robust CI", "field": "95% CI", "minWidth": 140},
                                {"headerName": "p-value", "field": "Robust p", "minWidth": 100},
                            ],
                            or_rows,
                            height=280,
                        )

            with ui.card().classes("v2-card p-6 min-w-0"):
                ui.label("INTERACTION LIKELIHOOD RATIO TESTS").classes("v2-eyebrow")
                card_heading("Holm-Bonferroni adjusted multiple-testing table.", level=3, classes="v2-section-title q-mt-xs q-mb-sm")
                if lrts:
                    lrt_rows = [
                        {
                            "Interaction Pair": r["interaction_pair"],
                            "LR Stat": round(float(r["likelihood_ratio"]), 2),
                            "dof": int(r["dof"]),
                            "Holm p": round(float(r["p_value_holm"]), 5),
                            "Supported (0.05)": "Yes" if r["supported_at_0_05"] else "No",
                        }
                        for r in lrts
                    ]
                    make_aggrid(
                        [
                            {"headerName": "Interaction Pair", "field": "Interaction Pair", "minWidth": 185},
                            {"headerName": "LR Stat", "field": "LR Stat", "minWidth": 95},
                            {"headerName": "dof", "field": "dof", "minWidth": 75},
                            {"headerName": "Holm p", "field": "Holm p", "minWidth": 105},
                            {"headerName": "Supported", "field": "Supported (0.05)", "minWidth": 110},
                        ],
                        lrt_rows,
                        height=340,
                    )

        if caveats:
            with ui.card().classes("v2-card-muted p-6 q-mt-md w-full"):
                ui.label("METHODOLOGICAL & INTERPRETATION BOUNDARIES").classes("v2-eyebrow")
                card_heading("Explicit claims excluded by the survey design.", level=2)
                with ui.column().classes("gap-2 q-mt-sm"):
                    for c in caveats:
                        with ui.row().classes("items-start gap-2 no-wrap"):
                            ui.icon("info_outline").props('aria-hidden="true"').classes("text-[18px] text-[#214E44] q-mt-xs shrink-0")
                            ui.label(c).classes("v2-body")
        dispatch_chart_resize()
