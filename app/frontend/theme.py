"""Frontend V2 design tokens, fonts, Quasar overrides, and explicit responsive CSS grids."""

from __future__ import annotations

from nicegui import ui

HEAD_HTML = """
<meta name="theme-color" content="#214E44">
"""

V2_CSS = r"""
@font-face {
  font-family: 'Instrument Serif';
  font-style: normal;
  font-weight: 400;
  font-display: swap;
  src: url('/assets/fonts/instrument-serif-latin-400-normal.woff2') format('woff2');
}
@font-face {
  font-family: 'DM Sans';
  font-style: normal;
  font-weight: 400;
  font-display: swap;
  src: url('/assets/fonts/dm-sans-latin-400-normal.woff2') format('woff2');
}
@font-face {
  font-family: 'DM Sans';
  font-style: normal;
  font-weight: 500;
  font-display: swap;
  src: url('/assets/fonts/dm-sans-latin-500-normal.woff2') format('woff2');
}
@font-face {
  font-family: 'DM Sans';
  font-style: normal;
  font-weight: 600;
  font-display: swap;
  src: url('/assets/fonts/dm-sans-latin-600-normal.woff2') format('woff2');
}
@font-face {
  font-family: 'DM Sans';
  font-style: normal;
  font-weight: 700;
  font-display: swap;
  src: url('/assets/fonts/dm-sans-latin-700-normal.woff2') format('woff2');
}
@font-face {
  font-family: 'JetBrains Mono';
  font-style: normal;
  font-weight: 400;
  font-display: swap;
  src: url('/assets/fonts/jetbrains-mono-latin-400-normal.woff2') format('woff2');
}
@font-face {
  font-family: 'JetBrains Mono';
  font-style: normal;
  font-weight: 600;
  font-display: swap;
  src: url('/assets/fonts/jetbrains-mono-latin-600-normal.woff2') format('woff2');
}

:root {
  --bg-canvas: #F5F6F2;
  --bg-surface: #FFFFFF;
  --bg-muted: #EDF1EC;
  --border-subtle: #DFE5DF;
  --forest: #214E44;
  --forest-hover: #183F3B;
  --sage: #85A99C;
  --ink: #183F3B;
  --ink-secondary: #3F5049;
  --ink-muted: #4B5953;
  --band-lower: #85A99C;
  --band-gray: #D8B574;
  --band-elevated: #C78B83;
  --font-display: 'Instrument Serif', Georgia, serif;
  --font-sans: 'DM Sans', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}

.v2-skip-link {
  position: fixed;
  top: -100px;
  left: 16px;
  z-index: 9999;
  background: var(--forest);
  color: #FFFFFF !important;
  padding: 10px 16px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  text-decoration: none;
  transition: top 120ms ease;
}
.v2-skip-link:focus {
  top: 12px;
  outline: 2px solid #FFFFFF !important;
  outline-offset: 2px;
}

* { box-sizing: border-box; }

html, body, #app, .q-layout, .q-page-container, .q-page {
  background-color: var(--bg-canvas) !important;
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 15px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}

.nicegui-content {
  width: 100% !important;
  max-width: none !important;
  padding: 0 !important;
  margin: 0 !important;
}

/* Override Quasar default blue header & drawer */
.v2-topbar.q-header {
  height: 64px !important;
  background: rgba(255, 255, 255, 0.94) !important;
  color: var(--ink) !important;
  border-bottom: 1px solid var(--border-subtle) !important;
  backdrop-filter: blur(10px);
  box-shadow: none !important;
}

.v2-sidebar.q-drawer {
  background: var(--bg-surface) !important;
  color: var(--ink) !important;
  border-right: 1px solid var(--border-subtle) !important;
}

.v2-main-shell {
  width: 100%;
  max-width: 1440px;
  margin: 0 auto;
  padding: 20px 32px 56px;
  animation: v2-fade-in 220ms ease-out both;
}

@keyframes v2-fade-in {
  from { opacity: 0; transform: translateY(4px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Brand & Navigation */
.v2-brand-title {
  font-family: var(--font-display);
  font-size: 26px;
  line-height: 1.05;
  letter-spacing: -0.02em;
  color: var(--ink);
  text-decoration: none;
}

.v2-nav-group-label {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--ink-muted);
  padding: 12px 12px 6px;
}

.v2-nav-link {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 40px;
  padding: 8px 12px;
  border-radius: 10px;
  color: var(--ink-secondary) !important;
  font-size: 14px;
  font-weight: 500;
  text-decoration: none !important;
  border-left: 3px solid transparent;
  transition: background-color 160ms ease, color 160ms ease;
}

.v2-nav-link:hover {
  background: var(--bg-muted);
  color: var(--ink) !important;
}

.v2-nav-link-active {
  background: var(--bg-muted);
  color: var(--forest) !important;
  font-weight: 600;
  border-left-color: var(--forest);
}

/* Typography Scale */
.v2-eyebrow {
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--forest);
}

.v2-hero-title {
  font-family: var(--font-display);
  font-size: clamp(40px, 4.4vw, 56px);
  line-height: 1.02;
  letter-spacing: -0.025em;
  color: var(--ink);
  font-weight: 400;
  margin: 0;
}

.v2-page-title {
  font-family: var(--font-display);
  font-size: clamp(32px, 3.2vw, 42px);
  line-height: 1.08;
  letter-spacing: -0.02em;
  color: var(--ink);
  font-weight: 400;
  margin: 0;
}

.v2-section-title {
  font-family: var(--font-sans);
  font-size: 20px;
  font-weight: 600;
  line-height: 1.3;
  letter-spacing: -0.015em;
  color: var(--ink);
}

.v2-lead {
  font-size: 16px;
  line-height: 1.65;
  color: var(--ink-secondary);
  max-width: 68ch;
}

.v2-body {
  font-size: 14px;
  line-height: 1.65;
  color: var(--ink-secondary);
}

.v2-meta {
  font-size: 12px;
  line-height: 1.5;
  color: var(--ink-muted);
}

.v2-kpi-value {
  font-family: var(--font-sans);
  font-size: clamp(24px, 2.2vw, 30px);
  font-weight: 700;
  line-height: 1.1;
  letter-spacing: -0.02em;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}

.v2-mono {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}

/* Surfaces & Cards */
.v2-card {
  background: var(--bg-surface) !important;
  border: 1px solid var(--border-subtle) !important;
  border-radius: 14px !important;
  box-shadow: 0 1px 2px rgba(24, 63, 59, 0.04) !important;
  width: 100%;
  min-width: 0;
}

.v2-card-muted {
  background: var(--bg-muted) !important;
  border: 1px solid var(--border-subtle) !important;
  border-radius: 12px !important;
  box-shadow: none !important;
  width: 100%;
  min-width: 0;
}

.v2-notice-banner {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 14px 16px;
  border-radius: 12px;
  border: 1px solid #DFC79A;
  background: #FBF6EA;
  color: #5C4318;
  font-size: 13px;
  line-height: 1.55;
  width: 100%;
}

.v2-warning-callout {
  padding: 14px 16px;
  border-radius: 12px;
  border: 1px solid #DFC79A;
  border-left: 4px solid #C28E36;
  background: #FBF6EA;
  color: #5C4318;
  font-size: 13px;
  line-height: 1.55;
  width: 100%;
}

/* Score Band Badges */
.v2-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 11px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  line-height: 1.4;
  border: 1px solid transparent;
}
.v2-pill-neutral { background: var(--bg-muted); color: var(--forest); border-color: var(--border-subtle); }
.v2-pill-lower { background: #E7F0EC; color: #183F3B; border-color: #85A99C; }
.v2-pill-gray { background: #FAF1DE; color: #5C4318; border-color: #D8B574; }
.v2-pill-elevated { background: #F8E8E6; color: #632721; border-color: #C78B83; }

/* Buttons */
.v2-btn-primary.q-btn {
  min-height: 42px;
  padding: 0 20px !important;
  border-radius: 10px !important;
  background: var(--forest) !important;
  color: #FFFFFF !important;
  font-weight: 600 !important;
  text-transform: none !important;
  letter-spacing: -0.01em !important;
  transition: background-color 160ms ease, transform 160ms ease !important;
}
.v2-btn-primary.q-btn:hover { background: var(--forest-hover) !important; }

.v2-btn-secondary.q-btn {
  min-height: 42px;
  padding: 0 18px !important;
  border-radius: 10px !important;
  background: var(--bg-surface) !important;
  color: var(--ink) !important;
  border: 1px solid var(--border-subtle) !important;
  font-weight: 600 !important;
  text-transform: none !important;
}
.v2-btn-secondary.q-btn:hover { background: var(--bg-muted) !important; }

/* Explicit Responsive CSS Grids (never rely on Tailwind breakpoint conflicts) */
.v2-grid-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
  width: 100%;
}
.v2-grid-3 {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
  width: 100%;
}
.v2-grid-4 {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  width: 100%;
}
.v2-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(0, 0.9fr);
  gap: 24px;
  align-items: start;
  width: 100%;
}
.v2-screening-split {
  display: grid;
  grid-template-columns: minmax(0, 55fr) minmax(0, 45fr);
  gap: 20px;
  align-items: start;
  width: 100%;
}
.v2-form-grid-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px 14px;
  width: 100%;
}
@media (min-width: 1121px) {
  .v2-screening-sticky {
    position: sticky;
    top: 82px;
  }
}
.v2-grid-2 > *, .v2-grid-3 > *, .v2-grid-4 > *, .v2-hero-grid > *, .v2-screening-split > *, .v2-form-grid-2 > * {
  min-width: 0 !important;
}

/* Charts & AG Grid sizing containment */
.js-plotly-plot, .plotly, .nicegui-echart, .ag-theme-alpine {
  width: 100% !important;
  min-width: 0 !important;
}
.ag-theme-alpine {
  --ag-font-family: var(--font-sans);
  --ag-font-size: 13px;
  --ag-background-color: var(--bg-surface);
  --ag-odd-row-background-color: #FAFBF9;
  --ag-header-background-color: var(--bg-muted);
  --ag-header-foreground-color: var(--ink);
  --ag-secondary-foreground-color: var(--ink-secondary);
  --ag-foreground-color: var(--ink);
  --ag-border-color: var(--border-subtle);
  --ag-row-hover-color: #E7F0EC;
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid var(--border-subtle);
}
.ag-theme-alpine .ag-header-cell-text,
.ag-theme-alpine .ag-header-icon,
.ag-theme-alpine .ag-header-cell-label {
  color: var(--ink) !important;
  opacity: 1 !important;
  font-weight: 600;
}

/* NiceGUI / Quasar Tabs */
.v2-tabs.q-tabs {
  width: 100%;
  max-width: 100%;
  border-bottom: 1px solid var(--border-subtle);
  margin-bottom: 16px;
}
.v2-tabs .q-tab {
  min-height: 42px;
  padding: 0 16px;
  font-size: 13px;
  font-weight: 600;
  text-transform: none;
  color: #3D4E48 !important;
  opacity: 1 !important;
}
.v2-tabs .q-tab--inactive {
  opacity: 1 !important;
  color: #3D4E48 !important;
}
.v2-tabs .q-tab--active {
  color: var(--ink) !important;
  font-weight: 700;
}
.v2-tabs .q-tab__indicator { background: var(--forest); height: 2px; }
.q-tab-panels.v2-tab-panels { background: transparent !important; }
.q-tab-panel { padding: 0 !important; }

/* Semantic Responsive Pipeline & Architecture Flow Diagrams (F-02) */
.v2-flow-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 12px;
  list-style: none;
  padding: 0;
  margin: 0;
  width: 100%;
}
.v2-flow-step {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 14px 16px;
  border-radius: 12px;
  border: 1px solid var(--border-subtle);
  background: var(--bg-surface);
  color: var(--ink);
  min-width: 0;
}
.v2-flow-step-accent {
  background: #EDF1EC;
  border-color: #B9CCC2;
}
.v2-flow-step-warm {
  background: #FAF1DE;
  border-color: #DFC79A;
}
.v2-flow-badge {
  display: inline-flex;
  align-items: center;
  width: fit-content;
  padding: 2px 8px;
  border-radius: 999px;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  background: var(--forest);
  color: #FFFFFF;
}
.v2-flow-tier-4 {
  display: grid;
  grid-template-columns: minmax(0,1fr) auto minmax(0,1fr) auto minmax(0,1fr) auto minmax(0,1fr);
  gap: 8px;
  align-items: stretch;
  width: 100%;
}
.v2-flow-tier-3 {
  display: grid;
  grid-template-columns: minmax(0,1fr) auto minmax(0,1fr) auto minmax(0,1fr);
  gap: 8px;
  align-items: stretch;
  width: 100%;
}
.v2-flow-connector-down {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 4px 0;
  color: var(--forest);
  font-family: var(--font-mono);
  font-weight: 700;
  font-size: 16px;
}
.v2-arch-tier {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr) auto minmax(0, 1fr);
  gap: 10px;
  align-items: center;
  width: 100%;
}
.v2-arch-arrow {
  font-family: var(--font-mono);
  font-weight: 700;
  color: var(--forest);
  text-align: center;
  font-size: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
}
@media (max-width: 960px) {
  .v2-flow-tier-4,
  .v2-flow-tier-3,
  .v2-arch-tier {
    grid-template-columns: minmax(0, 1fr);
  }
  .v2-arch-arrow {
    transform: rotate(90deg);
  }
}

/* Horizontal 3-Zone Score Spectrum */
.v2-spectrum-bar {
  position: relative;
  display: grid;
  grid-template-columns: 20fr 15fr 65fr;
  height: 16px;
  border-radius: 999px;
  overflow: visible;
  border: 1px solid var(--border-subtle);
}
.v2-spec-seg-lower { background: var(--band-lower); border-radius: 999px 0 0 999px; }
.v2-spec-seg-gray { background: var(--band-gray); }
.v2-spec-seg-elevated { background: var(--band-elevated); border-radius: 0 999px 999px 0; }
.v2-spec-marker {
  position: absolute;
  top: -6px;
  width: 4px;
  height: 28px;
  background: var(--ink);
  border-radius: 2px;
  transform: translateX(-50%);
  box-shadow: 0 0 0 2px #FFFFFF;
  transition: left 240ms ease;
}

/* Focus accessibility */
a:focus-visible, button:focus-visible, .q-btn:focus-visible, .q-field:focus-within {
  outline: 2px solid var(--forest) !important;
  outline-offset: 2px;
}

/* Responsive Breakpoints */
@media (max-width: 1120px) {
  .v2-hero-grid, .v2-screening-split {
    grid-template-columns: minmax(0, 1fr);
  }
  .v2-grid-4 {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 860px) {
  .v2-main-shell { padding: 20px 20px 48px; }
  .v2-grid-2, .v2-grid-3 {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (max-width: 600px) {
  .v2-main-shell { padding: 16px 16px 40px; }
  .v2-grid-4, .v2-form-grid-2 {
    grid-template-columns: minmax(0, 1fr);
  }
  .v2-tabs .q-tabs__content {
    flex-wrap: wrap !important;
  }
  .v2-tabs .q-tab {
    padding: 0 10px;
    font-size: 12px;
  }
  .v2-pill {
    max-width: 100%;
    white-space: normal;
  }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
"""


def register_global_theme() -> None:
    """Register shared styles and fonts across ALL @ui.page clients cleanly."""
    ui.add_head_html(HEAD_HTML, shared=True)
    ui.add_css(V2_CSS, shared=True)


def apply_page_colors() -> None:
    """Apply Quasar theme palette variables for the current page client."""
    ui.colors(
        primary="#214E44",
        secondary="#85A99C",
        accent="#D8B574",
        positive="#214E44",
        warning="#D8B574",
        negative="#C78B83",
        info="#214E44",
    )
