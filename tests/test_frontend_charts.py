import plotly.graph_objects as go

from backend.data_access import ResearchDataAccess
from frontend.charts import (
    cluster_figure,
    clustering_echart_options,
    clustering_method_figure,
    distribution_figure,
    explainability_figure,
    interaction_heatmap_figure,
    learning_curve_figure,
    model_comparison_figure,
    odds_ratio_figure,
    preview_figure,
    repeated_cv_echart_options,
    risk_bands_echart_options,
    screening_echart_options,
    screening_gauge_figure,
    subgroup_gap_figure,
)


def test_all_plotly_chart_builders_render_from_real_aggregates():
    adapter = ResearchDataAccess()

    for dist in adapter.distributions():
        fig = distribution_figure(dist.model_dump())
        assert isinstance(fig, go.Figure)
        assert len(fig.data) == 1

    for matrix in adapter.interactions().values():
        fig = interaction_heatmap_figure(matrix.model_dump())
        assert isinstance(fig, go.Figure)
        assert len(fig.data) == 1

    findings = adapter.findings().model_dump()
    assert isinstance(cluster_figure(findings["clusters"]), go.Figure)
    assert isinstance(odds_ratio_figure(findings["adjusted_odds_ratios"]), go.Figure)

    exp = adapter.experiments().model_dump()
    assert isinstance(clustering_method_figure(exp["clustering"]["method_comparison"]), go.Figure)
    assert isinstance(model_comparison_figure(exp["experiments"]), go.Figure)
    assert isinstance(
        explainability_figure(exp["permutation_importance"], "ap_importance_mean", "PR-AUC drop"),
        go.Figure,
    )
    assert isinstance(
        explainability_figure(exp["treeshap_importance"], "mean_abs_shap", "Mean |SHAP|"),
        go.Figure,
    )
    assert isinstance(subgroup_gap_figure(exp["subgroup_audits"]), go.Figure)
    assert isinstance(learning_curve_figure(exp["learning_curves"]), go.Figure)
    assert isinstance(screening_gauge_figure(31.0, 20.0, 35.0), go.Figure)
    assert isinstance(preview_figure(), go.Figure)

    # Apache ECharts config builders
    assert screening_echart_options(31.0)["series"][0]["type"] == "gauge"
    assert clustering_echart_options(exp["clustering"]["method_comparison"])["series"][0]["type"] == "bar"
    assert len(repeated_cv_echart_options(exp["repeated_cv"])["series"]) == 2
    meta = adapter.model_metadata().model_dump()
    assert len(risk_bands_echart_options(meta["risk_bands"]["holdout"])["series"]) == 2
