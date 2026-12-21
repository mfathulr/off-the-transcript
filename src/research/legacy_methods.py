"""Reusable utilities for the student-depression modeling workflow.

The notebook owns experiment hypotheses and interpretation. This module owns
repeatable mechanics: data-contract validation, fold-safe feature engineering,
cross-validation summaries, probability diagnostics, threshold analysis, and
subgroup error audits.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from catboost import CatBoostClassifier
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin
from sklearn.calibration import calibration_curve
from sklearn.cluster import (
    AgglomerativeClustering,
    Birch,
    DBSCAN,
    HDBSCAN,
    KMeans,
    SpectralClustering,
)
from sklearn.compose import ColumnTransformer, make_column_selector
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    adjusted_rand_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    calinski_harabasz_score,
    confusion_matrix,
    davies_bouldin_score,
    f1_score,
    log_loss,
    make_scorer,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
    silhouette_score,
)
from sklearn.mixture import GaussianMixture
from statsmodels.stats.proportion import proportion_confint
from sklearn.model_selection import (
    RandomizedSearchCV,
    cross_val_predict,
    cross_validate,
    learning_curve,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


RANDOM_STATE = 42


@dataclass(frozen=True)
class PreparedData:
    """Validated train/test inputs and their persisted contract."""

    train: pd.DataFrame
    test: pd.DataFrame
    manifest: dict[str, Any]
    X_train: pd.DataFrame
    y_train: pd.Series
    X_test: pd.DataFrame
    y_test: pd.Series


@dataclass(frozen=True)
class CVExperiment:
    """Aggregate and split-level scores from a cross-validation experiment."""

    summary: pd.DataFrame
    fold_scores: pd.DataFrame


def file_sha256(path: Path) -> str:
    """Return the SHA-256 fingerprint for a file."""

    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_prepared_data(project_root: Path) -> PreparedData:
    """Load and validate the split contract produced by notebook 01."""

    manifest_path = project_root / "data/processed/student_depression_split_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError("Run notebook 01 before notebook 02.")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    required = {
        "source",
        "source_sha256",
        "target",
        "columns",
        "modeling_features",
        "excluded_from_modeling",
        "train_file",
        "test_file",
        "train_sha256",
        "test_sha256",
        "train_rows",
        "test_rows",
    }
    missing = required.difference(manifest)
    if missing:
        raise ValueError(f"Prepared-data manifest is missing keys: {sorted(missing)}")

    train_path = project_root / manifest["train_file"]
    test_path = project_root / manifest["test_file"]
    source_path = project_root / manifest["source"]
    for path in (train_path, test_path, source_path):
        if not path.exists():
            raise FileNotFoundError(path)

    expected_hashes = {
        source_path: manifest["source_sha256"],
        train_path: manifest["train_sha256"],
        test_path: manifest["test_sha256"],
    }
    for path, expected in expected_hashes.items():
        actual = file_sha256(path)
        if actual != expected:
            raise ValueError(f"Checksum mismatch for {path}: {actual} != {expected}")

    train = pd.read_csv(train_path)
    test = pd.read_csv(test_path)
    target = manifest["target"]
    features = manifest["modeling_features"]

    if train.columns.tolist() != test.columns.tolist() or train.columns.tolist() != manifest["columns"]:
        raise ValueError("Prepared train/test schemas do not match the manifest.")
    if len(train) != manifest["train_rows"] or len(test) != manifest["test_rows"]:
        raise ValueError("Prepared row counts do not match the manifest.")
    if target in features or not set(features).issubset(train.columns):
        raise ValueError("Invalid modeling feature scope in the manifest.")
    if set(features).intersection(manifest["excluded_from_modeling"]):
        raise ValueError("Excluded fields are present in the modeling feature scope.")
    if train.isna().any().any() or test.isna().any().any():
        raise ValueError("Prepared data contains missing values.")
    if train.duplicated().any() or test.duplicated().any():
        raise ValueError("Prepared data contains duplicate rows.")

    X_train = train.loc[:, features].copy()
    X_test = test.loc[:, features].copy()
    y_train = train[target].eq("Yes").astype(int)
    y_test = test[target].eq("Yes").astype(int)
    if set(y_train.unique()) != {0, 1} or set(y_test.unique()) != {0, 1}:
        raise ValueError("Expected both binary target classes in each split.")

    return PreparedData(train, test, manifest, X_train, y_train, X_test, y_test)


def load_eda_handoff(
    project_root: Path,
    expected_source_sha256: str | None = None,
) -> dict[str, Any]:
    """Load and verify the aggregate EDA handoff produced by notebook 01."""

    handoff_path = project_root / "app/backend/data/eda_aggregates.json"
    if not handoff_path.exists():
        raise FileNotFoundError(
            "Run notebook 01 (including Section 11 export) before running notebook 02."
        )
    payload = json.loads(handoff_path.read_text(encoding="utf-8"))
    if expected_source_sha256 and payload.get("source_sha256") != expected_source_sha256:
        raise ValueError(
            f"EDA handoff checksum mismatch: {payload.get('source_sha256')} != {expected_source_sha256}"
        )
    return payload


class StudentFeatureEngineer(BaseEstimator, TransformerMixin):
    """Deterministic, target-agnostic feature engineering for pandas inputs."""

    def __init__(
        self,
        add_age_squared: bool = False,
        add_log_cost: bool = False,
        add_boundary_flags: bool = False,
        add_eda_interactions: bool = False,
        drop_marital_status: bool = False,
    ) -> None:
        self.add_age_squared = add_age_squared
        self.add_log_cost = add_log_cost
        self.add_boundary_flags = add_boundary_flags
        self.add_eda_interactions = add_eda_interactions
        self.drop_marital_status = drop_marital_status

    def fit(self, X: pd.DataFrame, y: pd.Series | None = None) -> "StudentFeatureEngineer":
        self.feature_names_in_ = np.asarray(X.columns, dtype=object)
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        if not isinstance(X, pd.DataFrame):
            raise TypeError("StudentFeatureEngineer requires a pandas DataFrame.")
        output = X.copy()

        if self.add_age_squared:
            output["Age_squared"] = output["Age"].astype(float) ** 2
        if self.add_log_cost:
            cost = output["Cost_without_study"].astype(float)
            if (cost < 0).any():
                raise ValueError("Cost_without_study must be nonnegative for log1p.")
            output["log1p_Cost_without_study"] = np.log1p(cost)
        if self.add_boundary_flags:
            semester = output["Current_semester"].astype(float)
            output["semester_outside_1_12"] = ((semester < 1) | (semester > 12)).astype(int)
            output["zero_cost"] = output["Cost_without_study"].eq(0).astype(int)
        if self.add_eda_interactions:
            output["Gender_x_Relationship_status"] = (
                output["Gender"].astype(str) + "__" + output["Relationship_status"].astype(str)
            )
            output["CGPA_x_friend_circle"] = (
                output["CGPA"].astype(float) * output["friend_circle"].eq("Yes").astype(float)
            )
        if self.drop_marital_status:
            output = output.drop(columns="Marital_status")
        return output

    def get_feature_names_out(self, input_features: Sequence[str] | None = None) -> np.ndarray:
        columns = list(input_features if input_features is not None else self.feature_names_in_)
        if self.add_age_squared:
            columns.append("Age_squared")
        if self.add_log_cost:
            columns.append("log1p_Cost_without_study")
        if self.add_boundary_flags:
            columns.extend(["semester_outside_1_12", "zero_cost"])
        if self.add_eda_interactions:
            columns.extend(["Gender_x_Relationship_status", "CGPA_x_friend_circle"])
        if self.drop_marital_status:
            columns.remove("Marital_status")
        return np.asarray(columns, dtype=object)


class NativeCatBoostClassifier(ClassifierMixin, BaseEstimator):
    """A clone-safe sklearn adapter for CatBoost with named categorical fields."""

    def __init__(
        self,
        cat_features: tuple[str, ...] = (),
        iterations: int = 300,
        depth: int = 5,
        learning_rate: float = 0.05,
        l2_leaf_reg: float = 3.0,
        random_strength: float = 1.0,
        border_count: int = 64,
        auto_class_weights: str | None = None,
        loss_function: str = "Logloss",
        random_seed: int = RANDOM_STATE,
        thread_count: int = 1,
    ) -> None:
        self.cat_features = cat_features
        self.iterations = iterations
        self.depth = depth
        self.learning_rate = learning_rate
        self.l2_leaf_reg = l2_leaf_reg
        self.random_strength = random_strength
        self.border_count = border_count
        self.auto_class_weights = auto_class_weights
        self.loss_function = loss_function
        self.random_seed = random_seed
        self.thread_count = thread_count

    def fit(self, X: pd.DataFrame, y: Sequence[int]) -> "NativeCatBoostClassifier":
        if not isinstance(X, pd.DataFrame):
            raise TypeError("NativeCatBoostClassifier requires a pandas DataFrame.")
        self.model_ = CatBoostClassifier(
            iterations=self.iterations,
            depth=self.depth,
            learning_rate=self.learning_rate,
            l2_leaf_reg=self.l2_leaf_reg,
            random_strength=self.random_strength,
            border_count=self.border_count,
            auto_class_weights=self.auto_class_weights,
            loss_function=self.loss_function,
            random_seed=self.random_seed,
            thread_count=self.thread_count,
            verbose=False,
            allow_writing_files=False,
        )
        self.model_.fit(X, y, cat_features=list(self.cat_features))
        self.classes_ = np.asarray(self.model_.classes_)
        self.n_features_in_ = X.shape[1]
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return np.asarray(self.model_.predict(X)).reshape(-1).astype(int)

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return np.asarray(self.model_.predict_proba(X))


def make_preprocessor() -> ColumnTransformer:
    """Create fold-fitted numeric scaling and categorical encoding."""

    return ColumnTransformer(
        transformers=[
            (
                "numeric",
                StandardScaler(),
                make_column_selector(dtype_include=np.number),
            ),
            (
                "categorical",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                make_column_selector(dtype_exclude=np.number),
            ),
        ],
        sparse_threshold=0,
    )


def make_model_pipeline(
    estimator: BaseEstimator,
    feature_options: Mapping[str, bool] | None = None,
) -> Pipeline:
    """Build a leakage-safe feature-engineering and modeling pipeline."""

    options = dict(feature_options or {})
    return Pipeline(
        steps=[
            ("feature_engineering", StudentFeatureEngineer(**options)),
            ("preprocessing", make_preprocessor()),
            ("model", estimator),
        ]
    )


def make_native_categorical_pipeline(
    estimator: BaseEstimator,
    feature_options: Mapping[str, bool] | None = None,
) -> Pipeline:
    """Build a pipeline that preserves pandas categorical columns for CatBoost.

    The estimator is responsible for its own numeric and categorical handling;
    only deterministic, target-agnostic feature engineering is applied here.
    """

    options = dict(feature_options or {})
    return Pipeline(
        steps=[
            ("feature_engineering", StudentFeatureEngineer(**options)),
            ("model", estimator),
        ]
    )


def class_balance_table(y: pd.Series) -> pd.DataFrame:
    """Return class counts and percentages with stable labels."""

    counts = y.value_counts().sort_index().rename(index={0: "No", 1: "Yes"})
    return pd.DataFrame(
        {"count": counts.astype(int), "percent": 100 * counts / counts.sum()}
    )


def fold_prevalence_table(cv: Any, X: pd.DataFrame, y: pd.Series) -> pd.DataFrame:
    """Audit validation prevalence for every configured split."""

    rows: list[dict[str, Any]] = []
    for split, (fit_index, valid_index) in enumerate(cv.split(X, y), start=1):
        rows.append(
            {
                "split": split,
                "fit_rows": len(fit_index),
                "validation_rows": len(valid_index),
                "fit_positive_rate": float(y.iloc[fit_index].mean()),
                "validation_positive_rate": float(y.iloc[valid_index].mean()),
            }
        )
    return pd.DataFrame(rows)


def _scoring() -> dict[str, Any]:
    return {
        "average_precision": "average_precision",
        "roc_auc": "roc_auc",
        "balanced_accuracy": "balanced_accuracy",
        "precision": make_scorer(precision_score, zero_division=0),
        "recall": make_scorer(recall_score, zero_division=0),
        "specificity": make_scorer(recall_score, pos_label=0, zero_division=0),
        "f1": make_scorer(f1_score, zero_division=0),
        "neg_log_loss": "neg_log_loss",
        "neg_brier_score": "neg_brier_score",
    }


def evaluate_cv(
    name: str,
    estimator: BaseEstimator,
    X: pd.DataFrame,
    y: pd.Series,
    cv: Any,
    n_jobs: int = -1,
) -> CVExperiment:
    """Evaluate one estimator and retain aggregate plus split-level metrics."""

    raw = cross_validate(
        estimator,
        X,
        y,
        cv=cv,
        scoring=_scoring(),
        return_train_score=False,
        error_score="raise",
        n_jobs=n_jobs,
    )
    fold_scores = pd.DataFrame(
        {
            "split": np.arange(1, len(raw["test_average_precision"]) + 1),
            "average_precision": raw["test_average_precision"],
            "roc_auc": raw["test_roc_auc"],
            "balanced_accuracy": raw["test_balanced_accuracy"],
            "precision": raw["test_precision"],
            "recall": raw["test_recall"],
            "specificity": raw["test_specificity"],
            "f1": raw["test_f1"],
            "log_loss": -raw["test_neg_log_loss"],
            "brier_score": -raw["test_neg_brier_score"],
        }
    )
    summary_row: dict[str, Any] = {"model": name, "cv_splits": len(fold_scores)}
    for metric in fold_scores.columns.drop("split"):
        summary_row[metric] = fold_scores[metric].mean()
        summary_row[f"{metric}_std"] = fold_scores[metric].std(ddof=1)
    return CVExperiment(pd.DataFrame([summary_row]), fold_scores)


def evaluate_train_val_gap(
    name: str,
    estimator: BaseEstimator,
    X: pd.DataFrame,
    y: pd.Series,
    cv: Any,
    cv_label: str = "5-fold",
    n_jobs: int = -1,
) -> pd.DataFrame:
    """Measure train-vs-validation overfitting gap and fit time across CV splits."""

    raw = cross_validate(
        estimator,
        X,
        y,
        cv=cv,
        scoring={
            "average_precision": "average_precision",
            "roc_auc": "roc_auc",
            "neg_log_loss": "neg_log_loss",
        },
        return_train_score=True,
        error_score="raise",
        n_jobs=n_jobs,
    )
    train_ap = float(np.mean(raw["train_average_precision"]))
    val_ap = float(np.mean(raw["test_average_precision"]))
    train_roc = float(np.mean(raw["train_roc_auc"]))
    val_roc = float(np.mean(raw["test_roc_auc"]))
    train_loss = float(-np.mean(raw["train_neg_log_loss"]))
    val_loss = float(-np.mean(raw["test_neg_log_loss"]))
    return pd.DataFrame(
        [
            {
                "model": name,
                "cv_scheme": cv_label,
                "splits": int(len(raw["test_average_precision"])),
                "train_pr_auc": train_ap,
                "val_pr_auc": val_ap,
                "val_pr_auc_std": float(np.std(raw["test_average_precision"], ddof=1)),
                "pr_auc_gap": train_ap - val_ap,
                "train_roc_auc": train_roc,
                "val_roc_auc": val_roc,
                "roc_auc_gap": train_roc - val_roc,
                "train_log_loss": train_loss,
                "val_log_loss": val_loss,
                "mean_fit_seconds": float(np.mean(raw["fit_time"])),
            }
        ]
    )


def compute_learning_curve_table(
    name: str,
    estimator: BaseEstimator,
    X: pd.DataFrame,
    y: pd.Series,
    cv: Any,
    train_sizes: Sequence[float] = (0.15, 0.30, 0.50, 0.70, 0.85, 1.0),
    scoring: str = "average_precision",
    n_jobs: int = -1,
) -> pd.DataFrame:
    """Compute stratified learning curves (train vs. validation scores across sample sizes)."""

    sizes, train_scores, val_scores = learning_curve(
        estimator,
        X,
        y,
        cv=cv,
        train_sizes=list(train_sizes),
        scoring=scoring,
        shuffle=True,
        random_state=RANDOM_STATE,
        n_jobs=n_jobs,
    )
    rows = []
    for idx, n_samples in enumerate(sizes):
        train_mean = float(np.mean(train_scores[idx]))
        val_mean = float(np.mean(val_scores[idx]))
        rows.append(
            {
                "model": name,
                "train_samples": int(n_samples),
                "train_score_mean": train_mean,
                "train_score_std": float(np.std(train_scores[idx], ddof=1)),
                "val_score_mean": val_mean,
                "val_score_std": float(np.std(val_scores[idx], ddof=1)),
                "overfit_gap": train_mean - val_mean,
            }
        )
    return pd.DataFrame(rows)


def plot_learning_curves(table: pd.DataFrame, metric_label: str = "PR-AUC") -> None:
    """Plot learning curves (train vs. validation with ±1 std bands) per model."""

    models = list(dict.fromkeys(table["model"]))
    ncols = 2
    nrows = int(np.ceil(len(models) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(12, 4.2 * nrows), sharey=True)
    axes_flat = np.atleast_1d(axes).ravel()

    for ax, model_name in zip(axes_flat, models):
        sub = table.loc[table["model"] == model_name].sort_values("train_samples")
        x = sub["train_samples"].to_numpy()
        tr_m = sub["train_score_mean"].to_numpy()
        tr_s = sub["train_score_std"].to_numpy()
        va_m = sub["val_score_mean"].to_numpy()
        va_s = sub["val_score_std"].to_numpy()

        ax.plot(x, tr_m, marker="o", color="#D4A16A", label="Train")
        ax.fill_between(x, tr_m - tr_s, tr_m + tr_s, color="#D4A16A", alpha=0.18)
        ax.plot(x, va_m, marker="o", color="#258E85", label="5-Fold Validation")
        ax.fill_between(x, va_m - va_s, va_m + va_s, color="#258E85", alpha=0.18)
        ax.set(
            title=model_name,
            xlabel="Training fold sample size",
            ylabel=metric_label,
            ylim=(0.35, 1.03),
        )
        ax.grid(True, alpha=0.3)
        ax.legend(loc="lower right")

    for ax in axes_flat[len(models) :]:
        ax.axis("off")

    fig.suptitle(f"Learning Curves — {metric_label} (5-fold CV on X_train)", y=1.01)
    plt.tight_layout()


def corrected_repeated_cv_test(
    reference: CVExperiment,
    candidate: CVExperiment,
    metric: str = "average_precision",
    folds_per_repeat: int = 5,
) -> pd.DataFrame:
    """Compare paired repeated-CV scores with a corrected resampled t-test.

    The correction accounts approximately for overlap between training folds.
    It is a model-development diagnostic, not independent confirmatory evidence.
    """

    reference_values = reference.fold_scores[metric].to_numpy()
    candidate_values = candidate.fold_scores[metric].to_numpy()
    if reference_values.shape != candidate_values.shape:
        raise ValueError("Experiments must use identical CV splits.")
    differences = candidate_values - reference_values
    n = len(differences)
    mean_difference = float(differences.mean())
    variance = float(differences.var(ddof=1))
    correction = (1 / n) + (1 / (folds_per_repeat - 1))
    standard_error = float(np.sqrt(correction * variance))
    if standard_error == 0:
        statistic = np.inf if mean_difference != 0 else 0.0
        p_value = 0.0 if mean_difference != 0 else 1.0
        margin = 0.0
    else:
        statistic = mean_difference / standard_error
        p_value = float(2 * stats.t.sf(abs(statistic), df=n - 1))
        margin = float(stats.t.ppf(0.975, df=n - 1) * standard_error)
    return pd.DataFrame(
        [
            {
                "metric": metric,
                "candidate_minus_reference": mean_difference,
                "corrected_ci_95_low": mean_difference - margin,
                "corrected_ci_95_high": mean_difference + margin,
                "corrected_t": statistic,
                "p_value": p_value,
                "split_wins": int((differences > 0).sum()),
                "split_losses": int((differences < 0).sum()),
                "splits": n,
            }
        ]
    )


def make_random_search(
    estimator: BaseEstimator,
    parameter_distributions: Mapping[str, Sequence[Any]],
    inner_cv: Any,
    n_iter: int,
    random_state: int = RANDOM_STATE,
    n_jobs: int = -1,
) -> RandomizedSearchCV:
    """Create a training-only randomized search scored by average precision."""

    return RandomizedSearchCV(
        estimator=estimator,
        param_distributions=parameter_distributions,
        n_iter=n_iter,
        scoring="average_precision",
        cv=inner_cv,
        refit=True,
        random_state=random_state,
        n_jobs=n_jobs,
        return_train_score=True,
        error_score="raise",
    )


def fit_search(search: RandomizedSearchCV, X: pd.DataFrame, y: pd.Series) -> RandomizedSearchCV:
    """Fit a configured search without exposing the test set."""

    return search.fit(X, y)


def search_summary(name: str, search: RandomizedSearchCV) -> pd.DataFrame:
    """Summarize the selected configuration from a fitted search."""

    return pd.DataFrame(
        [
            {
                "model": name,
                "best_inner_cv_average_precision": search.best_score_,
                "best_parameters": search.best_params_,
            }
        ]
    )


def oof_probabilities(
    estimator: BaseEstimator,
    X: pd.DataFrame,
    y: pd.Series,
    cv: Any,
    n_jobs: int = -1,
) -> np.ndarray:
    """Generate out-of-fold positive-class probabilities."""

    probabilities = cross_val_predict(
        estimator,
        X,
        y,
        cv=cv,
        method="predict_proba",
        n_jobs=n_jobs,
    )
    return np.asarray(probabilities)[:, 1]


def binary_probability_metrics(
    y_true: Sequence[int],
    probability: Sequence[float],
    threshold: float = 0.5,
    name: str = "model",
) -> pd.DataFrame:
    """Compute discrimination, calibration, and threshold-dependent errors."""

    y_array = np.asarray(y_true, dtype=int)
    probability_array = np.asarray(probability, dtype=float)
    prediction = (probability_array >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_array, prediction, labels=[0, 1]).ravel()
    return pd.DataFrame(
        [
            {
                "model": name,
                "threshold": threshold,
                "average_precision": average_precision_score(y_array, probability_array),
                "roc_auc": roc_auc_score(y_array, probability_array),
                "log_loss": log_loss(y_array, probability_array, labels=[0, 1]),
                "brier_score": brier_score_loss(y_array, probability_array),
                "balanced_accuracy": balanced_accuracy_score(y_array, prediction),
                "precision": precision_score(y_array, prediction, zero_division=0),
                "recall_sensitivity": recall_score(y_array, prediction, zero_division=0),
                "specificity": recall_score(y_array, prediction, pos_label=0, zero_division=0),
                "f1": f1_score(y_array, prediction, zero_division=0),
                "true_negative": int(tn),
                "false_positive": int(fp),
                "false_negative": int(fn),
                "true_positive": int(tp),
            }
        ]
    )


def calibration_bins(
    y_true: Sequence[int],
    probability: Sequence[float],
    name: str,
    n_bins: int = 10,
) -> pd.DataFrame:
    """Return observed and predicted rates for a calibration curve."""

    observed, predicted = calibration_curve(
        y_true, probability, n_bins=n_bins, strategy="quantile"
    )
    return pd.DataFrame(
        {"model": name, "mean_predicted_probability": predicted, "observed_rate": observed}
    )


def plot_calibration_comparison(*tables: pd.DataFrame) -> None:
    """Plot one or more precomputed calibration tables."""

    fig, ax = plt.subplots(figsize=(7, 6))
    ax.plot([0, 1], [0, 1], linestyle="--", color="black", label="perfect calibration")
    for table in tables:
        ax.plot(
            table["mean_predicted_probability"],
            table["observed_rate"],
            marker="o",
            label=str(table["model"].iloc[0]),
        )
    ax.set(xlabel="Mean predicted probability", ylabel="Observed positive rate", xlim=(0, 1), ylim=(0, 1))
    ax.legend()
    ax.set_title("Out-of-fold calibration")
    plt.tight_layout()


def threshold_metrics(
    y_true: Sequence[int],
    probability: Sequence[float],
    thresholds: Sequence[float] | None = None,
) -> pd.DataFrame:
    """Evaluate error trade-offs over candidate decision thresholds."""

    candidates = np.asarray(
        thresholds if thresholds is not None else np.round(np.arange(0.05, 0.96, 0.01), 2)
    )
    rows: list[dict[str, Any]] = []
    y_array = np.asarray(y_true, dtype=int)
    probability_array = np.asarray(probability, dtype=float)
    for threshold in candidates:
        prediction = (probability_array >= threshold).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_array, prediction, labels=[0, 1]).ravel()
        sensitivity = recall_score(y_array, prediction, zero_division=0)
        specificity = recall_score(y_array, prediction, pos_label=0, zero_division=0)
        rows.append(
            {
                "threshold": float(threshold),
                "precision": precision_score(y_array, prediction, zero_division=0),
                "sensitivity_recall": sensitivity,
                "specificity": specificity,
                "false_positive_rate": fp / (fp + tn) if fp + tn else np.nan,
                "false_negative_rate": fn / (fn + tp) if fn + tp else np.nan,
                "balanced_accuracy": (sensitivity + specificity) / 2,
                "f1": f1_score(y_array, prediction, zero_division=0),
                "false_positive": int(fp),
                "false_negative": int(fn),
                "predicted_positive": int(fp + tp),
            }
        )
    return pd.DataFrame(rows)


def threshold_candidates(
    table: pd.DataFrame,
    recall_floor: float = 0.80,
) -> pd.DataFrame:
    """Return transparent threshold candidates without using holdout labels."""

    default_index = (table["threshold"] - 0.5).abs().idxmin()
    balanced_index = table["balanced_accuracy"].idxmax()
    f1_index = table["f1"].idxmax()
    eligible = table.loc[table["sensitivity_recall"] >= recall_floor]
    recall_index = eligible["precision"].idxmax() if not eligible.empty else table["sensitivity_recall"].idxmax()
    selections = [
        ("default_0.5", default_index),
        ("max_balanced_accuracy", balanced_index),
        ("max_f1", f1_index),
        (f"best_precision_with_recall_at_least_{recall_floor:.2f}", recall_index),
    ]
    rows = []
    for rule, index in selections:
        row = table.loc[index].to_dict()
        row["selection_rule"] = rule
        rows.append(row)
    return pd.DataFrame(rows).drop_duplicates(subset=["selection_rule"])


def plot_threshold_tradeoffs(table: pd.DataFrame) -> None:
    """Plot sensitivity, specificity, precision, and balanced accuracy by threshold."""

    fig, ax = plt.subplots(figsize=(9, 5))
    for metric in ("sensitivity_recall", "specificity", "precision", "balanced_accuracy"):
        ax.plot(table["threshold"], table[metric], label=metric)
    ax.axvline(0.5, linestyle="--", color="black", alpha=0.7, label="default 0.5")
    ax.set(xlabel="Decision threshold", ylabel="Metric", ylim=(0, 1))
    ax.legend(ncol=2)
    ax.set_title("Training out-of-fold threshold trade-offs")
    plt.tight_layout()


def _compute_group_error_row(
    group_y: np.ndarray,
    group_probability: np.ndarray,
    threshold: float,
    metadata: Mapping[str, Any],
) -> dict[str, Any]:
    """Compute subgroup probability and thresholded error diagnostics."""

    prediction = (group_probability >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(group_y, prediction, labels=[0, 1]).ravel()
    return {
        **metadata,
        "n": int(len(group_y)),
        "positive_n": int(group_y.sum()),
        "observed_positive_rate": float(group_y.mean()),
        "mean_predicted_probability": float(group_probability.mean()),
        "sensitivity_recall": recall_score(group_y, prediction, zero_division=0),
        "specificity": recall_score(group_y, prediction, pos_label=0, zero_division=0),
        "false_positive_rate": fp / (fp + tn) if fp + tn else np.nan,
        "false_negative_rate": fn / (fn + tp) if fn + tp else np.nan,
        "false_positive": int(fp),
        "false_negative": int(fn),
        "brier_score": brier_score_loss(group_y, group_probability),
    }


def subgroup_metrics(
    frame: pd.DataFrame,
    y_true: Sequence[int],
    probability: Sequence[float],
    group_column: str,
    threshold: float,
    minimum_group_size: int = 30,
) -> pd.DataFrame:
    """Audit error rates and probability quality within observed subgroups."""

    y_array = np.asarray(y_true, dtype=int)
    probability_array = np.asarray(probability, dtype=float)
    rows: list[dict[str, Any]] = []
    for group, indices in frame.groupby(group_column, observed=True).groups.items():
        positions = frame.index.get_indexer(indices)
        group_y = y_array[positions]
        group_probability = probability_array[positions]
        if len(group_y) < minimum_group_size or len(np.unique(group_y)) < 2:
            continue
        rows.append(
            _compute_group_error_row(
                group_y,
                group_probability,
                threshold,
                {"group_feature": group_column, "group": group},
            )
        )
    return pd.DataFrame(rows).sort_values("sensitivity_recall")


def two_way_subgroup_metrics(
    frame: pd.DataFrame,
    y_true: Sequence[int],
    probability: Sequence[float],
    feature_a: str,
    feature_b: str,
    threshold: float,
    minimum_group_size: int = 20,
) -> pd.DataFrame:
    """Audit error rates across two-way feature intersections."""

    y_array = np.asarray(y_true, dtype=int)
    probability_array = np.asarray(probability, dtype=float)
    rows: list[dict[str, Any]] = []
    for (val_a, val_b), indices in frame.groupby([feature_a, feature_b], observed=True).groups.items():
        positions = frame.index.get_indexer(indices)
        group_y = y_array[positions]
        group_probability = probability_array[positions]
        if len(group_y) < minimum_group_size or len(np.unique(group_y)) < 2:
            continue
        rows.append(
            _compute_group_error_row(
                group_y,
                group_probability,
                threshold,
                {feature_a: val_a, feature_b: val_b},
            )
        )
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values("sensitivity_recall")


def error_outcome_profile(
    frame: pd.DataFrame,
    y_true: Sequence[int],
    probability: Sequence[float],
    threshold: float,
    numeric_features: Sequence[str],
    categorical_features: Sequence[str],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compare feature distributions across TP, FP, FN, and TN buckets."""

    y_array = np.asarray(y_true, dtype=int)
    prob_array = np.asarray(probability, dtype=float)
    pred_array = (prob_array >= threshold).astype(int)
    buckets = np.select(
        [
            (y_array == 1) & (pred_array == 1),
            (y_array == 0) & (pred_array == 1),
            (y_array == 1) & (pred_array == 0),
            (y_array == 0) & (pred_array == 0),
        ],
        ["TP", "FP", "FN", "TN"],
        default="Unknown",
    )
    work = frame.copy()
    work["error_bucket"] = pd.Categorical(buckets, categories=["TP", "FN", "FP", "TN"], ordered=True)
    work["predicted_probability"] = prob_array

    num_cols = list(numeric_features) + ["predicted_probability"]
    numeric_profile = (
        work.groupby("error_bucket", observed=True)[num_cols]
        .agg(["count", "mean", "median"])
        .round(3)
    )

    cat_rows: list[dict[str, Any]] = []
    for col in categorical_features:
        ct = pd.crosstab(work["error_bucket"], work[col], normalize="index").mul(100)
        for category in ct.columns:
            row = {"feature": col, "category": str(category)}
            for bucket in ["TP", "FN", "FP", "TN"]:
                row[f"{bucket}_pct"] = float(ct.loc[bucket, category]) if bucket in ct.index else np.nan
            cat_rows.append(row)
    categorical_profile = pd.DataFrame(cat_rows).round(1)
    return numeric_profile, categorical_profile


def permutation_importance_summary(
    estimator: BaseEstimator,
    X: pd.DataFrame,
    y: Sequence[int],
    n_repeats: int = 20,
    random_state: int = RANDOM_STATE,
    n_jobs: int = -1,
) -> pd.DataFrame:
    """Compute feature-level permutation importance for PR-AUC and ROC-AUC."""

    result = permutation_importance(
        estimator,
        X,
        y,
        scoring={"average_precision": "average_precision", "roc_auc": "roc_auc"},
        n_repeats=n_repeats,
        random_state=random_state,
        n_jobs=n_jobs,
    )
    rows = []
    for index, feature in enumerate(X.columns):
        rows.append(
            {
                "feature": feature,
                "ap_importance_mean": float(result["average_precision"].importances_mean[index]),
                "ap_importance_std": float(result["average_precision"].importances_std[index]),
                "roc_auc_importance_mean": float(result["roc_auc"].importances_mean[index]),
                "roc_auc_importance_std": float(result["roc_auc"].importances_std[index]),
            }
        )
    return pd.DataFrame(rows).sort_values("ap_importance_mean", ascending=False)


def _map_transformed_to_source(transformed_name: str, source_features: Sequence[str]) -> str:
    """Map a ColumnTransformer output column name back to its source feature."""

    clean = transformed_name.split("__", 1)[-1]
    for feature in sorted(source_features, key=len, reverse=True):
        if clean == feature or clean.startswith(f"{feature}_"):
            return feature
    return clean


def rf_tree_shap_feature_summary(
    fitted_pipeline: Pipeline,
    X: pd.DataFrame,
    sample_size: int = 1000,
    random_state: int = RANDOM_STATE,
) -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray, pd.DataFrame]:
    """Compute TreeSHAP values for a fitted pipeline and aggregate by source feature."""

    import shap

    if len(X) > sample_size:
        X_sample = X.sample(n=sample_size, random_state=random_state)
    else:
        X_sample = X.copy()

    engineered = fitted_pipeline.named_steps["feature_engineering"].transform(X_sample)
    preprocessor = fitted_pipeline.named_steps["preprocessing"]
    X_transformed = preprocessor.transform(engineered)
    encoded_names = list(preprocessor.get_feature_names_out())
    transformed_frame = pd.DataFrame(X_transformed, columns=encoded_names, index=X_sample.index)

    explainer = shap.TreeExplainer(fitted_pipeline.named_steps["model"])
    raw_shap = explainer.shap_values(X_transformed)
    if isinstance(raw_shap, list):
        shap_positive = np.asarray(raw_shap[1], dtype=float)
    else:
        shap_array = np.asarray(raw_shap, dtype=float)
        shap_positive = shap_array[:, :, 1] if shap_array.ndim == 3 else shap_array

    encoded_summary = pd.DataFrame(
        {
            "encoded_feature": encoded_names,
            "source_feature": [_map_transformed_to_source(name, X.columns) for name in encoded_names],
            "mean_abs_shap": np.abs(shap_positive).mean(axis=0),
            "mean_signed_shap": shap_positive.mean(axis=0),
        }
    ).sort_values("mean_abs_shap", ascending=False)

    grouped = pd.DataFrame(index=X_sample.index)
    for feature in X.columns:
        cols = [name for name in encoded_names if _map_transformed_to_source(name, X.columns) == feature]
        positions = [encoded_names.index(col) for col in cols]
        grouped[feature] = shap_positive[:, positions].sum(axis=1)

    source_summary = pd.DataFrame(
        {
            "feature": grouped.columns,
            "mean_abs_shap": np.abs(grouped.to_numpy()).mean(axis=0),
            "std_shap": grouped.to_numpy().std(axis=0),
        }
    ).sort_values("mean_abs_shap", ascending=False)

    return source_summary, encoded_summary, shap_positive, transformed_frame


def build_mixed_clustering_matrix(
    X: pd.DataFrame,
    numeric_features: Sequence[str],
    categorical_features: Sequence[str],
    log_cost: bool = True,
) -> tuple[np.ndarray, list[str]]:
    """Build a variance-balanced matrix for mixed numeric and categorical clustering.

    Numeric features are standardized (with optional log1p for Cost_without_study).
    Each categorical block is one-hot encoded and scaled by 1 / sqrt(k_j) so
    multi-category features do not dominate Euclidean distances over numeric fields.
    """

    num_frame = X.loc[:, list(numeric_features)].astype(float).copy()
    if log_cost and "Cost_without_study" in num_frame.columns:
        if (num_frame["Cost_without_study"] < 0).any():
            raise ValueError("Cost_without_study must be nonnegative for log1p.")
        num_frame["Cost_without_study"] = np.log1p(num_frame["Cost_without_study"])

    scaler = StandardScaler()
    num_scaled = scaler.fit_transform(num_frame)
    feature_names = [
        f"log1p_{col}" if (log_cost and col == "Cost_without_study") else col
        for col in numeric_features
    ]

    blocks = [num_scaled]
    for col in categorical_features:
        encoder = OneHotEncoder(sparse_output=False, handle_unknown="ignore")
        encoded = encoder.fit_transform(X[[col]].astype(str))
        n_levels = max(1, encoded.shape[1])
        blocks.append(encoded / np.sqrt(n_levels))
        feature_names.extend([f"{col}={cat}" for cat in encoder.categories_[0]])

    return np.hstack(blocks), feature_names


def evaluate_kmeans_range(
    matrix: np.ndarray,
    k_values: Sequence[int] = range(2, 9),
    n_bootstrap: int = 10,
    subsample_fraction: float = 0.8,
    random_state: int = RANDOM_STATE,
) -> pd.DataFrame:
    """Evaluate KMeans cluster counts by silhouette, CH index, and subsample ARI."""

    rng = np.random.default_rng(random_state)
    n_rows = matrix.shape[0]
    sample_n = max(10, int(round(n_rows * subsample_fraction)))
    rows: list[dict[str, Any]] = []

    for k in k_values:
        full_model = KMeans(n_clusters=k, n_init=20, random_state=random_state)
        full_labels = full_model.fit_predict(matrix)
        ari_scores = []
        for boot in range(n_bootstrap):
            idx = rng.choice(n_rows, size=sample_n, replace=False)
            sub_model = KMeans(n_clusters=k, n_init=10, random_state=random_state + boot + 1)
            sub_labels = sub_model.fit_predict(matrix[idx])
            ari_scores.append(adjusted_rand_score(full_labels[idx], sub_labels))

        rows.append(
            {
                "k": int(k),
                "inertia": float(full_model.inertia_),
                "silhouette_score": float(silhouette_score(matrix, full_labels)),
                "calinski_harabasz": float(calinski_harabasz_score(matrix, full_labels)),
                "subsample_ari_mean": float(np.mean(ari_scores)),
                "subsample_ari_std": float(np.std(ari_scores, ddof=1)),
            }
        )
    return pd.DataFrame(rows)


def summarize_clusters_with_outcomes(
    frame: pd.DataFrame,
    labels: Sequence[int],
    y_true: Sequence[int],
    probability: Sequence[float],
    threshold: float,
    numeric_features: Sequence[str],
    categorical_features: Sequence[str],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Overlay observed outcomes and OOF predictions onto unsupervised clusters."""

    work = frame.copy()
    work["cluster"] = np.asarray(labels, dtype=int)
    work["y_true"] = np.asarray(y_true, dtype=int)
    work["oof_probability"] = np.asarray(probability, dtype=float)
    work["predicted"] = (work["oof_probability"] >= threshold).astype(int)

    outcome_rows: list[dict[str, Any]] = []
    for cluster_id, group in work.groupby("cluster", observed=True):
        n = len(group)
        yes_n = int(group["y_true"].sum())
        low, high = proportion_confint(yes_n, n, method="wilson")
        row: dict[str, Any] = {
            "cluster": int(cluster_id),
            "n": n,
            "share_percent": 100.0 * n / len(work),
            "yes_count": yes_n,
            "yes_rate_percent": 100.0 * yes_n / n,
            "wilson_95_percent": f"{100 * low:.1f}-{100 * high:.1f}",
            "mean_oof_probability_percent": 100.0 * group["oof_probability"].mean(),
            "sensitivity_at_threshold": recall_score(group["y_true"], group["predicted"], zero_division=0),
            "specificity_at_threshold": recall_score(group["y_true"], group["predicted"], pos_label=0, zero_division=0),
        }
        outcome_rows.append(row)
    outcome_summary = pd.DataFrame(outcome_rows).sort_values("yes_rate_percent", ascending=False)

    numeric_profile = (
        work.groupby("cluster", observed=True)[list(numeric_features)]
        .agg(["median", "mean"])
        .round(2)
    )

    cat_rows: list[dict[str, Any]] = []
    for col in categorical_features:
        ct = pd.crosstab(work["cluster"], work[col], normalize="index").mul(100)
        for category in ct.columns:
            entry: dict[str, Any] = {"feature": col, "category": str(category)}
            for cluster_id in sorted(work["cluster"].unique()):
                entry[f"cluster_{cluster_id}_pct"] = float(ct.loc[cluster_id, category]) if cluster_id in ct.index else 0.0
            cat_rows.append(entry)
    categorical_profile = pd.DataFrame(cat_rows).round(1)

    return outcome_summary, numeric_profile, categorical_profile


def compute_gower_distance_matrix(
    X: pd.DataFrame,
    numeric_features: Sequence[str],
    categorical_features: Sequence[str],
    log_cost: bool = True,
) -> np.ndarray:
    """Compute pairwise Gower dissimilarities in [0, 1] for mixed features."""

    n_rows = len(X)
    total_cols = len(numeric_features) + len(categorical_features)
    if total_cols == 0:
        raise ValueError("At least one feature is required for Gower distance.")

    dist_sum = np.zeros((n_rows, n_rows), dtype=np.float32)
    for col in numeric_features:
        vals = X[col].to_numpy(dtype=np.float32)
        if log_cost and col == "Cost_without_study":
            if (vals < 0).any():
                raise ValueError("Cost_without_study must be nonnegative for log1p.")
            vals = np.log1p(vals)
        span = float(vals.max() - vals.min())
        if span > 0.0:
            dist_sum += np.abs(vals[:, None] - vals[None, :]) / span

    for col in categorical_features:
        codes = pd.Categorical(X[col].astype(str)).codes
        dist_sum += (codes[:, None] != codes[None, :]).astype(np.float32)

    return dist_sum / float(total_cols)


def _score_clustering_labels(
    method: str,
    family: str,
    space: str,
    labels: np.ndarray,
    kmeans_labels: np.ndarray,
    matrix: np.ndarray,
    y_true: np.ndarray,
    metric_matrix: np.ndarray,
    precomputed: bool = False,
) -> dict[str, Any]:
    """Evaluate one clustering assignment across geometry, agreement, and outcome spread."""

    label_arr = np.asarray(labels, dtype=int)
    valid_mask = label_arr != -1
    valid_labels = label_arr[valid_mask]
    unique_clusters = sorted(int(c) for c in np.unique(valid_labels))
    cluster_sizes = [int((valid_labels == cid).sum()) for cid in unique_clusters]
    noise_pct = 100.0 * float((~valid_mask).sum()) / float(len(label_arr))

    if len(unique_clusters) >= 2 and int(valid_mask.sum()) >= 10:
        sub_metric = (
            metric_matrix[np.ix_(valid_mask, valid_mask)] if precomputed else metric_matrix[valid_mask]
        )
        sil = float(
            silhouette_score(
                sub_metric,
                valid_labels,
                metric="precomputed" if precomputed else "euclidean",
            )
        )
        ch = float(calinski_harabasz_score(matrix[valid_mask], valid_labels))
        db = float(davies_bouldin_score(matrix[valid_mask], valid_labels))
    else:
        sil, ch, db = np.nan, np.nan, np.nan

    ari = (
        float(adjusted_rand_score(kmeans_labels[valid_mask], valid_labels))
        if int(valid_mask.sum()) > 0
        else np.nan
    )
    if len(unique_clusters) >= 2:
        rates = [
            100.0 * float(y_true[valid_mask][valid_labels == cid].mean())
            for cid in unique_clusters
        ]
        rate_range_pp = float(max(rates) - min(rates))
    else:
        rate_range_pp = 0.0

    return {
        "method": method,
        "family": family,
        "space": space,
        "n_clusters": len(unique_clusters),
        "noise_percent": round(noise_pct, 1),
        "min_cluster_size": min(cluster_sizes) if cluster_sizes else 0,
        "max_cluster_size": max(cluster_sizes) if cluster_sizes else 0,
        "silhouette_score": round(sil, 4) if not np.isnan(sil) else np.nan,
        "calinski_harabasz": round(ch, 1) if not np.isnan(ch) else np.nan,
        "davies_bouldin": round(db, 4) if not np.isnan(db) else np.nan,
        "ari_vs_kmeans": round(ari, 4) if not np.isnan(ari) else np.nan,
        "yes_rate_range_pp": round(rate_range_pp, 1),
    }


def evaluate_clustering_methods(
    X: pd.DataFrame,
    matrix: np.ndarray,
    y_true: Sequence[int],
    k: int = 3,
    numeric_features: Sequence[str] = ("Age", "Current_semester", "CGPA", "Cost_without_study"),
    categorical_features: Sequence[str] = (
        "Gender",
        "Family_background",
        "Relationship_status",
        "Marital_status",
        "Living_style",
        "friend_circle",
    ),
    random_state: int = RANDOM_STATE,
) -> pd.DataFrame:
    """Compare diverse clustering families (centroid, distribution, hierarchical, graph, density)."""

    y_arr = np.asarray(y_true, dtype=int)
    n_rows = len(X)
    gower = compute_gower_distance_matrix(X, numeric_features, categorical_features, log_cost=True)

    kmeans_labels = KMeans(n_clusters=k, n_init=30, random_state=random_state).fit_predict(matrix)
    n_neighbors = min(15, max(5, n_rows - 1))
    hdb_min_size = min(150, max(5, n_rows // 10))
    hdb_min_samples = min(15, max(3, hdb_min_size // 3))
    dbs_min_samples = min(15, max(3, n_rows // 20))

    specs: list[tuple[str, str, str, np.ndarray, np.ndarray, bool]] = [
        (
            f"KMeans (k={k})",
            "Centroid-based",
            "Mixed Euclidean",
            kmeans_labels,
            matrix,
            False,
        ),
        (
            f"GMM spherical (k={k})",
            "Distribution-based (soft)",
            "Mixed Euclidean",
            GaussianMixture(n_components=k, covariance_type="spherical", n_init=5, random_state=random_state).fit_predict(matrix),
            matrix,
            False,
        ),
        (
            f"GMM tied (k={k})",
            "Distribution-based (soft)",
            "Mixed Euclidean",
            GaussianMixture(n_components=k, covariance_type="tied", n_init=5, random_state=random_state).fit_predict(matrix),
            matrix,
            False,
        ),
        (
            f"Agglomerative Ward (k={k})",
            "Hierarchical",
            "Mixed Euclidean",
            AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(matrix),
            matrix,
            False,
        ),
        (
            f"Agglomerative Gower Avg (k={k})",
            "Hierarchical (mixed metric)",
            "Gower distance",
            AgglomerativeClustering(n_clusters=k, metric="precomputed", linkage="average").fit_predict(gower),
            gower,
            True,
        ),
        (
            f"BIRCH (k={k})",
            "Hierarchical",
            "Mixed Euclidean",
            Birch(n_clusters=k, threshold=1.2).fit_predict(matrix),
            matrix,
            False,
        ),
        (
            f"Spectral kNN={n_neighbors} (k={k})",
            "Graph-based",
            "Mixed Euclidean",
            SpectralClustering(
                n_clusters=k, affinity="nearest_neighbors", n_neighbors=n_neighbors, random_state=random_state
            ).fit_predict(matrix),
            matrix,
            False,
        ),
        (
            f"HDBSCAN (min_size={hdb_min_size})",
            "Density-based",
            "Mixed Euclidean",
            HDBSCAN(min_cluster_size=hdb_min_size, min_samples=hdb_min_samples).fit_predict(matrix),
            matrix,
            False,
        ),
        (
            "DBSCAN (eps=1.5)",
            "Density-based",
            "Mixed Euclidean",
            DBSCAN(eps=1.5, min_samples=dbs_min_samples).fit_predict(matrix),
            matrix,
            False,
        ),
    ]

    rows = [
        _score_clustering_labels(
            name, family, space, labels, kmeans_labels, matrix, y_arr, metric_mat, precomputed=is_precomputed
        )
        for name, family, space, labels, metric_mat, is_precomputed in specs
    ]
    return pd.DataFrame(rows)


def plot_probability_diagnostics(
    y_true: Sequence[int],
    probability: Sequence[float],
    threshold: float,
    title: str,
) -> None:
    """Plot confusion matrix, PR curve, ROC curve, and calibration curve."""

    y_array = np.asarray(y_true, dtype=int)
    probability_array = np.asarray(probability, dtype=float)
    prediction = (probability_array >= threshold).astype(int)
    matrix = confusion_matrix(y_array, prediction, labels=[0, 1])
    precision, recall, _ = precision_recall_curve(y_array, probability_array)
    false_positive_rate, true_positive_rate, _ = roc_curve(y_array, probability_array)
    calibration = calibration_bins(y_array, probability_array, title)

    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    axes[0, 0].imshow(matrix, cmap="Blues")
    for row in range(2):
        for column in range(2):
            axes[0, 0].text(column, row, matrix[row, column], ha="center", va="center")
    axes[0, 0].set(
        xticks=[0, 1], yticks=[0, 1], xticklabels=["Pred No", "Pred Yes"],
        yticklabels=["True No", "True Yes"], title=f"Confusion matrix @ {threshold:.2f}",
    )
    axes[0, 1].plot(recall, precision)
    axes[0, 1].set(xlabel="Recall", ylabel="Precision", title="Precision-recall curve", xlim=(0, 1), ylim=(0, 1))
    axes[1, 0].plot(false_positive_rate, true_positive_rate)
    axes[1, 0].plot([0, 1], [0, 1], linestyle="--", color="black")
    axes[1, 0].set(xlabel="False-positive rate", ylabel="True-positive rate", title="ROC curve", xlim=(0, 1), ylim=(0, 1))
    axes[1, 1].plot([0, 1], [0, 1], linestyle="--", color="black")
    axes[1, 1].plot(calibration["mean_predicted_probability"], calibration["observed_rate"], marker="o")
    axes[1, 1].set(xlabel="Predicted probability", ylabel="Observed rate", title="Calibration curve", xlim=(0, 1), ylim=(0, 1))
    fig.suptitle(title)
    plt.tight_layout()


def save_frozen_training_artifacts(
    project_root: Path,
    fitted_pipeline: BaseEstimator,
    oof_probability: Sequence[float],
    selected_threshold: float,
    source_sha256: str,
) -> tuple[Path, Path]:
    """Persist training-only frozen model & OOF probabilities for notebooks 04–05."""

    import joblib

    models_dir = project_root / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    processed_dir = project_root / "data/processed"
    processed_dir.mkdir(parents=True, exist_ok=True)
    model_path = models_dir / "frozen_rf_pipeline.joblib"
    oof_path = processed_dir / "frozen_oof_predictions.npz"
    joblib.dump(fitted_pipeline, model_path)
    np.savez(
        oof_path,
        oof_probability=np.asarray(oof_probability, dtype=float),
        selected_threshold=np.asarray([float(selected_threshold)], dtype=float),
        source_sha256=np.asarray([source_sha256]),
    )
    return model_path, oof_path


def load_frozen_training_artifacts(
    project_root: Path,
    expected_source_sha256: str | None = None,
) -> tuple[BaseEstimator, np.ndarray, float]:
    """Load training-only frozen model & OOF probabilities saved by notebook 03."""

    import joblib

    models_dir = project_root / "models"
    processed_dir = project_root / "data/processed"
    model_path = models_dir / "frozen_rf_pipeline.joblib"
    oof_path = processed_dir / "frozen_oof_predictions.npz"
    if not model_path.exists() or not oof_path.exists():
        raise FileNotFoundError(
            "Run notebook 03 (03_model_tuning_and_evaluation.ipynb) before notebooks 04–05."
        )
    bundle = np.load(oof_path, allow_pickle=False)
    stored_sha = str(bundle["source_sha256"][0])
    if expected_source_sha256 and stored_sha != expected_source_sha256:
        raise ValueError(
            f"Frozen OOF checksum mismatch: {stored_sha} != {expected_source_sha256}"
        )
    fitted_pipeline = joblib.load(model_path)
    oof_probability = np.asarray(bundle["oof_probability"], dtype=float)
    selected_threshold = float(bundle["selected_threshold"][0])
    return fitted_pipeline, oof_probability, selected_threshold


def update_observatory_export(
    project_root: Path,
    section_updates: Mapping[str, Any],
    generated_from: str | None = None,
) -> Path:
    """Merge approved aggregate sections into app/backend/data/model_observatory.json."""

    out_path = project_root / "app/backend/data/model_observatory.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = {}
    if out_path.exists():
        payload = json.loads(out_path.read_text(encoding="utf-8"))
    for key, value in section_updates.items():
        if key == "clustering" and isinstance(value, Mapping) and isinstance(payload.get("clustering"), Mapping):
            merged = dict(payload["clustering"])
            merged.update(value)
            payload["clustering"] = merged
        else:
            payload[key] = value
    if generated_from is not None:
        payload["generated_from"] = generated_from
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out_path


RISK_BAND_LOWER_CUTOFF = 0.20
RISK_BAND_ELEVATED_CUTOFF = 0.35


def classify_risk_band(probability: float) -> dict[str, str]:
    """Map a continuous probability into a 3-zone screening band with gray-zone nuance."""

    prob = float(probability)
    if prob < RISK_BAND_LOWER_CUTOFF:
        return {
            "band_key": "lower",
            "band_label": "Lower Relative Risk (< 20%)",
            "guidance": (
                "Skor probabilitas berada di bawah rata-rata survei (26.9%). "
                "Meski risiko relatif lebih rendah, tetap perhatikan bahwa kuesioner ini "
                "tidak mengukur kondisi psikologis secara langsung."
            ),
        }
    if prob < RISK_BAND_ELEVATED_CUTOFF:
        return {
            "band_key": "gray_zone",
            "band_label": "Moderate / Gray Zone (20% - 35%)",
            "guidance": (
                "Berada di zona abu-abu (sekitar baseline survei 26.9%), di mana profil "
                "sosio-demografis sering tumpang tindih antara kasus Yes dan No. "
                "Tidak disimpulkan aman maupun berisiko tinggi; disarankan dialog atau "
                "asesmen lanjutan tervalidasi seperti PHQ-9."
            ),
        }
    return {
        "band_key": "elevated",
        "band_label": "Elevated Context Risk (>= 35%)",
        "guidance": (
            "Kombinasi konteks sosial dan akademik berada pada kelompok prevalensi "
            "survei yang lebih tinggi. Disarankan penjangkauan proaktif dan skrining "
            "konseling profesional tervalidasi (bukan diagnosis otomatis)."
        ),
    }


def summarize_probability_bands(
    y_true: Sequence[int],
    probability: Sequence[float],
    lower_cutoff: float = RISK_BAND_LOWER_CUTOFF,
    elevated_cutoff: float = RISK_BAND_ELEVATED_CUTOFF,
) -> pd.DataFrame:
    """Summarize observed prevalence and calibration across the 3 screening risk bands."""

    y_arr = np.asarray(y_true, dtype=int)
    p_arr = np.asarray(probability, dtype=float)
    bands = [
        ("lower", f"Lower Relative Risk (< {int(round(lower_cutoff * 100))}%)", p_arr < lower_cutoff),
        (
            "gray_zone",
            f"Moderate / Gray Zone ({int(round(lower_cutoff * 100))}% - {int(round(elevated_cutoff * 100))}%)",
            (p_arr >= lower_cutoff) & (p_arr < elevated_cutoff),
        ),
        ("elevated", f"Elevated Context Risk (>= {int(round(elevated_cutoff * 100))}%)", p_arr >= elevated_cutoff),
    ]
    rows: list[dict[str, Any]] = []
    for key, label, mask in bands:
        n = int(mask.sum())
        yes_n = int(y_arr[mask].sum()) if n > 0 else 0
        obs_rate = 100.0 * yes_n / n if n > 0 else 0.0
        mean_pred = 100.0 * float(p_arr[mask].mean()) if n > 0 else 0.0
        rows.append(
            {
                "band_key": key,
                "risk_band": label,
                "n": n,
                "share_percent": round(100.0 * n / max(1, len(y_arr)), 1),
                "yes_count": yes_n,
                "observed_yes_percent": round(obs_rate, 1),
                "mean_predicted_percent": round(mean_pred, 1),
            }
        )
    return pd.DataFrame(rows)
