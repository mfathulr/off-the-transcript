"""Plotly chart builders for aggregate research findings and model observatory views."""

from typing import Any

import plotly.graph_objects as go


INK = "#183F3B"
TEAL = "#214E44"
SAGE = "#85A99C"
SAND = "#D8B574"
CORAL = "#C78B83"
SLATE = "#52645D"
GRID = "#DFE5DF"


def _base_layout(height: int = 300, **kwargs: Any) -> dict[str, Any]:
    layout = {
        "height": height,
        "margin": {"l": 20, "r": 24, "t": 22, "b": 34},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": {"family": "DM Sans, sans-serif", "color": INK, "size": 12},
        "showlegend": False,
    }
    layout.update(kwargs)
    return layout


def distribution_figure(payload: dict[str, Any]) -> go.Figure:
    points = payload.get("points", [])
    is_leakage = payload.get("key") == "health_condition_leakage"
    bar_color = CORAL if is_leakage else TEAL
    unit = payload.get("unit", "Rate (%)")

    labels = [point["label"] for point in points]
    values = [point["value"] for point in points]
    texts = []
    hovers = []
    for p in points:
        cnt = p.get("count")
        ci = p.get("wilson_95_percent")
        if cnt is not None and ci:
            texts.append(f"{p['value']:.1f}% (n={cnt:,})")
            hovers.append(
                f"<b>{p['label']}</b><br>Depression=Yes: {p['value']:.1f}%<br>"
                f"Count: {p.get('yes_count', 0):,} / {cnt:,}<br>95% Wilson CI: {ci}%<extra></extra>"
            )
        else:
            texts.append(f"{p['value']}")
            hovers.append(f"{p['label']}: {p['value']}<extra></extra>")

    figure = go.Figure(
        go.Bar(
            x=values,
            y=labels,
            orientation="h",
            text=texts,
            textposition="outside",
            cliponaxis=False,
            marker={"color": bar_color, "line": {"width": 0}},
            hovertemplate=hovers,
        )
    )
    max_val = max(values) if values else 10
    figure.update_layout(
        **_base_layout(
            height=max(280, 46 * len(points) + 70),
            margin={"l": 20, "r": 76, "t": 18, "b": 34},
            xaxis={
                "showgrid": True,
                "gridcolor": GRID,
                "zeroline": False,
                "title": unit,
                "range": [0, max(50.0, max_val * 1.28) if not is_leakage else 118],
            },
            yaxis={"showgrid": False, "autorange": "reversed"},
            bargap=0.38,
        )
    )
    return figure


def interaction_heatmap_figure(matrix: dict[str, Any]) -> go.Figure:
    rows_data = matrix.get("rows", [])
    row_labels = list(dict.fromkeys(r["row"] for r in rows_data))
    col_labels = list(dict.fromkeys(r["col"] for r in rows_data))
    lookup = {(r["row"], r["col"]): r for r in rows_data}

    z_vals = []
    text_vals = []
    hover_vals = []
    for r_lbl in row_labels:
        z_row, t_row, h_row = [], [], []
        for c_lbl in col_labels:
            cell = lookup.get((r_lbl, c_lbl))
            if cell is None:
                z_row.append(None)
                t_row.append("—")
                h_row.append(f"{r_lbl} × {c_lbl}: no data")
            else:
                z_row.append(cell["yes_rate_percent"])
                t_row.append(f"{cell['yes_rate_percent']:.1f}%<br>(n={cell['n']:,})")
                h_row.append(
                    f"<b>{r_lbl} × {c_lbl}</b><br>"
                    f"Depression=Yes: {cell['yes_rate_percent']:.1f}%<br>"
                    f"Cases: {cell['yes_n']:,} / {cell['n']:,}<br>"
                    f"95% Wilson CI: {cell['wilson_95_percent']}%"
                )
        z_vals.append(z_row)
        text_vals.append(t_row)
        hover_vals.append(h_row)

    figure = go.Figure(
        go.Heatmap(
            z=z_vals,
            x=col_labels,
            y=row_labels,
            text=text_vals,
            texttemplate="%{text}",
            hovertext=hover_vals,
            hoverinfo="text",
            colorscale=[[0.0, "#F3F6F4"], [0.5, "#87C3BA"], [1.0, "#1E746D"]],
            zmin=0,
            zmax=48,
            showscale=True,
            colorbar={"title": "Yes %", "thickness": 12},
        )
    )
    figure.update_layout(
        **_base_layout(
            height=max(290, 68 * len(row_labels) + 95),
            margin={"l": 20, "r": 24, "t": 20, "b": 40},
            xaxis={"side": "bottom"},
            yaxis={"autorange": "reversed"},
        )
    )
    return figure


def cluster_figure(clusters: list[dict[str, Any]], baseline_rate: float = 26.9) -> go.Figure:
    ordered = sorted(clusters, key=lambda c: c["cluster"])
    labels = [f"Cluster {c['cluster']} (n={c['n']:,})" for c in ordered]
    rates = [c["yes_rate_percent"] for c in ordered]
    sens = [100.0 * c["sensitivity_at_threshold"] for c in ordered]
    hovers = [
        f"<b>Cluster {c['cluster']}</b> (n={c['n']:,}, {c['share_percent']:.1f}%)<br>"
        f"Depression=Yes: {c['yes_rate_percent']:.1f}% (CI {c['wilson_95_percent']}%)<br>"
        f"Model sensitivity @ 0.29: {100 * c['sensitivity_at_threshold']:.1f}%<br>"
        f"Medians — Age: {c['age_median']:.0f}, Sem: {c['semester_median']:.0f}, "
        f"CGPA: {c['cgpa_median']:.2f}, Cost: {c['cost_median']:,.0f}"
        for c in ordered
    ]

    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            name="Observed Depression=Yes (%)",
            x=labels,
            y=rates,
            text=[f"{r:.1f}%" for r in rates],
            textposition="outside",
            marker={"color": TEAL},
            hovertext=hovers,
            hoverinfo="text",
        )
    )
    figure.add_trace(
        go.Bar(
            name="RF Sensitivity @ 0.29 (%)",
            x=labels,
            y=sens,
            text=[f"{s:.1f}%" for s in sens],
            textposition="outside",
            marker={"color": SAND},
            hovertemplate="%{x}<br>OOF Sensitivity: %{y:.1f}%<extra></extra>",
        )
    )
    figure.add_hline(
        y=baseline_rate,
        line_dash="dash",
        line_color=INK,
        annotation_text=f"Train baseline ({baseline_rate:.1f}%)",
        annotation_position="top right",
    )
    figure.update_layout(
        **_base_layout(
            height=330,
            barmode="group",
            showlegend=True,
            legend={"orientation": "h", "y": 1.14, "x": 0},
            yaxis={"showgrid": True, "gridcolor": GRID, "title": "Percent (%)", "range": [0, 98]},
            margin={"l": 20, "r": 20, "t": 44, "b": 34},
        )
    )
    return figure


def odds_ratio_figure(terms: list[dict[str, Any]]) -> go.Figure:
    ordered = sorted(terms, key=lambda t: t["adjusted_odds_ratio"])
    labels = [t["term"].replace("_", " ") for t in ordered]
    ors = [t["adjusted_odds_ratio"] for t in ordered]
    err_plus = [t["ci_95_high"] - t["adjusted_odds_ratio"] for t in ordered]
    err_minus = [t["adjusted_odds_ratio"] - t["ci_95_low"] for t in ordered]
    colors = [CORAL if t["adjusted_odds_ratio"] > 1 and t["p_value_robust"] < 0.05 else (TEAL if t["p_value_robust"] < 0.05 else SLATE) for t in ordered]

    figure = go.Figure(
        go.Scatter(
            x=ors,
            y=labels,
            mode="markers",
            marker={"color": colors, "size": 9},
            error_x={
                "type": "data",
                "symmetric": False,
                "array": err_plus,
                "arrayminus": err_minus,
                "color": "#94A3AE",
                "thickness": 1.5,
            },
            hovertemplate=(
                "<b>%{y}</b><br>Adjusted OR: %{x:.3f}<br>"
                "95% Robust CI: [%{customdata[0]:.3f}, %{customdata[1]:.3f}]<br>"
                "p-value: %{customdata[2]:.4f}<extra></extra>"
            ),
            customdata=[[t["ci_95_low"], t["ci_95_high"], t["p_value_robust"]] for t in ordered],
        )
    )
    figure.add_vline(x=1.0, line_dash="dash", line_color=INK)
    figure.update_layout(
        **_base_layout(
            height=max(340, 28 * len(ordered) + 70),
            margin={"l": 20, "r": 24, "t": 20, "b": 38},
            xaxis={"type": "log", "showgrid": True, "gridcolor": GRID, "title": "Adjusted Odds Ratio (log scale, 95% HC3 CI)"},
            yaxis={"showgrid": False},
        )
    )
    return figure


def model_comparison_figure(experiments: list[dict[str, Any]]) -> go.Figure:
    ordered = sorted(experiments, key=lambda e: e["average_precision"])
    names = [e["model"].replace("_tuned_nested", "").replace("_", " ").title() for e in ordered]
    pr_aucs = [e["average_precision"] for e in ordered]
    roc_aucs = [e["roc_auc"] for e in ordered]

    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            name="PR-AUC (Avg Precision)",
            y=names,
            x=pr_aucs,
            orientation="h",
            text=[f"{v:.3f}" for v in pr_aucs],
            textposition="outside",
            marker={"color": TEAL},
        )
    )
    figure.add_trace(
        go.Bar(
            name="ROC-AUC",
            y=names,
            x=roc_aucs,
            orientation="h",
            text=[f"{v:.3f}" for v in roc_aucs],
            textposition="outside",
            marker={"color": SAND},
        )
    )
    figure.add_vline(x=0.90, line_dash="dot", line_color=CORAL, annotation_text="0.90 target", annotation_position="top left")
    figure.update_layout(
        **_base_layout(
            height=330,
            barmode="group",
            showlegend=True,
            legend={"orientation": "h", "y": 1.15, "x": 0},
            xaxis={"showgrid": True, "gridcolor": GRID, "range": [0, 1.02], "title": "5-fold Outer Nested CV Score"},
            margin={"l": 20, "r": 40, "t": 44, "b": 34},
        )
    )
    return figure


def explainability_figure(items: list[dict[str, Any]], value_key: str, x_title: str, color: str = TEAL) -> go.Figure:
    ordered = sorted(items, key=lambda d: d[value_key])
    labels = [d["feature"] for d in ordered]
    vals = [d[value_key] for d in ordered]
    figure = go.Figure(
        go.Bar(
            x=vals,
            y=labels,
            orientation="h",
            text=[f"{v:.4f}" for v in vals],
            textposition="outside",
            cliponaxis=False,
            marker={"color": color},
        )
    )
    max_v = max(vals) if vals else 0.1
    figure.update_layout(
        **_base_layout(
            height=340,
            margin={"l": 20, "r": 64, "t": 18, "b": 34},
            xaxis={"showgrid": True, "gridcolor": GRID, "title": x_title, "range": [0, max_v * 1.25]},
            yaxis={"showgrid": False},
        )
    )
    return figure


def subgroup_gap_figure(audits: list[dict[str, Any]]) -> go.Figure:
    holdout_rows = [a for a in audits if a.get("split") == "holdout"]
    labels = [f"{a['group_feature']}: {a['group']} (n={a['n']})" for a in holdout_rows]
    sens = [100.0 * a["sensitivity_recall"] for a in holdout_rows]
    spec = [100.0 * a["specificity"] for a in holdout_rows]

    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            name="Sensitivity / Recall (%)",
            x=labels,
            y=sens,
            text=[f"{v:.1f}%" for v in sens],
            textposition="outside",
            marker={"color": [CORAL if v < 30 else TEAL for v in sens]},
        )
    )
    figure.add_trace(
        go.Bar(
            name="Specificity (%)",
            x=labels,
            y=spec,
            text=[f"{v:.1f}%" for v in spec],
            textposition="outside",
            marker={"color": SAND},
        )
    )
    figure.update_layout(
        **_base_layout(
            height=340,
            barmode="group",
            showlegend=True,
            legend={"orientation": "h", "y": 1.15, "x": 0},
            yaxis={"showgrid": True, "gridcolor": GRID, "range": [0, 115], "title": "Holdout Rate (%) @ 0.29"},
            margin={"l": 20, "r": 20, "t": 44, "b": 42},
        )
    )
    return figure


def learning_curve_figure(points: list[dict[str, Any]]) -> go.Figure:
    figure = go.Figure()
    palette = {
        "random_forest_tuned": TEAL,
        "logistic_original": INK,
        "hist_gb_original": SAND,
        "random_forest_default": CORAL,
        "random_forest_unconstrained": CORAL,
    }
    models = list(dict.fromkeys(p["model"] for p in points))
    for model_name in models:
        sub = sorted((p for p in points if p["model"] == model_name), key=lambda x: x["train_samples"])
        x = [p["train_samples"] for p in sub]
        color = palette.get(model_name, SLATE)
        figure.add_trace(
            go.Scatter(
                name=f"{model_name} (Val)",
                x=x,
                y=[p["val_score_mean"] for p in sub],
                mode="lines+markers",
                line={"color": color, "width": 2.5},
                hovertemplate=f"<b>{model_name}</b><br>Train n=%{{x}}<br>Val PR-AUC: %{{y:.4f}}<extra></extra>",
            )
        )
        figure.add_trace(
            go.Scatter(
                name=f"{model_name} (Train)",
                x=x,
                y=[p["train_score_mean"] for p in sub],
                mode="lines",
                line={"color": color, "width": 1.3, "dash": "dot"},
                opacity=0.65,
                hovertemplate=f"<b>{model_name}</b><br>Train n=%{{x}}<br>Train PR-AUC: %{{y:.4f}}<extra></extra>",
            )
        )
    figure.update_layout(
        **_base_layout(
            height=360,
            showlegend=True,
            legend={"orientation": "h", "y": 1.24, "x": 0},
            xaxis={"showgrid": True, "gridcolor": GRID, "title": "Training fold sample size (rows)"},
            yaxis={"showgrid": True, "gridcolor": GRID, "title": "PR-AUC (Avg Precision)", "range": [0.38, 1.03]},
            margin={"l": 20, "r": 20, "t": 60, "b": 38},
        )
    )
    return figure


def clustering_method_figure(methods: list[dict[str, Any]]) -> go.Figure:
    valid = [m for m in methods if (m.get("calinski_harabasz") or 0) > 0]
    ordered = sorted(valid, key=lambda m: float(m["calinski_harabasz"]))
    labels = [m["method"] for m in ordered]
    ch_scores = [float(m["calinski_harabasz"]) for m in ordered]
    sil_scores = [float(m["silhouette_score"]) for m in ordered]
    noise_pcts = [float(m["noise_percent"]) for m in ordered]
    colors = [
        TEAL if m["method"].startswith("KMeans") else (CORAL if float(m["noise_percent"]) > 20 else SLATE)
        for m in ordered
    ]

    figure = go.Figure(
        go.Bar(
            x=ch_scores,
            y=labels,
            orientation="h",
            marker={"color": colors},
            text=[
                f"CH {ch:.1f} | Sil {sil:.3f}" + (f" ({noise:.0f}% noise)" if noise > 0 else "")
                for ch, sil, noise in zip(ch_scores, sil_scores, noise_pcts)
            ],
            textposition="outside",
            cliponaxis=False,
            customdata=[[m["family"], m["n_clusters"], m["min_cluster_size"], m["max_cluster_size"], sil, noise] for m, sil, noise in zip(ordered, sil_scores, noise_pcts)],
            hovertemplate=(
                "<b>%{y}</b><br>Family: %{customdata[0]}<br>"
                "Clusters: %{customdata[1]} (size %{customdata[2]}–%{customdata[3]})<br>"
                "Calinski-Harabasz: %{x:.1f} | Silhouette: %{customdata[4]:.4f}<br>"
                "Noise: %{customdata[5]:.1f}%<extra></extra>"
            ),
        )
    )
    max_ch = max(ch_scores) if ch_scores else 100.0
    figure.update_layout(
        **_base_layout(
            height=max(300, 36 * len(ordered) + 70),
            margin={"l": 20, "r": 120, "t": 18, "b": 38},
            xaxis={"showgrid": True, "gridcolor": GRID, "title": "Calinski-Harabasz Index (higher = tighter & better-balanced clusters)", "range": [0, max_ch * 1.38]},
            yaxis={"showgrid": False},
        )
    )
    return figure


def screening_gauge_figure(probability_percent: float, lower_cutoff_percent: float = 20.0, elevated_cutoff_percent: float = 35.0) -> go.Figure:
    color = TEAL if probability_percent < lower_cutoff_percent else ("#D97706" if probability_percent < elevated_cutoff_percent else CORAL)
    figure = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=probability_percent,
            number={"suffix": "%", "font": {"size": 34, "color": INK}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": SLATE},
                "bar": {"color": color, "thickness": 0.30},
                "bgcolor": "white",
                "borderwidth": 1,
                "bordercolor": "#E5E1D8",
                "steps": [
                    {"range": [0, lower_cutoff_percent], "color": "rgba(37, 142, 133, 0.16)"},
                    {"range": [lower_cutoff_percent, elevated_cutoff_percent], "color": "rgba(217, 119, 6, 0.18)"},
                    {"range": [elevated_cutoff_percent, 100], "color": "rgba(220, 95, 75, 0.16)"},
                ],
                "threshold": {"line": {"color": INK, "width": 3}, "thickness": 0.80, "value": probability_percent},
            },
        )
    )
    figure.update_layout(
        height=240,
        margin={"l": 24, "r": 24, "t": 18, "b": 12},
        paper_bgcolor="rgba(0,0,0,0)",
        font={"family": "DM Sans, sans-serif", "color": INK},
    )
    return figure


def preview_figure() -> go.Figure:
    """Compact Overview chart comparing recorded Depression=Yes across key context groups."""
    labels = [
        "Single · No friend circle (n=607)",
        "Single · Has friend circle (n=1,626)",
        "Train overall baseline (n=3,571)",
        "In a Relationship · No friend circle (n=310)",
        "In a Relationship · Has friend circle (n=863)",
    ]
    rates = [44.5, 32.8, 26.9, 19.4, 8.6]
    colors = [CORAL, SAND, SLATE, SAGE, TEAL]
    figure = go.Figure(
        go.Bar(
            x=rates,
            y=labels,
            orientation="h",
            marker={"color": colors},
            text=[f"{r:.1f}%" for r in rates],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>Recorded Depression=Yes: %{x:.1f}%<extra></extra>",
        )
    )
    figure.update_layout(
        **_base_layout(
            height=225,
            margin={"l": 12, "r": 58, "t": 10, "b": 28},
            xaxis={"showgrid": True, "gridcolor": GRID, "range": [0, 56], "title": "Recorded Depression=Yes rate (%)"},
            yaxis={"showgrid": False, "autorange": "reversed"},
            bargap=0.35,
        )
    )
    return figure


def pipeline_flow_echart_options() -> dict[str, Any]:
    """Apache ECharts process flow diagram for the reproducible research pipeline."""
    nodes = [
        {"name": "NB 00\nAudit & 80/20 Split", "x": 100, "y": 150, "itemStyle": {"color": TEAL}},
        {"name": "NB 01\nTrain-Only EDA & GLM", "x": 300, "y": 150, "itemStyle": {"color": TEAL}},
        {"name": "NB 02-04\nCV, Tuning & SHAP", "x": 500, "y": 150, "itemStyle": {"color": SAGE}},
        {"name": "NB 05\nClustering (9 Methods)", "x": 700, "y": 150, "itemStyle": {"color": SAND}},
        {"name": "Frozen Exports\nJSON + Joblib", "x": 900, "y": 150, "itemStyle": {"color": INK}},
    ]
    links = [
        {"source": "NB 00\nAudit & 80/20 Split", "target": "NB 01\nTrain-Only EDA & GLM"},
        {"source": "NB 01\nTrain-Only EDA & GLM", "target": "NB 02-04\nCV, Tuning & SHAP"},
        {"source": "NB 02-04\nCV, Tuning & SHAP", "target": "NB 05\nClustering (9 Methods)"},
        {"source": "NB 05\nClustering (9 Methods)", "target": "Frozen Exports\nJSON + Joblib"},
    ]
    return {
        "tooltip": {"show": True},
        "series": [
            {
                "type": "graph",
                "layout": "none",
                "roam": False,
                "symbol": "roundRect",
                "symbolSize": [132, 56],
                "edgeSymbol": ["none", "arrow"],
                "edgeSymbolSize": [4, 10],
                "label": {"show": True, "color": "#FFFFFF", "fontSize": 11, "fontWeight": 600, "lineHeight": 15},
                "lineStyle": {"color": SLATE, "width": 2, "curveness": 0},
                "data": nodes,
                "links": links,
            }
        ],
    }


def system_architecture_echart_options() -> dict[str, Any]:
    """Apache ECharts component diagram showing strict service & data boundaries."""
    nodes = [
        {"name": "NiceGUI Frontend\n(UI Shell & Plots)", "x": 110, "y": 160, "itemStyle": {"color": TEAL}},
        {"name": "HTTPX Client\n(Async REST)", "x": 310, "y": 160, "itemStyle": {"color": SAGE}},
        {"name": "FastAPI Backend\n(Pydantic Contracts)", "x": 510, "y": 160, "itemStyle": {"color": TEAL}},
        {"name": "ResearchDataAccess\n(Adapter Boundary)", "x": 720, "y": 160, "itemStyle": {"color": SAND}},
        {"name": "Aggregate JSONs\n(eda + observatory)", "x": 930, "y": 90, "itemStyle": {"color": INK}},
        {"name": "Frozen RF Pipeline\n(.joblib)", "x": 930, "y": 230, "itemStyle": {"color": INK}},
    ]
    links = [
        {"source": "NiceGUI Frontend\n(UI Shell & Plots)", "target": "HTTPX Client\n(Async REST)"},
        {"source": "HTTPX Client\n(Async REST)", "target": "FastAPI Backend\n(Pydantic Contracts)"},
        {"source": "FastAPI Backend\n(Pydantic Contracts)", "target": "ResearchDataAccess\n(Adapter Boundary)"},
        {"source": "ResearchDataAccess\n(Adapter Boundary)", "target": "Aggregate JSONs\n(eda + observatory)"},
        {"source": "ResearchDataAccess\n(Adapter Boundary)", "target": "Frozen RF Pipeline\n(.joblib)"},
    ]
    return {
        "tooltip": {"show": True},
        "series": [
            {
                "type": "graph",
                "layout": "none",
                "roam": False,
                "symbol": "roundRect",
                "symbolSize": [146, 56],
                "edgeSymbol": ["none", "arrow"],
                "edgeSymbolSize": [4, 10],
                "label": {"show": True, "color": "#FFFFFF", "fontSize": 11, "fontWeight": 600, "lineHeight": 15},
                "lineStyle": {"color": SLATE, "width": 2, "curveness": 0.08},
                "data": nodes,
                "links": links,
            }
        ],
    }


def screening_echart_options(
    probability_percent: float,
    lower_cutoff_percent: float = 20.0,
    elevated_cutoff_percent: float = 35.0,
) -> dict[str, Any]:
    """Apache ECharts 3-zone gauge for probabilistic early screening."""

    low_stop = round(lower_cutoff_percent / 100.0, 2)
    high_stop = round(elevated_cutoff_percent / 100.0, 2)
    return {
        "tooltip": {"formatter": "{b}: {c}%"},
        "series": [
            {
                "name": "Context Risk Score",
                "type": "gauge",
                "startAngle": 195,
                "endAngle": -15,
                "min": 0,
                "max": 100,
                "splitNumber": 5,
                "radius": "92%",
                "center": ["50%", "60%"],
                "axisLine": {
                    "lineStyle": {
                        "width": 18,
                        "color": [[low_stop, TEAL], [high_stop, "#D97706"], [1, CORAL]],
                    }
                },
                "pointer": {"itemStyle": {"color": INK}, "width": 5, "length": "58%"},
                "axisTick": {"distance": -18, "length": 6, "lineStyle": {"color": "#FFFEFB", "width": 1.5}},
                "splitLine": {"distance": -18, "length": 18, "lineStyle": {"color": "#FFFEFB", "width": 2}},
                "axisLabel": {"color": SLATE, "distance": 24, "fontSize": 10},
                "detail": {
                    "valueAnimation": True,
                    "formatter": "{value}%",
                    "color": INK,
                    "fontSize": 28,
                    "fontWeight": 700,
                    "offsetCenter": [0, "34%"],
                },
                "title": {"offsetCenter": [0, "58%"], "fontSize": 11, "color": SLATE},
                "data": [{"value": round(probability_percent, 1), "name": "Uncalibrated Score"}],
            }
        ],
    }


def clustering_echart_options(methods: list[dict[str, Any]]) -> dict[str, Any]:
    """Apache ECharts horizontal bar chart comparing Calinski-Harabasz across clustering methods."""

    valid = sorted(
        (m for m in methods if (m.get("calinski_harabasz") or 0) > 0),
        key=lambda m: float(m["calinski_harabasz"]),
    )
    labels = [m["method"] for m in valid]
    values = [
        {
            "value": round(float(m["calinski_harabasz"]), 1),
            "itemStyle": {
                "color": TEAL if m["method"].startswith("KMeans") else (CORAL if float(m["noise_percent"]) > 20 else "#7B8C94"),
                "borderRadius": [0, 6, 6, 0],
            },
        }
        for m in valid
    ]
    return {
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
        "grid": {"left": "3%", "right": "14%", "top": "6%", "bottom": "10%", "containLabel": True},
        "xAxis": {"type": "value", "name": "Calinski-Harabasz", "splitLine": {"lineStyle": {"color": GRID}}},
        "yAxis": {"type": "category", "data": labels, "axisLabel": {"color": INK, "fontSize": 11}},
        "series": [
            {
                "name": "Calinski-Harabasz",
                "type": "bar",
                "data": values,
                "label": {"show": True, "position": "right", "formatter": "{c}", "fontSize": 10, "color": INK},
            }
        ],
    }


def repeated_cv_echart_options(repeated_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Apache ECharts grouped bar comparing PR-AUC vs ROC-AUC across 8 baseline models."""

    ordered = sorted(repeated_rows, key=lambda r: float(r["average_precision"]))
    names = [r["model"].replace("_original", "").replace("_", " ").upper() for r in ordered]
    return {
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
        "legend": {"top": 0, "textStyle": {"color": INK, "fontSize": 11}},
        "grid": {"left": "3%", "right": "8%", "top": "12%", "bottom": "6%", "containLabel": True},
        "xAxis": {"type": "value", "max": 0.9, "splitLine": {"lineStyle": {"color": GRID}}},
        "yAxis": {"type": "category", "data": names, "axisLabel": {"color": INK, "fontSize": 11}},
        "series": [
            {
                "name": "PR-AUC (Primary)",
                "type": "bar",
                "data": [round(float(r["average_precision"]), 4) for r in ordered],
                "itemStyle": {"color": TEAL, "borderRadius": [0, 4, 4, 0]},
            },
            {
                "name": "ROC-AUC",
                "type": "bar",
                "data": [round(float(r["roc_auc"]), 4) for r in ordered],
                "itemStyle": {"color": SAND, "borderRadius": [0, 4, 4, 0]},
            },
        ],
    }


def risk_bands_echart_options(holdout_bands: list[dict[str, Any]]) -> dict[str, Any]:
    """Apache ECharts calibration check across Lower / Gray Zone / Elevated bands."""

    labels = [b["risk_band"].split(" (")[0] for b in holdout_bands]
    return {
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
        "legend": {"top": 0, "textStyle": {"color": INK, "fontSize": 11}},
        "grid": {"left": "4%", "right": "4%", "top": "16%", "bottom": "8%", "containLabel": True},
        "xAxis": {"type": "category", "data": labels, "axisLabel": {"color": INK, "fontSize": 11}},
        "yAxis": {"type": "value", "name": "Rate (%)", "max": 60, "splitLine": {"lineStyle": {"color": GRID}}},
        "series": [
            {
                "name": "Observed Holdout Yes (%)",
                "type": "bar",
                "data": [round(float(b["observed_yes_percent"]), 1) for b in holdout_bands],
                "itemStyle": {"color": TEAL, "borderRadius": [6, 6, 0, 0]},
                "label": {"show": True, "position": "top", "formatter": "{c}%", "fontSize": 11},
            },
            {
                "name": "Mean Model Score (%)",
                "type": "bar",
                "data": [round(float(b["mean_pred_pct"] if "mean_pred_pct" in b else b["mean_predicted_percent"]), 1) for b in holdout_bands],
                "itemStyle": {"color": SAND, "borderRadius": [6, 6, 0, 0]},
                "label": {"show": True, "position": "top", "formatter": "{c}%", "fontSize": 11},
            },
        ],
    }
