# Data Science Project — Design System

**Version:** 1.1  
**Visual identity:** Midnight Cobalt / Modern Editorial Tech  
**Scope:** Standalone Data Science projects, including exploratory analysis, statistical research, analytical dashboards, machine learning experiments, interactive model demos, and technical case studies.

## 1. Design intent

Present each individual Data Science project as a credible, self-contained experience that communicates its problem, methodology, evidence, and practical value. The interface should feel like a purposeful research or analytical product rather than a generic template, a notebook converted into a website, or an AI-generated landing page.

**Design attributes:** professional, analytical, refined, approachable, modern, and evidence-led.

- Prioritize the problem, evidence, insight, and solution over decorative UI.
- Make the interface calm, legible, and intentionally minimal; use depth and hierarchy rather than visual noise.
- Use a dark navy foundation and a restrained cobalt accent.
- Preserve the individual project's identity, subject matter, language, and functionality. Each interface must be shaped by the project's actual analytical or research objectives.
- Keep the underlying application framework, data model, business logic, inference behavior, and existing validated results intact unless explicitly requested otherwise.
- Treat this as a visual and interaction guideline, not a specification for the research itself. Do not force prediction, a dashboard, or an interactive demo into a project that does not need one.

## 2. Color system

### Core color palette

| Token | Color | HEX | Purpose |
|---|---|---|---|
| Midnight Navy | Deep navy | `#0C1421` | Core visual foundation, dark canvas |
| Deep Steel Blue | Steel navy | `#1B304B` | Secondary color, selected surfaces |
| Cobalt Blue | Saturated blue | `#2563EB` | Primary CTA, core accent |
| Soft Sky | Pale blue | `#93C5FD` | Dark-mode accent, highlights |
| Slate Gray | Cool gray | `#64748B` | Supporting neutral, light-mode metadata |
| Cloud White | Cool off-white | `#F8FAFC` | Light canvas, dark-mode text |

Use the primary accent sparingly. Most of the interface should use neutral surfaces; reserve cobalt and sky blue for meaningful actions, links, active states, and selected insights. Avoid rainbow accents, neon gradients, purple-blue glows, and excessive blue-tinted surfaces.

### Theme design tokens

Implement theme-aware semantic tokens centrally. Use CSS variables, framework theme configuration, or an equivalent single source of truth. Do not scatter arbitrary HEX values across components.

```css
:root, [data-theme="light"] {
  color-scheme: light;

  --primary: #2563EB;
  --palette-navy: #0C1421;
  --palette-steel: #1B304B;
  --palette-sky: #93C5FD;

  --bg: #F8FAFC;
  --surface: #FFFFFF;
  --surface-subtle: #F1F5F9;
  --surface-hover: #EFF6FF;
  --text: #0C1421;
  --text-secondary: #475569;
  --text-muted: #59697F;
  --border: #E2E8F0;
  --border-strong: #64748B;

  --accent: #2563EB;
  --accent-hover: #1D4ED8;
  --accent-soft: #DBEAFE;
  --accent-on-soft: #1E40AF;
  --on-primary: #FFFFFF;
  --focus: #2563EB;

  --success: #166534;
  --success-soft: #DCFCE7;
  --warning: #92400E;
  --warning-soft: #FEF3C7;
  --danger: #B91C1C;
  --danger-soft: #FEE2E2;
  --info: #1D4ED8;
  --info-soft: #DBEAFE;

  --chart-grid: #E2E8F0;
  --chart-axis: #59697F;
  --chart-tooltip-bg: #FFFFFF;
  --chart-tooltip-text: #0C1421;

  --shadow-sm: 0 1px 2px rgb(12 20 33 / 0.05);
  --shadow-md: 0 8px 24px rgb(12 20 33 / 0.07);
}

[data-theme="dark"] {
  color-scheme: dark;

  --bg: #0C1421;
  --surface: #121E2E;
  --surface-subtle: #18283D;
  --surface-hover: #1B304B;
  --text: #F8FAFC;
  --text-secondary: #CBD5E1;
  --text-muted: #94A3B8;
  --border: #26364A;
  --border-strong: #64748B;

  --accent: #93C5FD;
  --accent-hover: #BFDBFE;
  --accent-soft: #1B304B;
  --accent-on-soft: #BFDBFE;
  --on-primary: #FFFFFF;
  --focus: #93C5FD;

  --success: #86EFAC;
  --success-soft: #143323;
  --warning: #FCD34D;
  --warning-soft: #382A12;
  --danger: #FCA5A5;
  --danger-soft: #3A2028;
  --info: #93C5FD;
  --info-soft: #1B304B;

  --chart-grid: #26364A;
  --chart-axis: #94A3B8;
  --chart-tooltip-bg: #18283D;
  --chart-tooltip-text: #F8FAFC;

  --shadow-sm: 0 1px 2px rgb(0 0 0 / 0.15);
  --shadow-md: 0 8px 24px rgb(0 0 0 / 0.18);
}
```

For filled primary buttons, use `--primary` with `--on-primary` in both themes. Use `--accent` for theme-specific text links and active indicators, not for white-text button backgrounds. Use `--border-strong` where a visible control boundary is necessary; subtle borders are for visual grouping only.

Support light and dark modes if feasible. Honor a saved user preference first, then the system preference; use dark as the fallback when no preference is available. A theme switch must update charts, forms, tables, and overlays as well as page surfaces.

## 3. Typography

| Role | Typeface | Weight | Usage |
|---|---|---|---|
| Display and headings | Plus Jakarta Sans | 600–800 | Project title, section titles, key statements |
| Body and interface | Inter | 400–600 | Narrative, navigation, labels, tables, controls |
| Code and technical identifiers | JetBrains Mono | 400–500 | Code, logs, commands, feature names when appropriate |

Self-host font files when practical, use WOFF2 and font-display: swap, and load only necessary weights. Do not introduce extra typefaces. Use system fallback stacks if custom fonts are unavailable.

```css
:root {
  --font-heading: "Plus Jakarta Sans", "Inter", system-ui, sans-serif;
  --font-body: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Consolas, monospace;
}
```

| Role | Size | Line height | Weight |
|---|---:|---:|---:|
| Hero title (desktop) | 42–56px | 1.12 | 700–800 |
| Hero title (mobile) | 30–38px | 1.18 | 700–800 |
| Page H1 | 32–40px | 1.2 | 700 |
| Section H2 | 24–30px | 1.25 | 650–700 |
| Subsection H3 | 18–22px | 1.35 | 600 |
| Body | 15–16px | 1.6–1.75 | 400 |
| Interface labels | 13–14px | 1.45 | 500–600 |
| Captions / metadata | 12–13px | 1.5 | 400–500 |
| KPI values | 28–36px | 1.15 | 650–700 |

Use sentence case, short direct headings, and tabular numerals for aligned numeric values. Limit editorial prose to approximately 65–80 characters per line. Do not use dense all-caps, excessive bold, or oversized headings that consume the analytical workspace.

## 4. Layout and spatial system

Use a 4px spacing base, with standard spacing values: 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80px.

- Main content width: up to 1200–1280px; use wider layouts only for dense tables or genuinely useful dashboards.
- Editorial reading column: approximately 700–800px maximum.
- Page gutters: 16px on small screens, 24px on tablets, 32–48px on desktop.
- Content grid: 12 columns on desktop, 8 on tablet, 4 on mobile when useful; use fluid layout instead of fixed-position blocks.
- Section spacing: 48–80px desktop, 32–48px mobile for case studies; tighter 24–40px for applications.
- Card padding: 20–24px desktop, 16px mobile.
- Border radius: 6px inputs and small chips, 8–10px buttons, 12px cards, 16px large visual panels.
- Use 1px borders before shadows. Reserve shadows for elevated menus, dialogs, or a few important surfaces.

### Responsive behavior

| Screen width | Layout guidance |
|---|---|
| < 640px | Single-column flow, stacked chart/KPI panels, readable navigation, touch-friendly controls |
| 640–1023px | Flexible two-column layout only where content remains readable |
| >= 1024px | Full editorial grid or analysis workspace; contextual navigation if useful |

Never rely on horizontal page scrolling. Wide tables may scroll inside a labeled container. Charts must resize and preserve legible axes, labels and units. Avoid forcing desktop sidebars into narrow screens.

## 5. Project information architecture

Choose the smallest structure that supports the project. Do not automatically create a tab or page for every item below.

### Editorial case study flow

1. **Overview:** project title, one-sentence value proposition, problem and intended audience.
2. **Context:** relevant business or research question, dataset provenance, assumptions and limitations.
3. **Approach:** concise methodology, system/ML architecture or decision framework when relevant.
4. **Evidence:** metrics, key visualizations, comparisons and interpretations with proper definitions.
5. **Interactive demo:** only if the project actually supports interaction; provide clear input/output and constraints.
6. **Findings and limitations:** what was learned, where the solution works, and where it does not.
7. **Resources:** source repository, documentation, and contact/author attribution where available.

### Choose a layout by project type

| Type | Recommended experience |
|---|---|
| Data Analytics / BI | Insight-led overview, focused filters, KPI comparisons, charts, drill-down details |
| Data Science / research | Editorial narrative, methods, evaluation, uncertainty, reproducibility and limitations |
| ML / AI demo | Compact explanation plus usable workspace: inputs, settings, results, error and empty states |
| Engineering / system | Problem, architecture, trade-offs, benchmarks, reliability and implementation details |
| Interactive tool | Task-first interface, direct interaction, clear feedback, contextual documentation |

If appropriate, use a simple navigation bar with the project title or its own distinct wordmark. Links to an author profile, portfolio, or repository may be included only when relevant and verified. The standalone project must not depend on personal branding, a parent brand identity, or unrelated service and promotional sections.

## 6. UI components

### Navigation

- Keep header height approximately 64px desktop / 56px mobile.
- Display the project name or compact wordmark and only the routes/actions that exist.
- Indicate the current section through text, underline, or restrained accent.
- Use a sidebar only for genuinely complex applications; keep it collapsible on smaller screens.

### Buttons and controls

- Primary: solid cobalt, white text, clear action-oriented label, 40–44px minimum height.
- Secondary: neutral surface or subtle outline with theme-aware text.
- Tertiary: text or icon button for low-priority actions; icon-only actions need accessible names.
- Destructive: semantic danger styling and confirmation only where consequences warrant it.
- Inputs: visible labels (do not use placeholder as label), help/error text, consistent alignment, focus outline and valid disabled states.

### Cards and metrics

- Cards are grouping devices, not default containers for every text block.
- Use clear heading, primary value, supporting label, unit, and comparison period when available.
- Do not invent KPIs, trends, percentages, dataset summaries, or benchmark values.
- Use status badges only for meaningful status such as a verified experiment outcome, feature availability, or data quality.
- Show direction and baseline for deltas; avoid relying solely on arrow color.

### Tables

- Right-align numbers and align decimals when practical.
- Left-align labels; keep column names concise and units visible.
- Use readable density, subtle separators, and useful sorting or pagination only where needed.
- Allow local overflow for wide data; keep important columns identifiable.
- Preserve precision and avoid hiding missing values or uncertainty.

### Feedback and states

Every interactive feature must handle relevant loading, empty, validation, success, error, and disabled states. A nonfunctional demo must be explicitly identified as such; never fake inference, charts, API responses, or success notifications. Preserve legitimate warnings and scope limitations.

## 7. Data visualization

Use colors consistent with the design system without sacrificing readability, comparability, or semantic meaning.

### Suggested categorical series colors

| Series | Light | Dark |
|---|---|---|
| Primary | `#2563EB` | `#60A5FA` |
| Secondary | `#0D9488` | `#2DD4BF` |
| Third | `#7C3AED` | `#A78BFA` |
| Fourth | `#B45309` | `#FBBF24` |
| Fifth | `#BE185D` | `#F472B6` |
| Baseline / neutral | `#64748B` | `#94A3B8` |

These are chart series colors, not additional interface accents. Use a consistent color mapping for the same category throughout a project. Use direct labels, symbols, line styles, patterns, or other redundant encoding for important comparisons; the palette alone is not a guarantee of color-vision-deficiency accessibility.

- Prefer line charts for ordered trends, bars for category comparisons, scatter plots for relationships, and appropriate distribution charts for variability.
- Keep chart titles and units clear; show sample size, period, or denominator when necessary.
- Use a sequential scale for magnitudes and a diverging scale only for meaningful centered comparisons.
- Use semantic green, amber and red only for clearly defined states; show state names and thresholds alongside color.
- Use thin muted grids and readable axes. Avoid 3D charts, excessive animation, and misleading axis truncation.
- Display exact values in tooltips or labels where useful. Provide a textual interpretation or equivalent accessible view for important findings.
- Make uncertainty, confidence intervals, calibration, data quality and model limitations visible when applicable.
- Adapt chart backgrounds, legends, tooltips, gridlines, and labels to the active theme. Prefer responsive SVG/canvas or native plotting components as appropriate for the existing framework.

## 8. Imagery, icons, and visual style

- Keep project imagery focused on the research topic, dataset, findings, or system being presented. Author attribution should be concise and optional; a personal photograph is not required.
- For project visuals, prefer actual screenshots, real data visualizations, meaningful technical diagrams, or subject-specific photography.
- Use a consistent outlined icon set such as Lucide where supported; use approximately 18–20px icons in controls and consistent stroke weight.
- Use subtle geometric structures, dividers or a restrained blue tint only if they improve hierarchy.
- Avoid generic stock AI brains, robot imagery, animated network backgrounds, random gradient blobs, glassmorphism everywhere, oversized pills, decorative tags, and glowing outlines.
- Do not use fabricated screenshots, invented evidence, or generated plots that can be confused with actual results.

## 9. Motion and interaction

- Use subtle transitions for hover, focus and state changes: 120–200ms.
- Use slightly longer transitions for disclosure panels or overlays: 180–250ms.
- Do not animate every section on scroll or delay useful data rendering.
- Respect prefers-reduced-motion and avoid autoplay or motion that interferes with reading, controls, or analysis.
- Interaction should clarify what changed and why, not just create visual spectacle.

## 10. Accessibility and performance

Target WCAG 2.2 AA for core interactions and content.

- Aim for at least 4.5:1 contrast for normal text and 3:1 for large text and essential control boundaries; evaluate actual foreground/background pairs in both themes.
- Ensure visible keyboard focus, logical tab order, correct heading hierarchy, meaningful labels and accessible names.
- Use a practical minimum pointer target of 44 × 44 CSS px where layout permits.
- Do not use color as the only indicator for status, selection, error, or meaning.
- Allow 200% browser zoom and small-screen reflow without losing critical content.
- Use meaningful alternative text for informative images.
- Avoid heavy dependencies for purely decorative features. Reuse the project's existing component system and charting library where feasible.
- Optimize images, lazy-load nonessential media, and avoid blocking rendering on noncritical resources.

## 11. Implementation contract for redesign

When applying this file to an existing project:

1. Audit the current pages, routes, user flows, content, components, charts, and existing functionality before changing code.
2. Identify the project type and choose the smallest appropriate information architecture from Section 5.
3. Map existing styles to the semantic tokens and typography above. Establish one centralized theme and reusable primitives.
4. Redesign the highest-value layout and interactions first; simplify redundant headings, decorative labels, repeated cards and nonessential navigation.
5. Apply responsive, theme-aware styling to all real components, including charts, tables, forms, errors and empty states.
6. Adapt the content hierarchy and presentation without inventing claims or changing validated datasets, metrics, model outputs, or core functionality.
7. Preserve routes and working features unless a change is explicitly approved. Do not replace the technology stack solely for aesthetics.
8. Verify the result in desktop and mobile layouts, both themes where supported, and all affected user flows. Fix visible layout defects and regressions.

### Acceptance checklist

- [ ] The project is visually consistent with the Midnight Cobalt identity.
- [ ] The project purpose and primary action are immediately understandable.
- [ ] The layout is appropriate for this specific project, not a duplicated generic template.
- [ ] All existing meaningful evidence, units, limitations and working features remain intact.
- [ ] Typography, spacing, radii and color tokens are applied consistently.
- [ ] Navigation and all controls work; no placeholder or decorative fake interactions.
- [ ] Charts and tables are legible, truthful and theme-aware.
- [ ] Responsive behavior is verified at approximately 375px, 768px and 1440px.
- [ ] Text contrast, keyboard focus and accessibility are checked.
- [ ] No unintended clipping, overlap, horizontal page overflow or broken content.
- [ ] The implementation stays lean, maintainable and framework-appropriate.

---

**Design principle:** Lead with substance. Use design to make technical work easier to understand, evaluate, and trust.
