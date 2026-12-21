from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.special import logit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, balanced_accuracy_score, brier_score_loss,
                             confusion_matrix, log_loss, precision_score, roc_auc_score)
from statsmodels.stats.proportion import proportion_confint

from .splits import assert_matching_folds


def probability_metrics(y, probability, threshold: float = 0.5,
                        reference_prevalence: float | None = None) -> dict:
    y = np.asarray(y, dtype=int)
    p = np.clip(np.asarray(probability, dtype=float), 1e-12, 1 - 1e-12)
    if len(y) != len(p) or not np.isfinite(p).all():
        raise ValueError("Invalid probability array")
    prediction = p >= threshold
    tn, fp, fn, tp = confusion_matrix(y, prediction, labels=[0, 1]).ravel()
    prevalence = float(y.mean())
    reference_rate = prevalence if reference_prevalence is None else float(reference_prevalence)
    if not 0 <= reference_rate <= 1:
        raise ValueError("Invalid reference prevalence")
    reference_brier = float(np.mean((y - reference_rate) ** 2))
    result = {
        "n": len(y), "positive_n": int(y.sum()), "prevalence": prevalence,
        "reference_prevalence": reference_rate,
        "average_precision": float(average_precision_score(y, p)) if len(set(y)) == 2 else None,
        "roc_auc": float(roc_auc_score(y, p)) if len(set(y)) == 2 else None,
        "brier_score": float(brier_score_loss(y, p)),
        "brier_skill_score": float(1 - brier_score_loss(y, p) / reference_brier) if reference_brier else None,
        "log_loss": float(log_loss(y, p, labels=[0, 1])),
        "threshold": threshold, "true_negative": int(tn), "false_positive": int(fp),
        "false_negative": int(fn), "true_positive": int(tp),
        "sensitivity": float(tp / (tp + fn)) if tp + fn else None,
        "specificity": float(tn / (tn + fp)) if tn + fp else None,
        "precision": float(tp / (tp + fp)) if tp + fp else None,
        "balanced_accuracy": float(balanced_accuracy_score(y, prediction)) if len(set(y)) == 2 else None,
    }
    if len(set(y)) == 2 and len(np.unique(p)) > 1:
        fit = LogisticRegression(C=1e6, max_iter=1000).fit(logit(p).reshape(-1, 1), y)
        result["calibration_intercept"] = float(fit.intercept_[0])
        result["calibration_slope"] = float(fit.coef_[0, 0])
    else:
        result["calibration_intercept"] = result["calibration_slope"] = None
    return result


def reliability_table(y, probability, bins: int = 10) -> list[dict]:
    frame = pd.DataFrame({"y": y, "p": probability})
    frame["bin"] = pd.qcut(frame.p, q=min(bins, frame.p.nunique()), duplicates="drop")
    return [{"n": len(group), "positive_n": int(group.y.sum()), "observed": float(group.y.mean()),
             "predicted": float(group.p.mean())} for _, group in frame.groupby("bin", observed=True)]


def subgroup_table(X: pd.DataFrame, y, probability, column: str, threshold: float = 0.5,
                   minimum_n: int = 30, minimum_events: int = 5) -> list[dict]:
    rows = []
    y = np.asarray(y, dtype=int)
    p = np.asarray(probability, dtype=float)
    if len(X) != len(y) or len(y) != len(p):
        raise ValueError("Subgroup arrays misaligned")
    for value, positions in X.reset_index(drop=True).groupby(column, observed=True).indices.items():
        yy, pp = y[positions], p[positions]
        result = probability_metrics(yy, pp, threshold)
        positives = result["positive_n"]
        negatives = len(yy) - positives
        result.update({"group": str(value), "group_feature": column,
                       "insufficient_data": len(yy) < minimum_n or positives < minimum_events or negatives < minimum_events,
                       "sensitivity_ci_95": list(proportion_confint(result["true_positive"], positives, method="wilson")) if positives else None,
                       "specificity_ci_95": list(proportion_confint(result["true_negative"], negatives, method="wilson")) if negatives else None})
        if result["insufficient_data"]:
            result["average_precision"] = result["roc_auc"] = None
        rows.append(result)
    return rows


def paired_fold_difference(left: list[dict], right: list[dict], metric: str, folds_per_repeat: int) -> dict:
    assert_matching_folds([r["fold_identity"] for r in left], [r["fold_identity"] for r in right])
    from scipy import stats
    difference = np.asarray([a[metric] - b[metric] for a, b in zip(left, right)], dtype=float)
    n = len(difference)
    variance = float(difference.var(ddof=1))
    se = float(np.sqrt((1 / n + 1 / (folds_per_repeat - 1)) * variance))
    margin = float(stats.t.ppf(0.975, n - 1) * se)
    return {"mean_difference": float(difference.mean()), "corrected_ci_95": [float(difference.mean() - margin), float(difference.mean() + margin)],
            "folds": n, "method": "corrected resampled t interval; exploratory correlated-CV approximation"}


def fold_distribution(rows: list[dict], metric: str) -> dict:
    values = np.asarray([row["metrics"][metric] for row in rows], dtype=float)
    if not len(values):
        raise ValueError("No folds")
    return {"n_folds": len(values), "mean": float(values.mean()),
            "sd": float(values.std(ddof=1)) if len(values) > 1 else None,
            "min": float(values.min()), "max": float(values.max()),
            "values": values.tolist()}


def bootstrap_interval(y, p, metric: str, seed: int = 45, draws: int = 300) -> dict:
    rng = np.random.default_rng(seed)
    y, p = np.asarray(y), np.asarray(p)
    values = []
    for _ in range(draws):
        ids = rng.integers(0, len(y), len(y))
        yy, pp = y[ids], p[ids]
        if metric == "average_precision":
            value = float(average_precision_score(yy, pp)) if len(set(yy)) == 2 else None
        elif metric == "roc_auc":
            value = float(roc_auc_score(yy, pp)) if len(set(yy)) == 2 else None
        elif metric == "brier_score":
            value = float(brier_score_loss(yy, pp))
        else:
            raise ValueError("Unsupported bootstrap metric")
        if value is not None:
            values.append(value)
    return {"ci_95": np.quantile(values, [0.025, 0.975]).tolist(), "draws_valid": len(values),
            "limitation": "Conditions on this sample and fitted predictions; does not capture model selection or cluster dependence"}
