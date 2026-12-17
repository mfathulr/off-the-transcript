"""Shared multipage application shell (first-focus skip link, semantic nav sidebar, Escape-aware mobile drawer)."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from nicegui import ui

from frontend.config import NAV_GROUPS
from frontend.content.strings import BRAND
from frontend.theme import apply_page_colors, register_global_theme


def _is_active(item_aliases: list[str], active_path: str) -> bool:
    return active_path in item_aliases


def _active_page_label(active_path: str) -> str:
    for group in NAV_GROUPS:
        for item in group["items"]:  # type: ignore[index]
            if active_path in item["aliases"]:  # type: ignore[index]
                return str(item["label"])  # type: ignore[index]
    return "Overview"


@contextmanager
def app_shell(active_path: str) -> Iterator[None]:
    """Provide the consistent V2.2 navigation shell with WCAG landmarks and mobile drawer controls."""
    register_global_theme()
    apply_page_colors()

    skip_link = ui.html("Skip to main content", tag="a").props('href="#main-content"').classes("v2-skip-link")
    skip_link.on("click", lambda _: ui.run_javascript("document.getElementById('main-content')?.focus()"))
    ui.context.client.on_connect(
        lambda: ui.run_javascript(
            f"const sl = getHtmlElement({skip_link.id}); if (sl && document.body.firstElementChild !== sl) document.body.prepend(sl);"
        )
    )

    drawer = (
        ui.left_drawer(value=None, fixed=True, bordered=True)
        .props("width=248 breakpoint=1024")
        .classes("v2-sidebar p-4")
    )

    def _close_mobile_drawer() -> None:
        drawer.hide()
        ui.run_javascript("document.getElementById('nav-menu-toggle')?.focus()")

    def _handle_key(e) -> None:
        if e.key == "Escape" and e.action.keydown:
            ui.run_javascript(
                f"if (window.innerWidth < 1024) {{"
                f"  const el = getHtmlElement({drawer.id});"
                f"  if (el && !el.parentElement.classList.contains('q-layout--prevent-focus')) {{"
                f"    document.getElementById('mobile-drawer-close')?.click();"
                f"  }}"
                f"}}"
            )

    ui.keyboard(on_key=_handle_key)

    with drawer:
        with ui.column().classes("w-full h-full justify-between gap-4"):
            with ui.column().classes("w-full gap-1"):
                with ui.row().classes("w-full items-center justify-between no-wrap"):
                    ui.link(BRAND["name"], "/").classes("v2-brand-title px-3 pt-1 pb-1")
                    ui.button(icon="close", on_click=_close_mobile_drawer).props(
                        'id="mobile-drawer-close" flat round dense aria-label="Close navigation menu"'
                    ).classes("text-[#183F3B] lg:hidden")
                ui.label(BRAND["subtitle"]).classes("v2-meta px-3 pb-3 border-b border-[#DFE5DF] w-full")

                with ui.element("nav").props('aria-label="Primary navigation"').classes("w-full flex flex-col gap-1"):
                    for group in NAV_GROUPS:
                        ui.label(str(group["group"])).classes("v2-nav-group-label")
                        for item in group["items"]:  # type: ignore[index]
                            active = _is_active(item["aliases"], active_path)  # type: ignore[index]
                            cls = "v2-nav-link v2-nav-link-active" if active else "v2-nav-link"
                            link = ui.link(target=str(item["path"])).classes(cls)  # type: ignore[index]
                            if active:
                                link.props('aria-current="page"')
                            with link:
                                ui.icon(str(item["icon"])).props('aria-hidden="true"').classes("text-[18px]")  # type: ignore[index]
                                ui.label(str(item["label"]))  # type: ignore[index]

            with ui.card().classes("v2-card-muted p-3 w-full"):
                ui.label("RESEARCH SCOPE").classes("v2-eyebrow")
                ui.label("4,464 survey rows · 3,571 train / 893 holdout").classes("v2-meta q-mt-xs")
                ui.label("Uncalibrated non-clinical simulation").classes("v2-meta")

    with ui.header().classes("v2-topbar px-4 md:px-6 flex items-center justify-between"):
        with ui.row().classes("items-center gap-3 no-wrap"):
            ui.button(icon="menu", on_click=drawer.toggle).props(
                'id="nav-menu-toggle" flat round dense aria-label="Toggle navigation menu"'
            ).classes("text-[#183F3B]")
            ui.label(_active_page_label(active_path)).classes("font-semibold text-[15px] text-[#183F3B]")
        with ui.row().classes("items-center gap-3 no-wrap"):
            ui.label("Educational Research · Non-Clinical").classes("v2-pill v2-pill-neutral hidden sm:inline-flex")
            ui.link("Responsible AI", "/responsible-ai").classes("text-[13px] font-semibold text-[#214E44] no-underline hover:underline")

    with ui.element("div").props('id="main-content" tabindex="-1"').classes("v2-main-shell flex flex-col"):
        yield
        ui.separator().classes("q-mt-xl bg-[#DFE5DF]")
        with ui.element("footer").classes("w-full pt-4"):
            with ui.row().classes("w-full items-center justify-between gap-4 flex-wrap"):
                ui.label(BRAND["footer_note"]).classes("v2-meta")
                with ui.element("nav").props('aria-label="Footer navigation"').classes("flex items-center gap-4"):
                    ui.link("About Project", "/methodology").classes("v2-meta font-semibold text-[#214E44] no-underline hover:underline")
                    ui.link("Responsible AI", "/responsible-ai").classes("v2-meta font-semibold text-[#214E44] no-underline hover:underline")
