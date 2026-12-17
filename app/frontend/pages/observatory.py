"""Page 5 — Model Observatory: ML experiment tracking across CV benchmarks, generalization, 3-zone policy, and SHAP."""

from __future__ import annotations

from nicegui import ui

from frontend.api import api_get
from frontend.charts import (
    explainability_figure,
    learning_curve_figure,
    model_comparison_figure,
    repeated_cv_echart_options,
    risk_bands_echart_options,
)
from frontend.components.cards import card_heading, dispatch_chart_resize, kpi_card, make_aggrid, page_header
from frontend.components.notices import error_banner, non_clinical_banner, warning_callout
from frontend.content.strings import OBSERVATORY_COPY
from frontend.layouts.app_shell import app_shell


async def render_observatory_page(active_path: str = "/observatory") -> None:
    metadata, meta_err = await api_get("/api/models/metadata")
    experiments, exp_err = await api_get("/api/models/experiments")

    with app_shell(active_path):
        page_header(
            OBSERVATORY_COPY["eyebrow"],
            OBSERVATORY_COPY["title"],
            OBSERVATORY_COPY["subtitle"],
        )

        if meta_err or exp_err or not metadata or not experiments:
            error_banner(
                "Model Observatory API unavailable",
                meta_err or exp_err or "Missing model metadata or experiment exports.",
            )
            return

        metrics = metadata.get("metrics", {})
        threshold = float(metadata.get("frozen_threshold", 0.29))

        # Top Holdout Summary Strip (explicitly separating Holdout n=893 from CV metrics inside tabs)
        with ui.row().classes("items-center gap-3 flex-wrap q-mb-sm"):
            ui.label(f"Selected: Random Forest (v{metadata.get('version', '1.0.0')})").classes("v2-pill v2-pill-neutral")
            ui.label(
                f"Holdout n=893 · Ref Binary Cutoff @{threshold:.2f} · Uncalibrated"
            ).classes("v2-meta")

        with ui.element("div").classes("v2-grid-4"):
            kpi_card(
                "HOLDOUT ROC-AUC",
                f"{metrics.get('holdout_roc_auc', 0):.4f}",
                "Untouched test split (n=893)",
            )
            kpi_card(
                "HOLDOUT PR-AUC",
                f"{metrics.get('holdout_average_precision', 0):.4f}",
                "Primary imbalanced selection metric",
            )
            kpi_card(
                "HOLDOUT BRIER SCORE",
                f"{metrics.get('holdout_brier_score', 0):.4f}",
                "Lower is better; model remains uncalibrated",
            )
            kpi_card(
                f"REF METRICS @{threshold:.2f}",
                f"{100 * metrics.get('holdout_recall_sensitivity', 0):.1f}% Recall",
                f"Spec {100 * metrics.get('holdout_specificity', 0):.1f}% · Prec {100 * metrics.get('holdout_precision', 0):.1f}%",
            )

        repeated = experiments.get("repeated_cv", [])
        nested = experiments.get("experiments", [])
        gap_rows = experiments.get("cv_overfitting_audit", {}).get("train_val_gaps", [])
        lc_points = experiments.get("learning_curves", [])
        root_cause = experiments.get("overfit_root_cause", {})
        bridged_sig = experiments.get("eda_bridged_experiments", {}).get("paired_significance", [])
        perm = experiments.get("permutation_importance", [])
        shap_items = experiments.get("treeshap_importance", [])
        holdout_bands = metadata.get("risk_bands", {}).get("holdout", [])
        oof_thresholds = experiments.get("oof_threshold_comparison", [])

        with ui.tabs().classes("v2-tabs q-mt-md") as tabs:
            t_bench = ui.tab("Benchmark")
            t_gen = ui.tab("Generalization")
            t_thresh = ui.tab("Threshold Analysis")
            t_explain = ui.tab("Explainability")

        with ui.tab_panels(tabs, value=t_bench, on_change=lambda _: dispatch_chart_resize()).classes("w-full bg-transparent q-mt-md"):
            # Tab 1: Benchmark (8 Supervised Model Families + Repeated CV)
            with ui.tab_panel(t_bench).classes("p-0"):
                with ui.element("div").classes("v2-grid-2"):
                    with ui.card().classes("v2-card p-5 min-w-0"):
                        ui.label("REPEATED STRATIFIED CV (8 FAMILIES, 15 SPLITS)").classes("v2-eyebrow")
                        card_heading("Model ranking by CV PR-AUC.", level=2)
                        if repeated:
                            with ui.element("div").classes("v2-chart-box w-full q-mt-sm").style("height: 320px"):
                                ui.echart(repeated_cv_echart_options(repeated)).classes("w-full h-full")

                    with ui.card().classes("v2-card p-5 min-w-0"):
                        ui.label("CV BENCHMARK TABLE").classes("v2-eyebrow")
                        card_heading("Random Forest selection rationale.", level=2, classes="v2-section-title q-mt-xs q-mb-sm")
                        if repeated:
                            rep_rows = [
                                {
                                    "Model Family": r["model"].replace("_original", "").replace("_", " ").title(),
                                    "PR-AUC": round(float(r["average_precision"]), 4),
                                    "PR Std": round(float(r.get("average_precision_std", 0)), 4),
                                    "ROC-AUC": round(float(r["roc_auc"]), 4),
                                    "Brier": round(float(r.get("brier_score", 0)), 4),
                                }
                                for r in sorted(repeated, key=lambda x: float(x["average_precision"]), reverse=True)
                            ]
                            make_aggrid(
                                [
                                    {"headerName": "Model Family", "field": "Model Family", "minWidth": 145},
                                    {"headerName": "PR-AUC", "field": "PR-AUC", "minWidth": 95, "headerTooltip": "Repeated 15-split CV Average Precision"},
                                    {"headerName": "± Std", "field": "PR Std", "minWidth": 85, "headerTooltip": "PR-AUC standard deviation across 15 CV splits"},
                                    {"headerName": "ROC-AUC", "field": "ROC-AUC", "minWidth": 95, "headerTooltip": "Repeated 15-split CV ROC-AUC"},
                                    {"headerName": "Brier", "field": "Brier", "minWidth": 85, "headerTooltip": "Repeated 15-split CV Brier score"},
                                ],
                                rep_rows,
                                height=295,
                            )

                if bridged_sig:
                    with ui.card().classes("v2-card p-6 q-mt-md w-full min-w-0"):
                        ui.label("EDA-BRIDGED FEATURE ENGINEERING EXPERIMENT").classes("v2-eyebrow")
                        card_heading(
                            "Explicit interaction features helped Logistic Regression (+0.0125 PR-AUC, p=0.0452) but degraded Random Forest (-0.0282, p=0.0003).",
                            level=3,
                            classes="v2-section-title q-mt-xs q-mb-sm",
                        )
                        make_aggrid(
                            [
                                {"headerName": "Model Family", "field": "family", "minWidth": 160},
                                {"headerName": "Delta PR-AUC", "field": "candidate_minus_reference", "minWidth": 115},
                                {"headerName": "95% CI Low", "field": "corrected_ci_95_low", "minWidth": 110},
                                {"headerName": "95% CI High", "field": "corrected_ci_95_high", "minWidth": 110},
                                {"headerName": "p-value", "field": "p_value", "minWidth": 90},
                                {"headerName": "Wins (/15 splits)", "field": "split_wins", "minWidth": 120},
                            ],
                            bridged_sig,
                            height=210,
                        )

            # Tab 2: Generalization (Nested CV, Learning Curves, Overfitting Audit)
            with ui.tab_panel(t_gen).classes("p-0"):
                with ui.element("div").classes("v2-grid-2"):
                    if nested:
                        with ui.card().classes("v2-card p-6 min-w-0"):
                            ui.label("NESTED CROSS-VALIDATION (5x3 OUTER CV)").classes("v2-eyebrow")
                            card_heading("Post-tuning discrimination vs. 0.90 benchmark ceiling.", level=2)
                            with ui.element("div").classes("v2-chart-box w-full q-mt-sm"):
                                ui.plotly(model_comparison_figure(nested)).classes("w-full")

                    if lc_points:
                        with ui.card().classes("v2-card p-6 min-w-0"):
                            ui.label("LEARNING CURVES (TRAIN VS. VALIDATION)").classes("v2-eyebrow")
                            card_heading("Validation PR-AUC plateaus around ~2,427 training rows.", level=2)
                            with ui.element("div").classes("v2-chart-box w-full q-mt-sm"):
                                ui.plotly(learning_curve_figure(lc_points)).classes("w-full")

                if gap_rows:
                    with ui.card().classes("v2-card p-6 q-mt-md w-full min-w-0"):
                        ui.label("OVERFITTING & FEATURE IDENTICAL-STRATA AUDIT").classes("v2-eyebrow")
                        card_heading("Why complex trees cannot push much past ~0.735 ROC-AUC without leakage.", level=3)
                        ui.label(
                            f"In the 10-feature space ({root_cause.get('encoded_feature_count', 19)} encoded dims, "
                            f"{root_cause.get('rows_per_encoded_feature', 187.9)} rows/feature), "
                            f"{root_cause.get('mixed_label_strata_count', 311)} of {root_cause.get('repeated_strata_count', 684)} repeated socio-demographic profiles "
                            f"({root_cause.get('mixed_label_students', 1380):,} students) contain both Depression=Yes and Depression=No labels simultaneously."
                        ).classes("v2-body q-mt-xs q-mb-sm")
                        make_aggrid(
                            [
                                {"headerName": "Model", "field": "model", "minWidth": 170},
                                {"headerName": "Train PR-AUC", "field": "train_pr_auc", "minWidth": 115},
                                {"headerName": "5-Fold Val PR-AUC", "field": "val_pr_auc", "minWidth": 130},
                                {"headerName": "Train-Val Gap", "field": "pr_auc_gap", "minWidth": 115},
                                {"headerName": "Val ROC-AUC", "field": "val_roc_auc", "minWidth": 115},
                            ],
                            gap_rows,
                            height=275,
                        )

            # Tab 3: Threshold Analysis & 3-Zone Policy
            with ui.tab_panel(t_thresh).classes("p-0"):
                warning_callout(
                    "Important calibration disclosure",
                    "The frozen Random Forest model is uncalibrated (Brier 0.1715 on holdout). Higher observed Depression=Yes rates in the Gray and Elevated bands show rank ordering across survey strata, NOT statistical proof of calibrated individual probabilities.",
                )
                with ui.element("div").classes("v2-grid-2 q-mt-md"):
                    if holdout_bands:
                        with ui.card().classes("v2-card p-6 min-w-0"):
                            ui.label("HOLDOUT THREE-ZONE BANDS (n=893)").classes("v2-eyebrow")
                            card_heading("Observed holdout prevalence across score bands vs. uncalibrated mean score.", level=2)
                            with ui.element("div").classes("v2-chart-box w-full q-mt-sm").style("height: 280px"):
                                ui.echart(risk_bands_echart_options(holdout_bands)).classes("w-full h-full")

                        with ui.card().classes("v2-card p-6 min-w-0"):
                            ui.label("THREE-ZONE COVERAGE & OUTCOMES (HOLDOUT)").classes("v2-eyebrow")
                            card_heading(f"Reference binary threshold: @{threshold:.2f} | Zone cutoffs: 0.20 and 0.35", level=2, classes="v2-section-title q-mt-xs q-mb-sm")
                            band_rows = [
                                {
                                    "Score Band": b.get("risk_band", ""),
                                    "Holdout n": b.get("n", 0),
                                    "Share (%)": round(float(b.get("share_percent", 0)), 1),
                                    "Observed Yes (%)": round(float(b.get("observed_yes_percent", 0)), 1),
                                    "Mean Score (%)": round(float(b.get("mean_predicted_percent", b.get("mean_pred_pct", 0))), 1),
                                }
                                for b in holdout_bands
                            ]
                            make_aggrid(
                                [
                                    {"headerName": "Score Band", "field": "Score Band", "minWidth": 180},
                                    {"headerName": "n", "field": "Holdout n", "minWidth": 75},
                                    {"headerName": "Share %", "field": "Share (%)", "minWidth": 90},
                                    {"headerName": "Observed Yes %", "field": "Observed Yes (%)", "minWidth": 120},
                                    {"headerName": "Mean Score %", "field": "Mean Score (%)", "minWidth": 110},
                                ],
                                band_rows,
                                height=225,
                            )

                if oof_thresholds:
                    with ui.card().classes("v2-card p-6 q-mt-md w-full min-w-0"):
                        ui.label("OUT-OF-FOLD BINARY THRESHOLD TRADE-OFFS").classes("v2-eyebrow")
                        card_heading("Sensitivity, specificity, and precision across candidate cutoffs (OOF train split).", level=3, classes="v2-section-title q-mt-xs q-mb-sm")
                        oof_rows = [
                            {
                                "Cutoff": r.get("model", ""),
                                "Threshold": round(float(r.get("threshold", 0)), 2),
                                "Recall": f"{100 * float(r.get('recall_sensitivity', 0)):.1f}%",
                                "Specificity": f"{100 * float(r.get('specificity', 0)):.1f}%",
                                "Precision": f"{100 * float(r.get('precision', 0)):.1f}%",
                                "Balanced Acc": f"{100 * float(r.get('balanced_accuracy', 0)):.1f}%",
                            }
                            for r in oof_thresholds
                        ]
                        make_aggrid(
                            [
                                {"headerName": "OOF Cutoff", "field": "Cutoff", "minWidth": 150},
                                {"headerName": "Threshold", "field": "Threshold", "minWidth": 95},
                                {"headerName": "Recall", "field": "Recall", "minWidth": 90},
                                {"headerName": "Specificity", "field": "Specificity", "minWidth": 100},
                                {"headerName": "Precision", "field": "Precision", "minWidth": 95},
                                {"headerName": "Balanced Acc", "field": "Balanced Acc", "minWidth": 115},
                            ],
                            oof_rows,
                            height=210,
                        )

            # Tab 4: Explainability
            with ui.tab_panel(t_explain).classes("p-0"):
                non_clinical_banner(
                    "Permutation importance and TreeSHAP summarize global associative contributions inside the frozen model. "
                    "Single-profile TreeSHAP attributions are not generated dynamically by the screening endpoint."
                )
                with ui.element("div").classes("v2-grid-2 q-mt-md"):
                    if perm:
                        with ui.card().classes("v2-card p-6 min-w-0"):
                            ui.label("PERMUTATION IMPORTANCE (TRAIN SPLIT)").classes("v2-eyebrow")
                            card_heading("Mean PR-AUC drop when each predictor is shuffled.", level=2)
                            with ui.element("div").classes("v2-chart-box w-full q-mt-sm"):
                                ui.plotly(explainability_figure(perm, "ap_importance_mean", "Mean PR-AUC drop")).classes("w-full")

                    if shap_items:
                        with ui.card().classes("v2-card p-6 min-w-0"):
                            ui.label("GLOBAL TREESHAP ATTRIBUTION (n=1,000 SAMPLE)").classes("v2-eyebrow")
                            card_heading("Relationship_status accounts for >3x the mean |SHAP| of runner-up features.", level=2)
                            with ui.element("div").classes("v2-chart-box w-full q-mt-sm"):
                                ui.plotly(explainability_figure(shap_items, "mean_abs_shap", "Mean |SHAP| impact", color="#D8B574")).classes("w-full")
