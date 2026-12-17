"""Minimal horizontal 3-zone score spectrum with threshold-aware boundary formatting."""

from __future__ import annotations

from typing import Any

from nicegui import ui


def band_pill_class(band_key: str) -> str:
    if band_key == "lower":
        return "v2-pill v2-pill-lower"
    if band_key == "gray_zone":
        return "v2-pill v2-pill-gray"
    return "v2-pill v2-pill-elevated"


def format_score_display(
    probability: float | None,
    probability_percent: float,
    band_key: str,
    lower_cutoff: float = 0.20,
    elevated_cutoff: float = 0.35,
) -> dict[str, Any]:
    """Format model scores without contradicting the backend's authoritative score band.

    When the backend's 4-decimal rounding rounds a borderline unrounded score (e.g., 0.199999 -> 0.2000)
    up onto a band boundary, never display 20.0% beside a '< 0.20' label or draw the marker inside
    the neighboring band.
    """
    raw_prob = float(probability) if probability is not None else float(probability_percent) / 100.0
    pct_val = max(0.0, min(100.0, float(probability_percent)))
    lower_pct = round(lower_cutoff * 100.0, 1)
    elevated_pct = round(elevated_cutoff * 100.0, 1)

    if band_key == "lower":
        boundary_rounded = (
            (probability is not None and raw_prob >= lower_cutoff)
            or (probability is None and pct_val >= lower_pct)
        )
        if boundary_rounded:
            return {
                "display_text": f"< {lower_pct:.1f}% (near boundary)",
                "marker_percent": None,
                "precision_note": (
                    f"Authoritative backend classified this score as Lower (< {lower_cutoff:.2f}), while "
                    "4-decimal API rounding produced 0.2000. Pinpoint marker omitted to avoid boundary overlap."
                ),
            }
        if probability is not None and raw_prob >= lower_cutoff - 0.0005:
            exact_pct = round(raw_prob * 100.0, 2)
            return {
                "display_text": f"{exact_pct:.2f}%",
                "marker_percent": exact_pct,
                "precision_note": None,
            }

    if band_key == "gray_zone":
        boundary_rounded = (
            (probability is not None and raw_prob >= elevated_cutoff)
            or (probability is None and pct_val >= elevated_pct)
        )
        if boundary_rounded:
            return {
                "display_text": f"< {elevated_pct:.1f}% (near boundary)",
                "marker_percent": None,
                "precision_note": (
                    f"Authoritative backend classified this score as Gray (< {elevated_cutoff:.2f}), while "
                    "4-decimal API rounding produced 0.3500. Pinpoint marker omitted to avoid boundary overlap."
                ),
            }
        if probability is not None and raw_prob >= elevated_cutoff - 0.0005:
            exact_pct = round(raw_prob * 100.0, 2)
            return {
                "display_text": f"{exact_pct:.2f}%",
                "marker_percent": exact_pct,
                "precision_note": None,
            }

    return {
        "display_text": f"{pct_val:.1f}%",
        "marker_percent": pct_val,
        "precision_note": None,
    }


def render_score_spectrum(
    probability_percent: float,
    band_key: str,
    band_label: str,
    lower_cutoff_percent: float = 20.0,
    elevated_cutoff_percent: float = 35.0,
    probability: float | None = None,
) -> dict[str, Any]:
    """Render an accessible horizontal 3-zone spectrum with honest boundary handling."""
    formatted = format_score_display(
        probability=probability,
        probability_percent=probability_percent,
        band_key=band_key,
        lower_cutoff=lower_cutoff_percent / 100.0,
        elevated_cutoff=elevated_cutoff_percent / 100.0,
    )
    marker_pct = formatted["marker_percent"]

    with ui.column().classes("w-full gap-3"):
        with ui.row().classes("w-full items-baseline justify-between gap-3 flex-wrap"):
            with ui.column().classes("gap-0"):
                ui.label("Uncalibrated model score").classes("v2-eyebrow")
                ui.label(str(formatted["display_text"])).classes("v2-kpi-value q-mt-xs")
            ui.label(band_label).classes(band_pill_class(band_key))

        with ui.element("div").classes("w-full q-pt-xs"):
            bar = ui.element("div").classes("v2-spectrum-bar w-full").props('role="img" aria-label="Three-zone research score spectrum"')
            with bar:
                ui.element("div").classes("v2-spec-seg-lower")
                ui.element("div").classes("v2-spec-seg-gray")
                ui.element("div").classes("v2-spec-seg-elevated")
                if marker_pct is not None:
                    ui.element("div").classes("v2-spec-marker").style(f"left: {marker_pct:.2f}%")
            with ui.row().classes("w-full justify-between q-mt-xs v2-meta v2-mono"):
                ui.label("0%")
                ui.label(f"Lower < {lower_cutoff_percent:.0f}%")
                ui.label(f"Gray {lower_cutoff_percent:.0f}-{elevated_cutoff_percent:.0f}%")
                ui.label(f"Elevated >= {elevated_cutoff_percent:.0f}%")
                ui.label("100%")

        if formatted["precision_note"]:
            ui.label(str(formatted["precision_note"])).classes("v2-meta")

    return formatted
