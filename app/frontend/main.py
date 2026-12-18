"""NiceGUI Frontend V2 multipage research application and Student Context Simulator."""

from __future__ import annotations

import importlib.util
import os
import pkgutil
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Python 3.14 compatibility shim required before importing NiceGUI / vbuild.
if not hasattr(pkgutil, "find_loader"):
    pkgutil.find_loader = importlib.util.find_spec  # type: ignore[attr-defined]

from nicegui import app, ui

from frontend.pages.explorer import render_explorer_page
from frontend.pages.findings import render_findings_page
from frontend.pages.methodology import render_methodology_page
from frontend.pages.observatory import render_observatory_page
from frontend.pages.overview import render_overview_page
from frontend.pages.responsible_ai import render_responsible_ai_page
from frontend.pages.screening import render_screening_page
from frontend.theme import register_global_theme

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
if ASSETS_DIR.exists():
    app.add_static_files("/assets", str(ASSETS_DIR))

register_global_theme()


# Canonical V2 routes
@ui.page("/")
async def overview_route() -> None:
    await render_overview_page()


@ui.page("/screening")
async def screening_route() -> None:
    await render_screening_page("/screening")


@ui.page("/explore")
async def explore_route() -> None:
    await render_explorer_page("/explore")


@ui.page("/findings")
async def findings_route() -> None:
    await render_findings_page("/findings")


@ui.page("/observatory")
async def observatory_route() -> None:
    await render_observatory_page("/observatory")


@ui.page("/responsible-ai")
async def responsible_ai_route() -> None:
    await render_responsible_ai_page("/responsible-ai")


@ui.page("/methodology")
async def methodology_route() -> None:
    await render_methodology_page("/methodology")


# Backward-compatible aliases from Frontend V1
@ui.page("/playground")
async def playground_alias_route() -> None:
    await render_screening_page("/playground")


@ui.page("/between-the-lines")
async def between_the_lines_alias_route() -> None:
    await render_findings_page("/between-the-lines")


@ui.page("/under-the-hood")
async def under_the_hood_alias_route() -> None:
    await render_methodology_page("/under-the-hood")


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        host=os.getenv("WEB_HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", os.getenv("WEB_PORT", "8080"))),
        title="off the transcript.",
        favicon="🪶",
        show=False,
        reload=False,
    )
