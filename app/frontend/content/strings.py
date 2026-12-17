"""Centralized English copywriting and domain disclosures (i18n-ready)."""

from __future__ import annotations

BRAND = {
    "name": "off the transcript.",
    "tagline": "There's more to a student than their grades.",
    "subtitle": "Student Mental Health Research & ML Simulation",
    "footer_note": "Educational research demonstration · Uncalibrated statistical outputs · Not a clinical diagnosis tool.",
}

OVERVIEW_COPY = {
    "eyebrow": "STUDENT MENTAL HEALTH RESEARCH",
    "hero_title": "Beyond grades. Beneath the surface.",
    "hero_desc": (
        "An end-to-end data science study exploring the academic and social factors associated with recorded "
        "student mental health outcomes across 4,464 university survey records."
    ),
    "primary_cta": "Explore Screening Lab",
    "secondary_cta": "View Research Findings",
    "notice": (
        "This application presents observational survey findings and an educational model simulation. "
        "It is not clinically validated and must never be used for diagnosis or administrative decisions."
    ),
}

# Presentation-layer non-causal wording mapping (preserves underlying eda_aggregates.json unmodified).
NON_CAUSAL_FINDING_OVERRIDES: dict[str, dict[str, str]] = {
    "cgpa_buffering": {
        "kicker": "CONDITIONAL ASSOCIATION",
        "title": "Friend-circle status is associated with differences in recorded positive-label rates across CGPA groups.",
        "summary": (
            "In the lowest CGPA tertile, having no friend circle aligns with 44.5% recorded Depression=Yes vs 26.9% "
            "when reporting a friend circle (-17.6 percentage-point difference; interaction Holm p = 0.0117). "
            "Observational association only."
        ),
    }
}

SCREENING_COPY = {
    "eyebrow": "EDUCATIONAL MODEL SIMULATION",
    "title": "Student Context Simulator",
    "subtitle": "Explore how the frozen Random Forest research model responds to hypothetical student circumstances.",
    "privacy_notice": (
        "This research simulation is not clinically validated and cannot determine whether a person has depression. "
        "Use fictional profiles only; no inputs are logged or stored."
    ),
    "score_label": "Uncalibrated model score",
    "lower_title": "Lower Score Band (< 0.20)",
    "gray_title": "Gray Uncertainty Band (0.20 to < 0.35)",
    "elevated_title": "Elevated Score Band (>= 0.35)",
    "band_descriptions": {
        "lower": (
            "Model score falls below 0.20. In the untouched holdout cohort (n=893), 9.8% of records in this band "
            "still carried a recorded Depression=Yes outcome. A lower model score is not a guarantee of absence of distress."
        ),
        "gray_zone": (
            "Model score falls in the 0.20 to < 0.35 gray band around the survey baseline (26.9%). In training data, "
            "45.5% of repeated socio-demographic profiles contain both Yes and No outcomes; score ambiguity warrants validated human check-in rather than hard binary classification."
        ),
        "elevated": (
            "Model score is at or above 0.35, matching contexts with higher recorded survey prevalence (46.6% on holdout). "
            "This reflects statistical association in observational survey records, not a clinical depression diagnosis."
        ),
    },
}

EXPLORER_COPY = {
    "eyebrow": "DESCRIPTIVE ANALYTICS (TRAIN SPLIT ONLY, n=3,571)",
    "title": "Data Explorer",
    "subtitle": "Inspect verified distributions with 95% Wilson confidence intervals, two-way interactions, and unsupervised student archetypes.",
}

FINDINGS_COPY = {
    "eyebrow": "MULTIVARIATE & STRATIFIED EVIDENCE",
    "title": "Research Findings",
    "subtitle": "Key patterns resolved after confounding adjustment, interaction likelihood-ratio tests, and Holm-Bonferroni correction.",
}

OBSERVATORY_COPY = {
    "eyebrow": "ML EXPERIMENT TRACKING",
    "title": "Model Observatory",
    "subtitle": "Transparent benchmarking across eight model families, learning-curve diagnostics, three-zone evaluation, and TreeSHAP attributions.",
}

RESPONSIBLE_AI_COPY = {
    "eyebrow": "GOVERNANCE, FAIRNESS & SAFETY",
    "title": "Responsible AI",
    "subtitle": "Documented target leakage, subgroup sensitivity gaps, observational limits, and strict non-clinical boundaries.",
}

METHODOLOGY_COPY = {
    "eyebrow": "PIPELINE & REPRODUCIBILITY",
    "title": "Methodology & Architecture",
    "subtitle": "End-to-end lineage from frozen notebooks 00-05 to aggregate API contracts and artifact checksums.",
}
