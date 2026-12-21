from __future__ import annotations

import pandas as pd


def audit_data(train: pd.DataFrame, holdout: pd.DataFrame, predictors: list[str], target: str = "Depression") -> dict:
    if train.columns.tolist() != holdout.columns.tolist():
        raise ValueError("Partition schema mismatch")
    if target not in train or not set(predictors) <= set(train.columns):
        raise ValueError("Missing target or approved predictors")
    if train.isna().any().any() or holdout.isna().any().any():
        raise ValueError("Missing values require an explicit decision")
    combined = pd.concat([train, holdout], ignore_index=True)
    groups = combined.groupby(predictors, dropna=False)[target]
    train_profiles = set(map(tuple, train[predictors].itertuples(index=False, name=None)))
    holdout_profiles = set(map(tuple, holdout[predictors].itertuples(index=False, name=None)))
    male_rel = combined.loc[combined.Gender.eq("Male") & combined.Relationship_status.eq("In a Relationship")]
    bounds = {
        "age_outside_15_100": int((~combined.Age.between(15, 100)).sum()),
        "semester_outside_1_12": int((~combined.Current_semester.between(1, 12)).sum()),
        "cgpa_outside_0_4": int((~combined.CGPA.between(0, 4)).sum()),
        "negative_cost": int((combined.Cost_without_study < 0).sum()),
    }
    partition_structure = {}
    for column in predictors:
        if pd.api.types.is_numeric_dtype(train[column]):
            partition_structure[column] = {
                "development_range": [float(train[column].min()), float(train[column].max())],
                "holdout_range": [float(holdout[column].min()), float(holdout[column].max())],
                "development_mean": float(train[column].mean()),
                "holdout_mean": float(holdout[column].mean()),
            }
        else:
            partition_structure[column] = {
                "development_categories": sorted(map(str, train[column].unique())),
                "holdout_categories": sorted(map(str, holdout[column].unique())),
            }
    relationship_marital = pd.crosstab(combined["Relationship_status"], combined["Marital_status"])
    return {
        "rows": {"development": len(train), "historical_holdout": len(holdout)},
        "schema": train.columns.tolist(), "missing_cells": 0,
        "exact_full_row_duplicates": int(combined.duplicated().sum()),
        "approved_profile_duplicate_excess": int(combined.duplicated(predictors).sum()),
        "conflicting_label_profiles": int((groups.nunique() > 1).sum()),
        "cross_partition_profile_overlap": len(train_profiles & holdout_profiles),
        "boundary_flags": bounds,
        "partition_structure": partition_structure,
        "target_counts": {"development": train[target].value_counts().to_dict(),
                          "historical_holdout": holdout[target].value_counts().to_dict()},
        "relationship_marital_counts": {str(status): {str(marital): int(count) for marital, count in row.items()}
                                        for status, row in relationship_marital.to_dict(orient="index").items()},
        "male_in_relationship": {
            "development_n": int((train.Gender.eq("Male") & train.Relationship_status.eq("In a Relationship")).sum()),
            "development_positive_n": int(train.loc[train.Gender.eq("Male") & train.Relationship_status.eq("In a Relationship"), target].eq("Yes").sum()),
            "historical_holdout_n": int((holdout.Gender.eq("Male") & holdout.Relationship_status.eq("In a Relationship")).sum()),
            "historical_holdout_positive_n": int(holdout.loc[holdout.Gender.eq("Male") & holdout.Relationship_status.eq("In a Relationship"), target].eq("Yes").sum()),
            "n": len(male_rel), "positive_n": int(male_rel[target].eq("Yes").sum()),
            "investigation_required": True,
        },
        "respondent_identity_available": False,
        "predictor_timing_verified": False,
        "outcome_construction_verified": False,
    }
