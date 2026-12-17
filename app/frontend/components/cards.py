"""Reusable semantic headings, KPI blocks, validated charts, and AG Grid helper."""

from __future__ import annotations

from collections.abc import Callable
from html import escape
from typing import Any

from nicegui import ui

from frontend.components.notices import empty_banner


def semantic_heading(tag: str, text: str, classes: str) -> ui.html:
    """Render an escaped semantic heading tag (h1/h2/h3) styled by V2 design tokens."""
    safe_tag = tag if tag in {"h1", "h2", "h3", "h4"} else "h2"
    return ui.html(escape(text), tag=safe_tag).classes(classes)


def page_header(eyebrow: str, title: str, subtitle: str) -> None:
    with ui.column().classes("w-full gap-2 q-mb-md"):
        ui.label(eyebrow).classes("v2-eyebrow")
        semantic_heading("h1", title, "v2-page-title")
        ui.label(subtitle).classes("v2-lead")


def section_header(eyebrow: str, title: str, description: str | None = None) -> None:
    with ui.column().classes("w-full gap-1 q-mt-lg q-mb-sm"):
        ui.label(eyebrow).classes("v2-eyebrow")
        semantic_heading("h2", title, "v2-section-title")
        if description:
            ui.label(description).classes("v2-body max-w-3xl")


def card_heading(title: str, level: int = 3, classes: str = "v2-section-title q-mt-xs") -> ui.html:
    tag = "h2" if level == 2 else "h3"
    return semantic_heading(tag, title, classes)


def kpi_card(label: str, value: str, meta: str) -> None:
    with ui.card().classes("v2-card p-4"):
        ui.label(label).classes("v2-eyebrow")
        ui.label(value).classes("v2-kpi-value q-mt-xs q-mb-xs")
        ui.label(meta).classes("v2-meta leading-snug")


def insight_card(kicker: str, title: str, summary: str) -> None:
    with ui.card().classes("v2-card p-5"):
        ui.label(kicker).classes("v2-eyebrow")
        semantic_heading("h3", title, "font-semibold text-[16px] text-[#183F3B] q-mt-sm m-0")
        ui.label(summary).classes("v2-body q-mt-xs")


def render_validated_chart(
    payload: dict[str, Any] | None,
    required_field: str,
    figure_builder: Callable[[dict[str, Any]], Any],
    unavailable_title: str,
    unavailable_detail: str,
) -> bool:
    """Render a Plotly figure only when expected data exists; otherwise show an explicit fallback state."""
    if isinstance(payload, dict) and isinstance(payload.get(required_field), list) and len(payload[required_field]) > 0:
        with ui.element("div").classes("v2-chart-box w-full"):
            ui.plotly(figure_builder(payload)).classes("w-full")
        return True
    empty_banner(unavailable_title, unavailable_detail)
    return False


def make_aggrid(columns: list[dict[str, Any]], rows: list[dict[str, Any]], height: int = 300) -> ui.aggrid:
    normalized_cols = []
    for col in columns:
        c = dict(col)
        if "minWidth" not in c:
            c["minWidth"] = max(92, int(c.get("width", 92)))
        normalized_cols.append(c)
    return (
        ui.aggrid(
            {
                "columnDefs": normalized_cols,
                "rowData": rows,
                "defaultColDef": {
                    "sortable": True,
                    "filter": True,
                    "resizable": True,
                    "flex": 1,
                    "minWidth": 92,
                    "wrapHeaderText": True,
                    "autoHeaderHeight": True,
                },
                "animateRows": True,
            }
        )
        .classes("w-full ag-theme-alpine")
        .style(f"height: {height}px")
    )


def dispatch_chart_resize() -> None:
    """Trigger a browser resize event after tab transitions so Plotly/ECharts reflow cleanly."""
    ui.run_javascript(
        "requestAnimationFrame(() => setTimeout(() => window.dispatchEvent(new Event('resize')), 80))"
    )
