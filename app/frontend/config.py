"""Centralized design tokens, canonical routes, and approved constants for Frontend V2."""

from __future__ import annotations

PALETTE = {
    "canvas": "#F5F6F2",
    "surface": "#FFFFFF",
    "surface_muted": "#EDF1EC",
    "border": "#DFE5DF",
    "primary": "#214E44",
    "primary_hover": "#183F3B",
    "sage": "#85A99C",
    "text_primary": "#183F3B",
    "text_secondary": "#52645D",
    "text_muted": "#66736C",
    "band_lower": "#85A99C",
    "band_gray": "#D8B574",
    "band_elevated": "#C78B83",
}

SCORE_BANDS = {
    "lower_cutoff": 0.20,
    "elevated_cutoff": 0.35,
}

NAV_GROUPS: list[dict[str, object]] = [
    {
        "group": "Research",
        "items": [
            {"label": "Overview", "path": "/", "icon": "home", "aliases": ["/"]},
            {"label": "Screening Lab", "path": "/screening", "icon": "tune", "aliases": ["/screening", "/playground"]},
            {"label": "Data Explorer", "path": "/explore", "icon": "bar_chart", "aliases": ["/explore"]},
            {"label": "Research Findings", "path": "/findings", "icon": "article", "aliases": ["/findings", "/between-the-lines"]},
        ],
    },
    {
        "group": "Technical",
        "items": [
            {"label": "Model Observatory", "path": "/observatory", "icon": "analytics", "aliases": ["/observatory"]},
            {"label": "Responsible AI", "path": "/responsible-ai", "icon": "verified_user", "aliases": ["/responsible-ai"]},
            {"label": "Methodology", "path": "/methodology", "icon": "schema", "aliases": ["/methodology", "/under-the-hood"]},
        ],
    },
]

LIVING_COST_CURRENCIES: dict[str, str] = {
    "BDT": "BDT · Bangladeshi Taka",
    "IDR": "IDR · Indonesian Rupiah",
    "USD": "USD · US Dollar",
    "EUR": "EUR · Euro",
    "GBP": "GBP · British Pound",
    "MYR": "MYR · Malaysian Ringgit",
    "SGD": "SGD · Singapore Dollar",
    "INR": "INR · Indian Rupee",
}

PREDICTOR_FIELD_META: dict[str, dict[str, object]] = {
    "Age": {
        "label": "Age (years)",
        "group": "Personal Context",
        "help": "Survey range in training data: 17-28 years (accepted range 15-100).",
        "min": 15,
        "max": 100,
        "step": 1,
    },
    "Gender": {
        "label": "Gender",
        "group": "Personal Context",
        "help": "Self-reported binary survey category (Female / Male).",
        "options": ["Female", "Male"],
    },
    "Family_background": {
        "label": "Family Economic Background",
        "group": "Personal Context",
        "help": "Self-reported household socioeconomic tier from the questionnaire.",
        "options": ["Lower Middle class", "Middle class", "Rich class"],
    },
    "Marital_status": {
        "label": "Marital Status",
        "group": "Personal Context",
        "help": "Reported civil status (Unmarried, Married, Separated).",
        "options": ["Unmarried", "Married", "Separated"],
    },
    "CGPA": {
        "label": "Cumulative GPA (0.00-4.00)",
        "group": "Academic Context",
        "help": "4.00 grading scale. Training median is 3.42 (Yes) vs 3.50 (No).",
        "min": 0.0,
        "max": 4.0,
        "step": 0.05,
    },
    "Current_semester": {
        "label": "Current Semester (0-13)",
        "group": "Academic Context",
        "help": "Academic semester count; 0 and 13 exist in source records as boundary values.",
        "min": 0,
        "max": 13,
        "step": 1,
    },
    "Relationship_status": {
        "label": "Relationship Status",
        "group": "Social & Living Context",
        "help": "Strongest univariate predictor in EDA; In a Relationship carries low binary sensitivity (6.1% holdout).",
        "options": ["Single", "In a Relationship", "Complicated"],
    },
    "friend_circle": {
        "label": "Active Friend Circle",
        "group": "Social & Living Context",
        "help": "Indicates whether the respondent reports having a supportive peer circle.",
        "options": ["Yes", "No"],
    },
    "Living_style": {
        "label": "Living Arrangement",
        "group": "Social & Living Context",
        "help": "Bachelor (shared/dorm/away from family) vs. living with Family.",
        "options": ["Bachelor", "Family"],
    },
    "Cost_without_study": {
        "label": "Monthly Living Cost (non-tuition)",
        "group": "Social & Living Context",
        "help": "Self-reported non-tuition monthly expenditure in your chosen currency.",
        "min": 0,
        "max": 1000000000,
        "step": 1,
    },
}
