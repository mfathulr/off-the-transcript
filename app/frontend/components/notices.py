"""Reusable non-clinical notices, accessible alerts, loading skeletons, empty, and error states."""

from __future__ import annotations

from nicegui import ui


def non_clinical_banner(message: str, icon: str = "science") -> None:
    with ui.row().classes("v2-notice-banner"):
        ui.icon(icon).props('aria-hidden="true"').classes("text-[20px] shrink-0 text-[#8F6522]")
        ui.label(message).classes("grow")


def warning_callout(title: str, body: str, icon: str = "warning_amber", live: bool = False) -> None:
    container = ui.column().classes("v2-warning-callout gap-1")
    if live:
        container.props('role="status" aria-live="polite"')
    with container:
        with ui.row().classes("items-center gap-2 no-wrap"):
            ui.icon(icon).props('aria-hidden="true"').classes("text-[18px] shrink-0 text-[#8F6522]")
            ui.label(title).classes("font-semibold text-[13px] text-[#5C4318]")
        ui.label(body).classes("text-[13px] text-[#5C4318]")


def loading_skeleton(label: str = "Running request...") -> None:
    with ui.card().props('role="status" aria-live="polite"').classes("v2-card-muted p-5 w-full"):
        with ui.row().classes("items-center gap-3"):
            ui.spinner(size="sm", color="primary")
            ui.label(label).classes("v2-body")


def error_banner(title: str, detail: str) -> None:
    with ui.card().props('role="alert" aria-live="assertive"').classes("v2-card p-5 border-[#C78B83] bg-[#F8E8E6] w-full"):
        with ui.row().classes("items-start gap-3 no-wrap"):
            ui.icon("error_outline").props('aria-hidden="true"').classes("text-[22px] text-[#632721] shrink-0")
            with ui.column().classes("gap-1"):
                ui.label(title).classes("font-semibold text-[14px] text-[#632721]")
                ui.label(detail).classes("text-[13px] text-[#632721]")


def empty_banner(title: str, message: str) -> None:
    with ui.card().classes("v2-card-muted p-5 w-full"):
        with ui.row().classes("items-start gap-3 no-wrap"):
            ui.icon("inbox").props('aria-hidden="true"').classes("text-[22px] text-[#3F5049] shrink-0")
            with ui.column().classes("gap-1"):
                ui.label(title).classes("font-semibold text-[14px] text-[#183F3B]")
                ui.label(message).classes("v2-body")
