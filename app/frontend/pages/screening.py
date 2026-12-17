"""Page 2 — Screening Lab: reliable fresh-start simulation, compact outlined controls, and sticky output."""

from __future__ import annotations

from typing import Any

from nicegui import ui

from frontend.api import api_get, api_post
from frontend.components.cards import card_heading, dispatch_chart_resize, make_aggrid, page_header
from frontend.components.notices import (
    empty_banner,
    error_banner,
    loading_skeleton,
    non_clinical_banner,
    warning_callout,
)
from frontend.components.score_spectrum import band_pill_class, format_score_display, render_score_spectrum
from frontend.config import LIVING_COST_CURRENCIES, PREDICTOR_FIELD_META
from frontend.content.strings import SCREENING_COPY
from frontend.layouts.app_shell import app_shell
from frontend.report_pdf import build_screening_report_pdf

ORDERED_PREDICTORS = [
    "Gender",
    "Age",
    "Family_background",
    "Marital_status",
    "CGPA",
    "Current_semester",
    "Relationship_status",
    "friend_circle",
    "Living_style",
    "Cost_without_study",
]

ALL_FORM_KEYS = ORDERED_PREDICTORS + ["Cost_currency"]

CUSTOM_PROFILE_ID = "custom"
EMPTY_FEATURES: dict[str, Any] = {key: None for key in ALL_FORM_KEYS}


def _default_features(items: list[dict[str, Any]]) -> dict[str, Any]:
    if items and items[0].get("features"):
        feats = dict(items[0]["features"])
        feats.setdefault("Cost_currency", "BDT")
        return feats
    return {
        "Gender": "Male",
        "Age": 22,
        "Family_background": "Middle class",
        "Relationship_status": "Single",
        "Marital_status": "Unmarried",
        "Living_style": "Family",
        "Current_semester": 5,
        "CGPA": 3.45,
        "friend_circle": "Yes",
        "Cost_currency": "BDT",
        "Cost_without_study": 9500,
    }


def _comparison_default_features(items: list[dict[str, Any]]) -> dict[str, Any]:
    base = dict(_default_features(items))
    base["Cost_currency"] = "IDR"
    # Default 1,300,000 IDR (~9,490 BDT) mirrors the 9,500 BDT survey baseline in IDR.
    base["Cost_without_study"] = 1300000
    return base


def _english_band_guidance(band_key: str) -> str:
    return SCREENING_COPY["band_descriptions"].get(band_key, SCREENING_COPY["band_descriptions"]["gray_zone"])


def _english_subgroup_warning(rel_status: str) -> str | None:
    if rel_status == "In a Relationship":
        return (
            "Subgroup reliability limitation: For 'In a Relationship' students, the binary model missed 31 of 33 positive "
            "holdout cases at the 0.29 reference threshold (sensitivity 6.1%, and 0/74 in OOF when friend_circle=Yes). "
            "Do not interpret a lower score in this stratum as proof of low distress."
        )
    if rel_status == "Complicated":
        return (
            "Subgroup sample limitation: 'Complicated' has a relatively small training sample (n=165, sensitivity 4.3% OOF @ 0.29), "
            "meaning score estimates carry wider uncertainty."
        )
    return None


def validate_screening_values(
    raw_values: dict[str, Any],
    allowed_currencies: dict[str, str] | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Validate predictors plus living cost currency before sending raw cost to backend BDT conversion."""
    currencies = allowed_currencies or LIVING_COST_CURRENCIES
    cur_raw = raw_values.get("Cost_currency")
    if cur_raw is None or (isinstance(cur_raw, str) and not cur_raw.strip()):
        return None, "Living Cost Currency is required."
    currency_code = str(cur_raw).strip().upper()
    if currency_code not in currencies:
        return None, f"Living Cost Currency must be one of: {', '.join(currencies)}."

    for req_key in ORDERED_PREDICTORS:
        val = raw_values.get(req_key)
        if val is None or (isinstance(val, str) and not val.strip()):
            label = str(PREDICTOR_FIELD_META[req_key]["label"])
            return None, f"{label} is required."

    for cat_key in ("Gender", "Family_background", "Relationship_status", "Marital_status", "Living_style", "friend_circle"):
        allowed = list(PREDICTOR_FIELD_META[cat_key]["options"])  # type: ignore[arg-type]
        if str(raw_values[cat_key]) not in allowed:
            label = str(PREDICTOR_FIELD_META[cat_key]["label"])
            return None, f"{label} must be one of: {', '.join(allowed)}."

    try:
        age_raw = float(raw_values["Age"])
        sem_raw = float(raw_values["Current_semester"])
        cgpa = float(raw_values["CGPA"])
        cost = float(raw_values["Cost_without_study"])
    except (TypeError, ValueError):
        return None, "Please enter valid numeric values for Age, Current Semester, CGPA, and Monthly Living Cost."

    if age_raw != int(age_raw) or not (15 <= int(age_raw) <= 100):
        return None, "Age must be a whole number between 15 and 100."
    if sem_raw != int(sem_raw) or not (0 <= int(sem_raw) <= 13):
        return None, "Current Semester must be a whole number between 0 and 13."
    if not (0.0 <= cgpa <= 4.0):
        return None, "CGPA must be between 0.00 and 4.00."
    if cost < 0.0:
        return None, "Monthly Living Cost must be 0 or greater."

    return {
        "Gender": str(raw_values["Gender"]),
        "Age": int(age_raw),
        "Family_background": str(raw_values["Family_background"]),
        "Relationship_status": str(raw_values["Relationship_status"]),
        "Marital_status": str(raw_values["Marital_status"]),
        "Living_style": str(raw_values["Living_style"]),
        "Current_semester": int(sem_raw),
        "CGPA": round(cgpa, 2),
        "friend_circle": str(raw_values["friend_circle"]),
        "Cost_currency": currency_code,
        "Cost_without_study": round(cost, 2),
    }, None


def _number_validator(lo: float, hi: float, integer_only: bool = False):
    def _check(v: Any) -> bool:
        # Leave empty fields free of premature inline errors; requiredness is enforced on Run Simulation.
        if v is None or v == "":
            return True
        try:
            num = float(v)
        except (TypeError, ValueError):
            return False
        if integer_only and num != int(num):
            return False
        return lo <= num <= hi

    return _check


def _build_predictor_form(
    initial: dict[str, Any],
    on_change_cb,
    currency_options: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Build compact outlined predictor inputs with explicit validation and zero silent clamping."""
    controls: dict[str, Any] = {}
    currencies = currency_options or LIVING_COST_CURRENCIES

    def _add_select(key: str) -> None:
        meta = PREDICTOR_FIELD_META[key]
        opts = list(meta["options"])  # type: ignore[arg-type]
        init_val = initial.get(key) if key in initial else opts[0]
        ctrl = (
            ui.select(opts, value=init_val, label=str(meta["label"]))
            .props("outlined dense")
            .classes("w-full")
        )
        ctrl.tooltip(str(meta["help"]))
        ctrl.on_value_change(lambda _e: on_change_cb())
        ctrl.on("update:model-value", lambda _e: on_change_cb())
        controls[key] = ctrl

    def _add_number(key: str, fmt: str | None = "%.0f", integer_only: bool = False) -> None:
        meta = PREDICTOR_FIELD_META[key]
        lo = float(meta["min"])  # type: ignore[arg-type]
        hi = float(meta["max"])  # type: ignore[arg-type]
        if integer_only:
            rule_msg = f"Valid range: {int(lo)}-{int(hi)}"
        elif key == "Cost_without_study":
            rule_msg = "Amount must be 0 or greater"
        else:
            rule_msg = f"Valid range: {lo:.2f}-{hi:.2f}"
        ctrl = (
            ui.number(
                label=str(meta["label"]),
                value=initial.get(key),
                step=float(meta["step"]),  # type: ignore[arg-type]
                format=fmt,
                validation={rule_msg: _number_validator(lo, hi, integer_only=integer_only)},
            )
            .props("outlined dense")
            .classes("w-full")
        )
        ctrl.tooltip(str(meta["help"]))
        ctrl.on_value_change(lambda _e: on_change_cb())
        ctrl.on("update:model-value", lambda _e: on_change_cb())
        controls[key] = ctrl

    card_heading("Personal Context", level=3, classes="v2-eyebrow q-mt-sm m-0")
    with ui.element("div").classes("v2-form-grid-2 q-mt-xs"):
        _add_number("Age", integer_only=True)
        _add_select("Gender")
        _add_select("Family_background")
        _add_select("Marital_status")

    card_heading("Academic Context", level=3, classes="v2-eyebrow q-mt-sm m-0")
    with ui.element("div").classes("v2-form-grid-2 q-mt-xs"):
        _add_number("CGPA", fmt="%.2f")
        _add_number("Current_semester", integer_only=True)

    card_heading("Social & Living Context", level=3, classes="v2-eyebrow q-mt-sm m-0")
    with ui.element("div").classes("v2-form-grid-2 q-mt-xs"):
        _add_select("Relationship_status")
        _add_select("friend_circle")
        _add_select("Living_style")

    card_heading("Monthly Living Cost", level=3, classes="v2-eyebrow q-mt-sm m-0")
    with ui.element("div").classes("v2-form-grid-2 q-mt-xs"):
        currency_ctrl = (
            ui.select(
                currencies,
                value=initial.get("Cost_currency"),
                label="Currency",
            )
            .props("outlined dense")
            .classes("w-full")
        )
        currency_ctrl.tooltip("Select the currency for monthly living cost.")
        currency_ctrl.on_value_change(lambda _e: on_change_cb())
        currency_ctrl.on("update:model-value", lambda _e: on_change_cb())
        controls["Cost_currency"] = currency_ctrl

        _add_number("Cost_without_study", fmt=None)

    return controls


def _read_controls(
    controls: dict[str, Any],
    allowed_currencies: dict[str, str] | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    raw_values = {key: controls[key].value for key in ALL_FORM_KEYS}
    return validate_screening_values(raw_values, allowed_currencies=allowed_currencies)


def _apply_features_to_controls(controls: dict[str, Any], features: dict[str, Any]) -> None:
    for key in ALL_FORM_KEYS:
        if key in features:
            controls[key].value = features[key]


def _render_initial_placeholder(container: ui.column) -> None:
    """Display an intentional pre-simulation state avoiding unnecessary cold-start calls on page open."""
    container.clear()
    with container:
        with ui.card().classes("v2-card-muted p-5 w-full"):
            ui.label("READY FOR SIMULATION").classes("v2-eyebrow")
            card_heading("No score computed yet", level=3, classes="font-semibold text-[16px] text-[#183F3B] q-mt-xs m-0")
            ui.label(
                "Fill in all 10 approved predictors and click Run Simulation to evaluate this hypothetical student context "
                "against the frozen Random Forest model."
            ).classes("v2-body q-mt-xs")
        with ui.element("div").classes("w-full q-pt-xs"):
            with ui.element("div").classes("v2-spectrum-bar w-full opacity-75").props('role="img" aria-label="Three-zone research score bands reference"'):
                ui.element("div").classes("v2-spec-seg-lower")
                ui.element("div").classes("v2-spec-seg-gray")
                ui.element("div").classes("v2-spec-seg-elevated")
            with ui.row().classes("w-full justify-between q-mt-xs v2-meta v2-mono"):
                ui.label("0%")
                ui.label("Lower < 20%")
                ui.label("Gray 20-35%")
                ui.label("Elevated >= 35%")
                ui.label("100%")
        ui.label("Output will be labeled Uncalibrated model score alongside holdout cohort context and subgroup caveats.").classes("v2-meta")


def _render_simulation_output(
    container: ui.column,
    result: dict[str, Any],
    submitted_features: dict[str, Any],
    metadata: dict[str, Any] | None,
    stale_box: ui.row,
) -> None:
    pred = result.get("prediction")
    if not pred:
        with container:
            error_banner("Simulation unavailable", str(result.get("message", "No prediction returned by API.")))
        return

    stale_box.set_visibility(False)
    band_key = str(pred["risk_band_key"])
    prob_pct = float(pred["probability_percent"])
    raw_prob = float(pred["probability"]) if pred.get("probability") is not None else None
    lower_pct = float(pred.get("lower_cutoff_percent", 20.0))
    elevated_pct = float(pred.get("elevated_cutoff_percent", 35.0))
    band_title = {
        "lower": SCREENING_COPY["lower_title"],
        "gray_zone": SCREENING_COPY["gray_title"],
        "elevated": SCREENING_COPY["elevated_title"],
    }.get(band_key, str(pred["risk_band_label"]))

    holdout_bands = (metadata or {}).get("risk_bands", {}).get("holdout", [])
    matching_band = next((b for b in holdout_bands if b.get("band_key") == band_key), None)
    sub_warn = _english_subgroup_warning(str(submitted_features.get("Relationship_status", "")))

    with container:
        render_score_spectrum(
            probability_percent=prob_pct,
            band_key=band_key,
            band_label=band_title,
            lower_cutoff_percent=lower_pct,
            elevated_cutoff_percent=elevated_pct,
            probability=raw_prob,
        )

        ui.label(_english_band_guidance(band_key)).classes("v2-body q-mt-sm")

        if matching_band:
            with ui.card().classes("v2-card-muted p-3 w-full q-mt-xs"):
                ui.label("OBSERVED HOLDOUT COHORT IN THIS BAND (n=893)").classes("v2-eyebrow")
                ui.label(
                    f"{matching_band['yes_count']} / {matching_band['n']} holdout records ({matching_band['observed_yes_percent']:.1f}%) "
                    f"recorded Depression=Yes in this score range ({matching_band['share_percent']:.1f}% of holdout cohort)."
                ).classes("v2-meta q-mt-xs")

        if sub_warn:
            ui.element("div").classes("q-mt-xs")
            warning_callout("Subgroup reliability caveat", sub_warn, live=True)

        with ui.card().classes("v2-card-muted p-4 w-full q-mt-xs"):
            ui.label("EXPORT 1-PAGE PDF SUMMARY").classes("v2-eyebrow")
            ui.label(
                "Add a name and university for the report header (session memory only; never saved or sent to the API)."
            ).classes("v2-meta q-mt-xs")
            with ui.element("div").classes("v2-form-grid-2 q-mt-sm"):
                report_name = (
                    ui.input(label="Name", placeholder="Enter name (optional)")
                    .props("outlined dense stack-label")
                    .classes("w-full")
                )
                report_univ = (
                    ui.input(label="University", placeholder="Enter university (optional)")
                    .props("outlined dense stack-label")
                    .classes("w-full")
                )

            def _download_pdf() -> None:
                pdf_bytes = build_screening_report_pdf(
                    participant_name=str(report_name.value or ""),
                    university_name=str(report_univ.value or ""),
                    submitted_features=submitted_features,
                    result=result,
                    metadata=metadata,
                    band_guidance=_english_band_guidance(band_key),
                    subgroup_warning=sub_warn,
                )
                ui.download.content(
                    pdf_bytes,
                    filename="off-the-transcript-simulation-report.pdf",
                    media_type="application/pdf",
                )

            ui.button("Download PDF Report", icon="picture_as_pdf", on_click=_download_pdf).classes(
                "v2-btn-secondary w-full q-mt-sm"
            )

        ui.separator().classes("bg-[#DFE5DF] q-my-sm")
        with ui.row().classes("w-full items-center justify-between gap-3 flex-wrap"):
            version_str = (metadata or {}).get("version") or "1.0.0"
            ui.label(f"Model v{version_str} · Uncalibrated Random Forest (10 baseline predictors)").classes("v2-meta")
            ui.link("Read full Responsible AI limitations ->", "/responsible-ai").classes(
                "text-[12px] font-semibold text-[#214E44] no-underline hover:underline"
            )


async def render_screening_page(active_path: str = "/screening") -> None:
    metadata, _ = await api_get("/api/models/metadata")
    profiles_res, profiles_err = await api_get("/api/demo/profiles")
    currencies_res, _ = await api_get("/api/demo/currencies")
    currency_items = (currencies_res or {}).get("currencies", [])
    currency_options: dict[str, str] = (
        {str(c["code"]): str(c["label"]) for c in currency_items if c.get("code") and c.get("label")}
        or dict(LIVING_COST_CURRENCIES)
    )

    with app_shell(active_path):
        page_header(SCREENING_COPY["eyebrow"], SCREENING_COPY["title"], SCREENING_COPY["subtitle"])
        non_clinical_banner(SCREENING_COPY["privacy_notice"])

        items = (profiles_res or {}).get("profiles", []) if not profiles_err else []
        preset_map = {p["id"]: p for p in items}

        ui.element("div").classes("q-mt-sm")
        with ui.tabs().classes("v2-tabs") as tabs:
            tab_single = ui.tab("Single Entry")
            tab_compare = ui.tab("Scenario Comparison")
            tab_how = ui.tab("How It Works")

        with ui.tab_panels(tabs, value=tab_single, on_change=lambda _e: dispatch_chart_resize()).classes("v2-tab-panels w-full"):
            # -----------------------------------------------------------------
            # TAB 1: Single Entry (55:45 split, manual entry without presets)
            # -----------------------------------------------------------------
            with ui.tab_panel(tab_single):
                initial_feats = dict(EMPTY_FEATURES)
                client_state: dict[str, Any] = {
                    "has_run": False,
                    "last_feats": None,
                    "loading_lock": False,
                    "in_flight": False,
                }

                with ui.element("div").classes("v2-screening-split"):
                    # Left Panel (55%): Inputs
                    with ui.card().classes("v2-card p-5"):
                        ui.label("HYPOTHETICAL STUDENT CONTEXT").classes("v2-eyebrow")
                        card_heading("Enter all 10 approved predictors", level=2)

                        stale_banner = ui.row().props('role="status" aria-live="polite"').classes("v2-notice-banner q-mt-xs")
                        with stale_banner:
                            ui.icon("update").props('aria-hidden="true"').classes("text-[18px] text-[#8F6522] shrink-0")
                            ui.label("Inputs changed since the last simulation. Click Run Simulation to refresh the score.").classes("text-[12px]")
                        stale_banner.set_visibility(False)

                        def _on_control_change() -> None:
                            if client_state["loading_lock"] or not client_state["has_run"]:
                                return
                            cur_feats, val_err = _read_controls(controls, currency_options)
                            if val_err or cur_feats is None:
                                stale_banner.set_visibility(True)
                                return
                            stale_banner.set_visibility(cur_feats != client_state["last_feats"])

                        controls = _build_predictor_form(initial_feats, _on_control_change, currency_options)

                        with ui.row().classes("w-full items-center gap-3 q-mt-md flex-wrap"):
                            run_btn = ui.button("Run Simulation", icon="play_arrow").classes("v2-btn-primary grow")
                            clear_btn = ui.button("Clear Inputs", icon="restart_alt").classes("v2-btn-secondary")

                    # Right Panel (45%): Sticky Output & Interpretation
                    with ui.card().classes("v2-card p-5 v2-screening-sticky"):
                        ui.label("MODEL OUTPUT & INTERPRETATION").classes("v2-eyebrow")
                        card_heading("Three-zone research score spectrum", level=2)
                        ui.separator().classes("bg-[#DFE5DF] q-my-sm")
                        output_box = ui.column().props('aria-live="polite"').classes("w-full gap-3")

                    async def _run_single_sim() -> None:
                        if client_state["in_flight"]:
                            return
                        feats, val_err = _read_controls(controls, currency_options)
                        if val_err or feats is None:
                            client_state["has_run"] = False
                            client_state["last_feats"] = None
                            stale_banner.set_visibility(False)
                            output_box.clear()
                            with output_box:
                                error_banner("Invalid input", val_err or "Check numeric bounds.")
                            return

                        client_state["in_flight"] = True
                        run_btn.disable()
                        clear_btn.disable()
                        stale_banner.set_visibility(False)
                        output_box.clear()
                        with output_box:
                            loading_skeleton("Evaluating hypothetical student context via POST /api/demo/inference (first load may take a few seconds)...")

                        try:
                            res, req_err = await api_post(
                                "/api/demo/inference",
                                {"profile_id": CUSTOM_PROFILE_ID, "features": feats},
                            )
                        finally:
                            client_state["in_flight"] = False
                            run_btn.enable()
                            clear_btn.enable()

                        output_box.clear()
                        if req_err or res is None:
                            # Never leave a previous prediction masquerading as current after an error.
                            client_state["has_run"] = False
                            client_state["last_feats"] = None
                            with output_box:
                                error_banner("Simulation request failed", req_err or "Unknown API error.")
                                ui.button("Retry Simulation", icon="refresh", on_click=_run_single_sim).classes("v2-btn-secondary q-mt-xs")
                            return

                        client_state["has_run"] = True
                        client_state["last_feats"] = feats
                        _render_simulation_output(output_box, res, feats, metadata, stale_banner)

                    def _clear_single() -> None:
                        client_state["loading_lock"] = True
                        _apply_features_to_controls(controls, EMPTY_FEATURES)
                        client_state["loading_lock"] = False
                        client_state["has_run"] = False
                        client_state["last_feats"] = None
                        stale_banner.set_visibility(False)
                        _render_initial_placeholder(output_box)

                    run_btn.on_click(_run_single_sim)
                    clear_btn.on_click(_clear_single)

                    # Intentional initial placeholder (no unsolicited inference on initial page load).
                    _render_initial_placeholder(output_box)

            # -----------------------------------------------------------------
            # TAB 2: Scenario Comparison (Baseline vs Modified A/B)
            # -----------------------------------------------------------------
            with ui.tab_panel(tab_compare):
                ui.label(
                    "Compare two hypothetical profiles through the inference endpoint. Differences illustrate model sensitivity to changed inputs—not causal effects."
                ).classes("v2-body q-mb-md")

                cmp_state = {"in_flight": False}
                base_init = _comparison_default_features(items)
                mod_init = dict(base_init)
                mod_init["friend_circle"] = "No" if mod_init.get("friend_circle") == "Yes" else "Yes"
                mod_init["CGPA"] = 2.90

                with ui.element("div").classes("v2-grid-2"):
                    with ui.card().classes("v2-card p-5"):
                        ui.label("SCENARIO A · BASELINE PROFILE").classes("v2-eyebrow")
                        card_heading("Baseline inputs", level=2, classes="v2-section-title q-mt-xs")
                        controls_a = _build_predictor_form(base_init, lambda: None, currency_options)
                    with ui.card().classes("v2-card p-5"):
                        ui.label("SCENARIO B · MODIFIED PROFILE").classes("v2-eyebrow")
                        card_heading("Modified inputs", level=2, classes="v2-section-title q-mt-xs")
                        controls_b = _build_predictor_form(mod_init, lambda: None, currency_options)

                compare_btn = ui.button("Run Scenario Comparison", icon="compare_arrows").classes("v2-btn-primary q-mt-md")
                compare_output = ui.column().props('aria-live="polite"').classes("w-full q-mt-md gap-4")
                with compare_output:
                    empty_banner(
                        "Ready to compare scenarios",
                        "Adjust either profile above and click Run Scenario Comparison to query the backend for both scenarios.",
                    )

                async def _run_comparison() -> None:
                    if cmp_state["in_flight"]:
                        return
                    feats_a, err_a = _read_controls(controls_a, currency_options)
                    feats_b, err_b = _read_controls(controls_b, currency_options)
                    compare_output.clear()
                    if err_a or feats_a is None or err_b or feats_b is None:
                        with compare_output:
                            error_banner("Invalid comparison input", err_a or err_b or "Check profile inputs.")
                        return
                    cmp_state["in_flight"] = True
                    compare_btn.disable()
                    with compare_output:
                        loading_skeleton("Evaluating Scenario A and Scenario B via POST /api/demo/inference...")
                    try:
                        res_a, req_err_a = await api_post("/api/demo/inference", {"profile_id": "scenario_a", "features": feats_a})
                        res_b, req_err_b = await api_post("/api/demo/inference", {"profile_id": "scenario_b", "features": feats_b})
                    finally:
                        cmp_state["in_flight"] = False
                        compare_btn.enable()
                    compare_output.clear()

                    if req_err_a or req_err_b or not res_a or not res_b:
                        with compare_output:
                            error_banner("Comparison failed", req_err_a or req_err_b or "Backend API unavailable.")
                            ui.button("Retry Comparison", icon="refresh", on_click=_run_comparison).classes("v2-btn-secondary q-mt-xs")
                        return

                    pred_a = res_a.get("prediction")
                    pred_b = res_b.get("prediction")
                    if not pred_a or not pred_b:
                        with compare_output:
                            error_banner("Model artifact unavailable", res_a.get("message") or "Missing prediction payload.")
                        return

                    score_a = float(pred_a["probability_percent"])
                    score_b = float(pred_b["probability_percent"])
                    fmt_a = format_score_display(pred_a.get("probability"), score_a, pred_a["risk_band_key"])
                    fmt_b = format_score_display(pred_b.get("probability"), score_b, pred_b["risk_band_key"])
                    delta_pp = round(score_b - score_a, 1)
                    sign = "+" if delta_pp >= 0 else ""

                    changed_rows = [
                        {
                            "Variable": "Living Cost Currency" if k == "Cost_currency" else str(PREDICTOR_FIELD_META[k]["label"]),
                            "Scenario A": str(feats_a[k]),
                            "Scenario B": str(feats_b[k]),
                        }
                        for k in ALL_FORM_KEYS
                        if feats_a[k] != feats_b[k]
                    ]

                    with compare_output:
                        band_short = {
                            "lower": "Lower (< 0.20)",
                            "gray_zone": "Gray (0.20 to < 0.35)",
                            "elevated": "Elevated (>= 0.35)",
                        }
                        label_a = band_short.get(pred_a["risk_band_key"], pred_a["risk_band_label"])
                        label_b = band_short.get(pred_b["risk_band_key"], pred_b["risk_band_label"])
                        with ui.element("div").classes("v2-grid-3"):
                            with ui.card().classes("v2-card p-5"):
                                ui.label("SCENARIO A SCORE").classes("v2-eyebrow")
                                ui.label(str(fmt_a["display_text"])).classes("v2-kpi-value q-mt-xs")
                                ui.label(label_a).classes(f"{band_pill_class(pred_a['risk_band_key'])} q-mt-sm")
                            with ui.card().classes("v2-card p-5"):
                                ui.label("SCENARIO B SCORE").classes("v2-eyebrow")
                                ui.label(str(fmt_b["display_text"])).classes("v2-kpi-value q-mt-xs")
                                ui.label(label_b).classes(f"{band_pill_class(pred_b['risk_band_key'])} q-mt-sm")
                            with ui.card().classes("v2-card-muted p-5"):
                                ui.label("MODEL SENSITIVITY DELTA").classes("v2-eyebrow")
                                ui.label(f"{sign}{delta_pp:.1f} pp").classes("v2-kpi-value q-mt-xs")
                                short_a = label_a.split(" (")[0]
                                short_b = label_b.split(" (")[0]
                                band_shift = (
                                    f"{short_a} -> {short_b}"
                                    if pred_a["risk_band_key"] != pred_b["risk_band_key"]
                                    else f"Remains in {short_a} band"
                                )
                                ui.label(f"{band_shift} · Non-causal model sensitivity").classes("v2-meta q-mt-sm")

                        if changed_rows:
                            with ui.card().classes("v2-card p-5 w-full"):
                                card_heading("Changed Input Variables", level=3, classes="v2-eyebrow q-mb-sm m-0")
                                make_aggrid(
                                    [
                                        {"headerName": "Input Feature", "field": "Variable", "minWidth": 210},
                                        {"headerName": "Scenario A", "field": "Scenario A", "minWidth": 140},
                                        {"headerName": "Scenario B", "field": "Scenario B", "minWidth": 140},
                                    ],
                                    changed_rows,
                                    height=min(260, 62 + 44 * len(changed_rows)),
                                )

                        warn_a = _english_subgroup_warning(str(feats_a["Relationship_status"]))
                        warn_b = _english_subgroup_warning(str(feats_b["Relationship_status"]))
                        if warn_a or warn_b:
                            warning_callout(
                                "Subgroup reliability limitations apply",
                                warn_a or warn_b or "",
                                live=True,
                            )

                compare_btn.on_click(_run_comparison)

            # -----------------------------------------------------------------
            # TAB 3: How It Works
            # -----------------------------------------------------------------
            with ui.tab_panel(tab_how):
                with ui.element("div").classes("v2-grid-2"):
                    with ui.card().classes("v2-card p-6"):
                        ui.label("SCORING MECHANISM").classes("v2-eyebrow")
                        card_heading("Uncalibrated Random Forest Probability + 3-Zone Policy", level=2)
                        ui.label(
                            "Inputs pass through a frozen Scikit-learn pipeline (200 entropy trees, min_samples_split=10, trained strictly on the 3,571-row training split). "
                            "Native tree-ensemble probabilities achieved lower Brier score (0.1715 holdout; 0.1671 OOF) than sigmoid or isotonic post-hoc wrappers, "
                            "though the scores remain uncalibrated statistical outputs rather than clinical probabilities."
                        ).classes("v2-body q-mt-sm")
                    with ui.card().classes("v2-card p-6"):
                        ui.label("PRIVACY & BOUNDARY RULES").classes("v2-eyebrow")
                        card_heading("No Logging. No Persistence. No Clinical Claims.", level=2)
                        ui.label(
                            "Inputs exist only within your active client session, are evaluated in memory via POST /api/demo/inference, and are never written to localStorage, cookies, "
                            "files, or databases. Lower (<0.20) is never labeled safe, and Elevated (>=0.35) is never labeled a diagnosis."
                        ).classes("v2-body q-mt-sm")
