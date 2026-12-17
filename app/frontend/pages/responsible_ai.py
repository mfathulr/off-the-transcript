"""Page 6 — Responsible AI: first-class governance, leakage disclosure, subgroup fairness audits, and intended use."""

from __future__ import annotations

from nicegui import ui

from frontend.api import api_get
from frontend.charts import distribution_figure, subgroup_gap_figure
from frontend.components.cards import card_heading, dispatch_chart_resize, make_aggrid, page_header
from frontend.components.notices import error_banner, non_clinical_banner, warning_callout
from frontend.content.strings import RESPONSIBLE_AI_COPY
from frontend.layouts.app_shell import app_shell


async def render_responsible_ai_page(active_path: str = "/responsible-ai") -> None:
    overview_res, overview_err = await api_get("/api/analytics/overview")
    exp_res, exp_err = await api_get("/api/models/experiments")

    with app_shell(active_path):
        page_header(
            RESPONSIBLE_AI_COPY["eyebrow"],
            RESPONSIBLE_AI_COPY["title"],
            RESPONSIBLE_AI_COPY["subtitle"],
        )

        if overview_err or exp_err or not overview_res or not exp_res:
            error_banner(
                "Responsible AI governance data unavailable",
                overview_err or exp_err or "Could not load subgroup audits or overview records.",
            )
            return

        distributions = {d["key"]: d for d in overview_res.get("distributions", [])}
        leakage_dist = distributions.get("health_condition_leakage")
        audits = exp_res.get("subgroup_audits", [])
        two_way = exp_res.get("two_way_audits", [])
        root_cause = exp_res.get("overfit_root_cause", {})

        with ui.tabs().classes("v2-tabs q-mt-sm") as tabs:
            t_integrity = ui.tab("Data Integrity")
            t_fairness = ui.tab("Fairness and Bias")
            t_limits = ui.tab("Model Limitations")
            t_use = ui.tab("Intended Use")

        with ui.tab_panels(tabs, value=t_integrity, on_change=lambda _: dispatch_chart_resize()).classes("w-full bg-transparent q-mt-md"):
            # Tab 1: Data Integrity & Target Leakage
            with ui.tab_panel(t_integrity).classes("p-0"):
                warning_callout(
                    "Confirmed target leakage blocked prior to training",
                    "Including Health_condition in exploratory models raised ROC-AUC to ~0.999 because Critical responses had 100.0% Depression=Yes (n=512; Abnormal 55.6%, n=692). Removing the leaky column dropped honest holdout performance to 0.735 ROC-AUC / 0.480 PR-AUC.",
                )
                with ui.element("div").classes("v2-grid-2 q-mt-md"):
                    with ui.card().classes("v2-card p-6 min-w-0"):
                        ui.label("EXCLUDED TARGET LEAKAGE SIGNAL").classes("v2-eyebrow")
                        card_heading("Health_condition recorded Yes rates in train split.", level=2)
                        if leakage_dist:
                            with ui.element("div").classes("v2-chart-box w-full q-mt-sm"):
                                ui.plotly(distribution_figure(leakage_dist)).classes("w-full")

                    with ui.card().classes("v2-card p-6 min-w-0"):
                        ui.label("DATA GOVERNANCE DECISIONS").classes("v2-eyebrow")
                        card_heading("Holdout hygiene and excluded columns.", level=2)
                        ui.separator().classes("q-my-sm bg-[#DFE5DF]")
                        gov_rows = [
                            {
                                "Control": "Stratified 80/20 Holdout Lock",
                                "Scope": "n=893 locked in Notebook 00",
                                "Rationale": "No EDA, tuning, or threshold search touches holdout rows prior to final evaluation.",
                            },
                            {
                                "Control": "Health_condition Excluded",
                                "Scope": "Blocked from all pipelines",
                                "Rationale": "100% Yes overlap in Critical responses signals downstream mental-health status leakage.",
                            },
                            {
                                "Control": "Home_division Excluded",
                                "Scope": "Blocked from modeling inputs",
                                "Rationale": "Prevents geographic proxy bias across administrative divisions in screening simulation.",
                            },
                        ]
                        make_aggrid(
                            [
                                {"headerName": "Governance Control", "field": "Control", "minWidth": 160, "wrapText": True, "autoHeight": True},
                                {"headerName": "Scope", "field": "Scope", "width": 135, "wrapText": True, "autoHeight": True},
                                {"headerName": "Rationale", "field": "Rationale", "minWidth": 210, "wrapText": True, "autoHeight": True},
                            ],
                            gov_rows,
                            height=275,
                        )

            # Tab 2: Fairness and Bias
            with ui.tab_panel(t_fairness).classes("p-0"):
                warning_callout(
                    "Critical subgroup sensitivity blind spot (@ 0.29 threshold)",
                    "On the untouched holdout split (n=893), respondents in the Relationship_status='In a Relationship' subgroup show 6.1% sensitivity (recall) at the 0.29 reference threshold despite positive cases existing in that group, versus high sensitivity in Single subgroups.",
                )
                with ui.element("div").classes("v2-grid-2 q-mt-md"):
                    with ui.card().classes("v2-card p-6 min-w-0"):
                        ui.label("HOLDOUT SUBGROUP GAP (@ 0.29 THRESHOLD)").classes("v2-eyebrow")
                        card_heading("Sensitivity (Recall) vs. Specificity across subgroups.", level=2)
                        if audits:
                            with ui.element("div").classes("v2-chart-box w-full q-mt-sm"):
                                ui.plotly(subgroup_gap_figure(audits)).classes("w-full")

                    with ui.card().classes("v2-card p-6 min-w-0"):
                        ui.label("EXACT 1-WAY SUBGROUP AUDIT TABLE (OOF & HOLDOUT)").classes("v2-eyebrow")
                        card_heading("Includes exact sample sizes, positives, recall, and false negatives.", level=2, classes="v2-section-title q-mt-xs q-mb-sm")
                        audit_rows = [
                            {
                                "Split": a["split"],
                                "Feature": a["group_feature"],
                                "Subgroup": a["group"],
                                "n": int(a["n"]),
                                "Pos n": int(a["positive_n"]),
                                "Pos %": round(100.0 * float(a["observed_positive_rate"]), 1),
                                "Recall %": round(100.0 * float(a["sensitivity_recall"]), 1),
                                "Spec %": round(100.0 * float(a["specificity"]), 1),
                                "FN": int(a["false_negative"]),
                                "FP": int(a["false_positive"]),
                            }
                            for a in audits
                        ]
                        make_aggrid(
                            [
                                {"headerName": "Split", "field": "Split", "width": 85},
                                {"headerName": "Feature", "field": "Feature", "width": 120},
                                {"headerName": "Subgroup", "field": "Subgroup", "minWidth": 135},
                                {"headerName": "n", "field": "n", "width": 65},
                                {"headerName": "Pos n", "field": "Pos n", "width": 75},
                                {"headerName": "Pos %", "field": "Pos %", "width": 80},
                                {"headerName": "Recall %", "field": "Recall %", "width": 90},
                                {"headerName": "Spec %", "field": "Spec %", "width": 85},
                                {"headerName": "FN", "field": "FN", "width": 65},
                                {"headerName": "FP", "field": "FP", "width": 65},
                            ],
                            audit_rows,
                            height=335,
                        )

                if two_way:
                    first_pair = two_way[0]
                    with ui.card().classes("v2-card p-6 q-mt-md w-full min-w-0"):
                        ui.label("TWO-WAY OOF SUBGROUP AUDIT (NOTEBOOK 04)").classes("v2-eyebrow")
                        card_heading(
                            f"Stratified intersection ({first_pair.get('pair', 'Gender x Relationship_status')}): 97.5% of true positives concentrate in Single strata.",
                            level=3,
                            classes="v2-section-title q-mt-xs q-mb-sm",
                        )
                        make_aggrid(
                            [
                                {"headerName": "Subgroup", "field": "group", "minWidth": 200},
                                {"headerName": "n", "field": "n", "width": 75},
                                {"headerName": "Positives", "field": "positive_n", "width": 90},
                                {"headerName": "Observed Pos Rate", "field": "observed_positive_rate", "width": 135},
                                {"headerName": "Sensitivity (Recall)", "field": "sensitivity_recall", "width": 135},
                                {"headerName": "FN", "field": "false_negative", "width": 70},
                                {"headerName": "FP", "field": "false_positive", "width": 70},
                            ],
                            first_pair.get("rows", []),
                            height=275,
                        )

            # Tab 3: Model Limitations
            with ui.tab_panel(t_limits).classes("p-0"):
                with ui.element("div").classes("v2-grid-2"):
                    cards = [
                        (
                            "UNCALIBRATED MODEL SCORES",
                            "Probability estimates are not clinically calibrated.",
                            "The frozen Random Forest outputs raw ensemble proportions (holdout Brier 0.1715). Score bands (0.20 and 0.35) group relative survey score regions and must not be read as validated clinical risk probabilities.",
                        ),
                        (
                            "REPEATED DEMOGRAPHIC AMBIGUITY",
                            f"{root_cause.get('mixed_label_strata_count', 311)} / {root_cause.get('repeated_strata_count', 684)} shared profiles conflict.",
                            "Identical combinations of all 10 predictor values frequently occur across both Depression=Yes and Depression=No respondents in training data, imposing an irreducible noise ceiling.",
                        ),
                        (
                            "POPULATION & EXTERNAL VALIDITY",
                            "Single university survey sample (Bangladesh, n=4,464).",
                            "Cost_without_study (BDT/month), cultural relationship norms, and semester structure reflect the original study cohort. Generalization to other universities or regions requires independent external validation.",
                        ),
                        (
                            "OBSERVATIONAL NON-CAUSALITY",
                            "Survey associations cannot prove cause or prevention.",
                            "Cross-sectional predictors capture correlated circumstances without temporal ordering or psychological history. Changing an input slider in Screening Lab measures model sensitivity, not real-world treatment impact.",
                        ),
                    ]
                    for eyebrow, title, body in cards:
                        with ui.card().classes("v2-card p-6 min-w-0"):
                            ui.label(eyebrow).classes("v2-eyebrow")
                            card_heading(title, level=2)
                            ui.label(body).classes("v2-body q-mt-sm")

            # Tab 4: Intended Use & Privacy
            with ui.tab_panel(t_use).classes("p-0"):
                non_clinical_banner(
                    "Having transparent disclaimers or three-zone warnings does NOT make this research model suitable for clinical deployment, counseling triage, or student academic decisions."
                )
                with ui.element("div").classes("v2-grid-2 q-mt-md"):
                    with ui.card().classes("v2-card p-6 min-w-0"):
                        ui.label("PERMITTED EDUCATIONAL SCOPE").classes("v2-eyebrow")
                        card_heading("Appropriate demonstrations & research workflows.", level=2)
                        with ui.column().classes("gap-2 q-mt-sm"):
                            for item in [
                                "Exploring statistical patterns and Wilson confidence intervals across survey strata.",
                                "Demonstrating how uncalibrated ensemble tree scores react to synthetic hypothetical profiles.",
                                "Illustrating target leakage detection, nested cross-validation, and subgroup fairness auditing.",
                            ]:
                                with ui.row().classes("items-start gap-2 no-wrap"):
                                    ui.icon("check_circle_outline").classes("text-[18px] text-[#214E44] q-mt-xs shrink-0")
                                    ui.label(item).classes("v2-body")

                    with ui.card().classes("v2-card p-6 border-[#C78B83] min-w-0"):
                        ui.label("PROHIBITED USES & PRIVACY POSTURE").classes("v2-eyebrow text-[#632721]")
                        card_heading("Strictly disallowed applications & zero-storage guarantee.", level=2)
                        with ui.column().classes("gap-2 q-mt-sm"):
                            for item in [
                                "Clinical depression screening, psychological diagnosis, triage, or therapy referral decisions.",
                                "University disciplinary, scholarship, housing, or academic probation determinations.",
                                "Submitting real student names, IDs, contact details, or identifiable personal histories (the app inspects zero PII and does not write simulation inputs to databases, files, or browser storage).",
                            ]:
                                with ui.row().classes("items-start gap-2 no-wrap"):
                                    ui.icon("block").classes("text-[18px] text-[#C78B83] q-mt-xs shrink-0")
                                    ui.label(item).classes("v2-body")
