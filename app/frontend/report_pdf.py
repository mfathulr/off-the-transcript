"""Compact 1-page editorial PDF report generator for Screening Lab simulations."""

from __future__ import annotations

import io
import textwrap
from datetime import datetime
from typing import Any

import matplotlib
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch, Rectangle

matplotlib.use("Agg")

from frontend.components.score_spectrum import format_score_display
from frontend.content.strings import SCREENING_COPY

BAND_FILL = {
    "lower": "#85A99C",
    "gray_zone": "#D8B574",
    "elevated": "#C78B83",
}

BAND_LABELS = {
    "lower": "Lower Score Band (< 0.20)",
    "gray_zone": "Gray Uncertainty Band (0.20 to < 0.35)",
    "elevated": "Elevated Score Band (>= 0.35)",
}


def _clean_text(value: Any, fallback: str = "Not specified", max_len: int = 80) -> str:
    txt = " ".join(str(value or "").split()).strip()
    if not txt:
        return fallback
    return txt[: max_len - 3] + "..." if len(txt) > max_len else txt


def _format_living_cost(features: dict[str, Any]) -> str:
    cur = str(features.get("Cost_currency") or "IDR").upper()
    raw_val = features.get("Cost_without_study")
    if raw_val is None:
        return "Not specified"
    num = float(raw_val)
    if num == int(num):
        return f"{int(num):,} {cur}"
    return f"{num:,.2f} {cur}"


def _render_report_figure(
    *,
    participant_name: str,
    university_name: str,
    submitted_features: dict[str, Any],
    result: dict[str, Any],
    metadata: dict[str, Any] | None = None,
    band_guidance: str | None = None,
    subgroup_warning: str | None = None,
) -> Figure:
    """Build the single-page A4 editorial Figure for the simulation report."""
    pred = result.get("prediction") or {}
    band_key = str(pred.get("risk_band_key") or "gray_zone")
    prob_pct = float(pred.get("probability_percent", 0.0))
    raw_prob = float(pred["probability"]) if pred.get("probability") is not None else None
    fmt = format_score_display(raw_prob, prob_pct, band_key)

    band_title = BAND_LABELS.get(band_key, str(pred.get("risk_band_label") or "Model Score Band"))
    guidance_text = band_guidance or SCREENING_COPY["band_descriptions"].get(
        band_key, SCREENING_COPY["band_descriptions"]["gray_zone"]
    )
    holdout_bands = (metadata or {}).get("risk_bands", {}).get("holdout", [])
    matching_band = next((b for b in holdout_bands if b.get("band_key") == band_key), None)
    version_str = (metadata or {}).get("version") or "1.0.0"

    name_clean = _clean_text(participant_name, max_len=34)
    univ_clean = _clean_text(university_name, max_len=36)
    timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    # A4 portrait (8.27 x 11.69 inches)
    fig = Figure(figsize=(8.27, 11.69), dpi=150, facecolor="#F5F6F2")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Background canvas
    ax.add_patch(Rectangle((0.0, 0.0), 1.0, 1.0, facecolor="#F5F6F2", edgecolor="none"))

    def _card(x: float, y: float, w: float, h: float, fc: str = "#FFFFFF", ec: str = "#DFE5DF", r: float = 0.012) -> None:
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle=f"round,pad=0,rounding_size={r}",
                facecolor=fc,
                edgecolor=ec,
                linewidth=1.0,
            )
        )

    # 1. Header Band
    _card(0.055, 0.885, 0.89, 0.075, fc="#214E44", ec="#214E44", r=0.014)
    ax.text(0.078, 0.931, "off the transcript.", fontsize=17, fontweight="bold", fontfamily="serif", color="#FFFFFF", va="center")
    ax.text(
        0.078,
        0.903,
        "Student Mental Health Research · Screening Simulation Report",
        fontsize=8.5,
        fontfamily="sans-serif",
        color="#DCE7E2",
        va="center",
    )

    _card(0.645, 0.922, 0.28, 0.025, fc="#2C5D52", ec="#85A99C", r=0.008)
    ax.text(0.785, 0.9345, "EDUCATIONAL · NON-CLINICAL", fontsize=7.0, fontweight="bold", color="#FFFFFF", ha="center", va="center")
    ax.text(0.925, 0.903, f"Generated: {timestamp_str}", fontsize=7.5, color="#C8D8D1", ha="right", va="center")

    # 2. Respondent & Model Context Strip
    _card(0.055, 0.812, 0.89, 0.060, fc="#EDF1EC", ec="#DFE5DF", r=0.012)
    meta_cols = [
        ("NAME / CASE LABEL", name_clean, 0.078),
        ("UNIVERSITY / INSTITUTION", univ_clean, 0.385),
        ("MODEL ARTIFACT", f"Random Forest v{version_str}", 0.705),
    ]
    for label_txt, val_txt, xpos in meta_cols:
        ax.text(xpos, 0.854, label_txt, fontsize=6.8, fontweight="bold", color="#52645D", va="center")
        ax.text(xpos, 0.831, val_txt, fontsize=9.2, fontweight="bold", color="#183F3B", va="center")

    # 3. Result Summary & Three-Zone Score Spectrum
    _card(0.055, 0.565, 0.89, 0.233, fc="#FFFFFF", ec="#DFE5DF", r=0.014)
    ax.text(0.078, 0.777, "UNCALIBRATED MODEL SCORE", fontsize=7.5, fontweight="bold", color="#52645D", va="center")
    ax.text(0.078, 0.735, str(fmt["display_text"]), fontsize=24, fontweight="bold", color="#183F3B", va="center")

    pill_color = BAND_FILL.get(band_key, "#D8B574")
    _card(0.575, 0.725, 0.345, 0.036, fc=pill_color, ec=pill_color, r=0.016)
    ax.text(0.7475, 0.743, band_title, fontsize=8.3, fontweight="bold", color="#183F3B", ha="center", va="center")

    # Horizontal 3-Zone Bar
    bar_x, bar_y, bar_w, bar_h = 0.078, 0.684, 0.844, 0.016
    ax.add_patch(Rectangle((bar_x, bar_y), bar_w * 0.20, bar_h, facecolor="#85A99C", edgecolor="none"))
    ax.add_patch(Rectangle((bar_x + bar_w * 0.20, bar_y), bar_w * 0.15, bar_h, facecolor="#D8B574", edgecolor="none"))
    ax.add_patch(Rectangle((bar_x + bar_w * 0.35, bar_y), bar_w * 0.65, bar_h, facecolor="#C78B83", edgecolor="none"))

    marker_pct = fmt.get("marker_percent")
    if marker_pct is not None:
        mx = bar_x + bar_w * max(0.0, min(100.0, float(marker_pct))) / 100.0
        ax.plot([mx, mx], [bar_y - 0.006, bar_y + bar_h + 0.006], color="#183F3B", linewidth=2.4)

    for tick_txt, rel_x, align in [
        ("0%", 0.0, "left"),
        ("Lower < 20%", 0.10, "center"),
        ("Gray 20-35%", 0.275, "center"),
        ("Elevated >= 35%", 0.68, "center"),
        ("100%", 1.0, "right"),
    ]:
        ax.text(bar_x + bar_w * rel_x, bar_y - 0.014, tick_txt, fontsize=7.0, color="#52645D", ha=align, va="center")

    wrapped_guidance = "\n".join(textwrap.wrap(guidance_text, width=102))
    ax.text(0.078, 0.652, wrapped_guidance, fontsize=8.1, color="#183F3B", va="top", linespacing=1.32)

    if matching_band:
        cohort_line = (
            f"Observed holdout cohort in this band (n=893): {matching_band['yes_count']} / {matching_band['n']} records "
            f"({matching_band['observed_yes_percent']:.1f}%) carried Depression=Yes ({matching_band['share_percent']:.1f}% of holdout)."
        )
        _card(0.078, 0.576, 0.844, 0.032, fc="#EDF1EC", ec="#DFE5DF", r=0.008)
        ax.text(0.092, 0.592, cohort_line, fontsize=7.6, color="#183F3B", va="center")

    # 4. Submitted 10 Predictors Grid
    _card(0.055, 0.265, 0.89, 0.285, fc="#FFFFFF", ec="#DFE5DF", r=0.014)
    ax.text(0.078, 0.531, "SUBMITTED CONTEXT INPUTS (10 PREDICTORS)", fontsize=7.5, fontweight="bold", color="#52645D", va="center")

    rows = [
        ("Age", f"{submitted_features.get('Age', '—')} years", "Gender", str(submitted_features.get("Gender", "—"))),
        (
            "Family Economic Background",
            str(submitted_features.get("Family_background", "—")),
            "Marital Status",
            str(submitted_features.get("Marital_status", "—")),
        ),
        (
            "Cumulative GPA",
            f"{float(submitted_features['CGPA']):.2f} / 4.00" if submitted_features.get("CGPA") is not None else "—",
            "Current Semester",
            str(submitted_features.get("Current_semester", "—")),
        ),
        (
            "Relationship Status",
            str(submitted_features.get("Relationship_status", "—")),
            "Active Friend Circle",
            str(submitted_features.get("friend_circle", "—")),
        ),
        (
            "Living Arrangement",
            str(submitted_features.get("Living_style", "—")),
            "Monthly Living Cost",
            _format_living_cost(submitted_features),
        ),
    ]

    row_top = 0.506
    row_h = 0.045
    for idx, (k1, v1, k2, v2) in enumerate(rows):
        ry = row_top - idx * row_h
        bg = "#F8FAF7" if idx % 2 == 0 else "#FFFFFF"
        ax.add_patch(Rectangle((0.075, ry - row_h + 0.004), 0.85, row_h - 0.004, facecolor=bg, edgecolor="#EEF2EE", linewidth=0.6))
        ax.text(0.088, ry - 0.011, k1, fontsize=7.2, color="#52645D", va="center")
        ax.text(0.088, ry - 0.028, v1, fontsize=8.8, fontweight="bold", color="#183F3B", va="center")
        ax.text(0.515, ry - 0.011, k2, fontsize=7.2, color="#52645D", va="center")
        ax.text(0.515, ry - 0.028, v2, fontsize=8.8, fontweight="bold", color="#183F3B", va="center")

    # 5. Responsible AI & Subgroup Limitations Box
    warn_lines: list[str] = []
    if subgroup_warning:
        warn_lines.extend(textwrap.wrap(subgroup_warning, width=98))
    warn_lines.extend(
        textwrap.wrap(
            "Intended use & limitations: Scores are uncalibrated research estimates (holdout ROC-AUC 0.7346, Brier 0.1715) "
            "from observational survey data—never a medical diagnosis. In training data, 45.5% of identical socio-demographic "
            "profiles contain both Yes and No outcomes due to unrecorded psychological factors.",
            width=98,
        )
    )
    _card(0.055, 0.078, 0.89, 0.172, fc="#FAF5EA" if subgroup_warning else "#EDF1EC", ec="#D8B574" if subgroup_warning else "#DFE5DF", r=0.012)
    ax.text(
        0.078,
        0.231,
        "RESPONSIBLE AI DISCLOSURES & SUBGROUP CAVEATS",
        fontsize=7.4,
        fontweight="bold",
        color="#6E4B15" if subgroup_warning else "#52645D",
        va="center",
    )
    ax.text(0.078, 0.212, "\n".join(warn_lines[:8]), fontsize=7.6, color="#183F3B", va="top", linespacing=1.35)

    # 6. Footer
    ax.plot([0.055, 0.945], [0.055, 0.055], color="#DFE5DF", linewidth=0.9)
    ax.text(0.055, 0.038, "off the transcript. · Educational Machine Learning Research Simulation", fontsize=7.2, color="#52645D", va="center")
    ax.text(0.945, 0.038, "Ephemeral export · No inputs saved", fontsize=7.2, color="#52645D", ha="right", va="center")

    return fig


def build_screening_report_pdf(
    *,
    participant_name: str,
    university_name: str,
    submitted_features: dict[str, Any],
    result: dict[str, Any],
    metadata: dict[str, Any] | None = None,
    band_guidance: str | None = None,
    subgroup_warning: str | None = None,
) -> bytes:
    """Render a compact single-page A4 vector PDF summarizing the simulation inputs and score."""
    fig = _render_report_figure(
        participant_name=participant_name,
        university_name=university_name,
        submitted_features=submitted_features,
        result=result,
        metadata=metadata,
        band_guidance=band_guidance,
        subgroup_warning=subgroup_warning,
    )
    buf = io.BytesIO()
    fig.savefig(buf, format="pdf", facecolor=fig.get_facecolor())
    return buf.getvalue()
