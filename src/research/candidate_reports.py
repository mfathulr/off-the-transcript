from __future__ import annotations

import hashlib
import importlib.metadata
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import learning_curve

from src.research.integrity import environment_versions, file_hash
from src.research.config import digest
from src.research.metrics import bootstrap_interval, paired_fold_difference, reliability_table
from .candidates import load_frozen_plan, make_estimator, validate_evaluation


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def summarize(config: dict, registry: dict, folds: list[dict]) -> tuple[pd.DataFrame, dict]:
    validate_evaluation(config, registry, folds)
    rows = []
    candidate_order = list(config["candidates"])
    for family in candidate_order:
        candidate_folds = [next(c for c in fold["candidates"] if c["family"] == family) for fold in folds]
        all_predictions = sorted((p for c in candidate_folds for p in c["predictions"]), key=lambda p: p["row_id"])
        y = np.asarray([p["y"] for p in all_predictions])
        p = np.asarray([p["probability"] for p in all_predictions])
        rows.append({"family": family, "stage": config["candidates"][family]["stage"],
                     "selection_eligible": family != "historical_rf_reference", "n_outer_folds": len(candidate_folds),
                     "n_oof": len(y), "positive_prevalence": float(y.mean()),
                     "ap_mean": float(np.mean([c["metrics"]["average_precision"] for c in candidate_folds])),
                     "ap_sd": float(np.std([c["metrics"]["average_precision"] for c in candidate_folds], ddof=1)),
                     "ap_pooled": float(average_precision_score(y, p)),
                     "ap_gain_over_prevalence": float(average_precision_score(y, p) - y.mean()),
                     "roc_auc_mean": float(np.mean([c["metrics"]["roc_auc"] for c in candidate_folds])),
                     "brier_mean": float(np.mean([c["metrics"]["brier_score"] for c in candidate_folds])),
                     "brier_skill_mean": float(np.mean([c["metrics"]["brier_skill_score"] for c in candidate_folds])),
                     "log_loss_mean": float(np.mean([c["metrics"]["log_loss"] for c in candidate_folds])),
                     "calibration_intercept_mean": _safe_mean([c["metrics"]["calibration_intercept"] for c in candidate_folds]),
                     "calibration_slope_mean": _safe_mean([c["metrics"]["calibration_slope"] for c in candidate_folds]),
                     "train_ap_mean": float(np.mean([c["train_metrics"]["average_precision"] for c in candidate_folds])),
                     "ap_gap_mean": float(np.mean([c["train_metrics"]["average_precision"] - c["metrics"]["average_precision"] for c in candidate_folds])),
                     "train_roc_auc_mean": float(np.mean([c["train_metrics"]["roc_auc"] for c in candidate_folds])),
                     "roc_auc_gap_mean": float(np.mean([c["train_metrics"]["roc_auc"] - c["metrics"]["roc_auc"] for c in candidate_folds])),
                     "fit_seconds_mean": float(np.mean([c["fit_seconds"] for c in candidate_folds])),
                     "predict_seconds_mean": float(np.mean([c["predict_seconds"] for c in candidate_folds])),
                     "complexity": candidate_folds[0]["complexity"]})
    table = pd.DataFrame(rows)
    selected = [fold["complete_selection"] for fold in folds]
    complete_predictions = sorted((p for fold in folds for p in next(c for c in fold["candidates"] if c["family"] == fold["complete_selection"]["family"])["predictions"]),
                                  key=lambda p: p["row_id"])
    y = np.asarray([p["y"] for p in complete_predictions])
    p = np.asarray([p["probability"] for p in complete_predictions])
    reference = [next(c for c in fold["candidates"] if c["family"] == "logistic") for fold in folds]
    paired = {}
    for family in candidate_order:
        candidate_folds = [next(c for c in fold["candidates"] if c["family"] == family) for fold in folds]
        paired[family] = paired_fold_difference(
            [{"fold_identity": c["fold_identity"], "ap": c["metrics"]["average_precision"]} for c in candidate_folds],
            [{"fold_identity": c["fold_identity"], "ap": c["metrics"]["average_precision"]} for c in reference],
            "ap", config["cv"]["outer"])
    report = {"complete_procedure": {"ap_fold_mean": float(np.mean([f["complete_procedure_metrics"]["average_precision"] for f in folds])),
                                     "ap_fold_sd": float(np.std([f["complete_procedure_metrics"]["average_precision"] for f in folds], ddof=1)),
                                     "ap_pooled": float(average_precision_score(y, p)), "roc_auc_pooled": float(roc_auc_score(y, p)),
                                     "brier_pooled": float(brier_score_loss(y, p)), "prevalence": float(y.mean()),
                                     "ap_bootstrap": bootstrap_interval(y, p, "average_precision", seed=config["seeds"]["bootstrap"], draws=300),
                                     "brier_bootstrap": bootstrap_interval(y, p, "brier_score", seed=config["seeds"]["bootstrap"], draws=300),
                                     "reliability": reliability_table(y, p, bins=10)},
              "selected_by_outer_fold": [{"fold_identity": fold["fold_identity"], "family": row["family"],
                                          "parameters": row["parameters"], "inner_ap": row["inner_ap"],
                                          "inner_brier": row["inner_brier"]}
                                         for fold, row in zip(folds, selected)],
              "paired_ap_vs_logistic": paired,
              "failures": [failure for fold in folds for failure in fold["failures"]],
              "comparison_limitations": ["Five correlated outer fits give imprecise paired intervals.",
                                         "Observation bootstrap conditions on fitted outer predictions and does not include model selection uncertainty.",
                                         "Candidate-specific outer scores are exploratory; the complete selection procedure has its own outer evaluation."]}
    return table, report


def _safe_mean(values: list[float | None]) -> float | None:
    valid = [v for v in values if v is not None]
    return float(np.mean(valid)) if valid else None


def representative_learning_curves(config: dict, X: pd.DataFrame, y: np.ndarray, registry: dict) -> list[dict]:
    cv = [(np.asarray(fold["train"]), np.asarray(fold["validation"])) for fold in registry["outer"]]
    representatives = [("logistic_C1", "logistic", {"C": 1.0}),
                       ("rf_depth6_leaf10", "rf_regularized", config["candidates"]["rf_regularized"]["configurations"][1])]
    rows = []
    for label, family, parameters in representatives:
        estimator = make_estimator(family, parameters, config["seeds"]["estimator"])
        sizes, train_scores, validation_scores = learning_curve(
            estimator, X, y, cv=cv, train_sizes=[0.3, 0.6, 1.0], scoring="average_precision",
            shuffle=True, random_state=config["seeds"]["inner"], n_jobs=1, error_score="raise")
        for size, train, validation in zip(sizes, train_scores, validation_scores):
            rows.append({"representative": label, "train_n": int(size),
                         "train_ap_mean": float(np.mean(train)), "validation_ap_mean": float(np.mean(validation)),
                         "validation_ap_sd": float(np.std(validation, ddof=1))})
    return rows


def create_figures(directory: Path, config: dict, table: pd.DataFrame, folds: list[dict], learning: list[dict]) -> list[str]:
    plt.rcParams.update({"font.size": 9, "figure.dpi": 120})
    names = []
    ordered = table.sort_values("ap_mean")
    labels = ["historical RF (prior selected)" if name == "historical_rf_reference" else name
              for name in ordered.family]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(labels, ordered.ap_mean, xerr=ordered.ap_sd, color="#214E44")
    ax.axvline(table.positive_prevalence.iloc[0], color="#C78B83", linestyle="--", label="Development prevalence")
    ax.set(xlim=(0, max(0.6, ordered.ap_mean.max() + 0.08)), xlabel="Mean outer-fold average precision; whiskers = fold SD", title="Candidate-specific AP, 5 outer folds (n=3,571)")
    ax.legend(); fig.tight_layout(); names.append(_save(fig, directory, "candidate_ap.png"))
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(labels, ordered.ap_gap_mean, color="#85A99C")
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set(xlabel="Mean train AP minus outer-validation AP", title="Generalization gap, 5 outer folds (n=3,571)")
    fig.tight_layout(); names.append(_save(fig, directory, "ap_gap.png"))
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(labels, ordered.brier_mean, color="#D8B574")
    ax.set(xlim=(0, max(0.25, ordered.brier_mean.max() + 0.02)), xlabel="Mean outer-fold Brier score (lower is better)",
           title="Native probability quality, 5 outer folds (n=3,571)")
    fig.tight_layout(); names.append(_save(fig, directory, "brier.png"))
    rf = []
    for index, parameters in enumerate(config["candidates"]["rf_regularized"]["configurations"]):
        records = [r for fold in folds for r in fold["inner_results"] if r["family"] == "rf_regularized" and r["config_index"] == index]
        rf.append({"label": f"d{parameters['max_depth']} / leaf {parameters['min_samples_leaf']}",
                   "ap": float(np.mean([r["inner_ap"] for r in records])),
                   "gap": float(np.mean([r["inner_train_ap"] - r["inner_ap"] for r in records]))})
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.scatter([r["gap"] for r in rf], [r["ap"] for r in rf], color="#214E44")
    offsets = [(4, -10), (4, 5), (4, 5), (4, 5), (4, 5), (4, 5), (4, 12)]
    for r, offset in zip(rf, offsets):
        ax.annotate(r["label"], (r["gap"], r["ap"]), xytext=offset, textcoords="offset points", fontsize=8)
    ax.set(xlabel="Mean inner train-validation AP gap", ylabel="Mean inner validation AP",
           title="Prespecified RF complexity trade-off, outer-training folds only")
    fig.tight_layout(); names.append(_save(fig, directory, "rf_tradeoff.png"))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for label in dict.fromkeys(r["representative"] for r in learning):
        selected = [r for r in learning if r["representative"] == label]
        ax.plot([r["train_n"] for r in selected], [r["validation_ap_mean"] for r in selected], marker="o", label=f"{label} validation")
        ax.plot([r["train_n"] for r in selected], [r["train_ap_mean"] for r in selected], linestyle="--", label=f"{label} training")
    ax.set(xlabel="Training rows per outer fit", ylabel="Average precision", ylim=(0, 1),
           title="Representative learning curves, 5 fixed outer folds")
    ax.legend(fontsize=8); fig.tight_layout(); names.append(_save(fig, directory, "learning_curves.png"))
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(labels, ordered.fit_seconds_mean, color="#C78B83")
    ax.set(xlabel="Mean outer-fold fit seconds (hardware dependent)", title="Runtime, 5 outer folds (n=3,571)")
    fig.tight_layout(); names.append(_save(fig, directory, "fit_runtime.png"))
    return names


def _save(fig, directory: Path, name: str) -> str:
    fig.savefig(directory / name, dpi=160)
    plt.close(fig)
    return name


def save_manifest(root: Path, directory: Path, config: dict, lock: dict, registry: dict,
                  files: list[str]) -> dict:
    source = Path(__file__).parent
    manifest = {"run_id": config["experiment_id"], "experiment_version": config["experiment_version"],
                "config_sha256": lock["config_sha256"], "development_sha256": config["development_sha256"],
                "split_registry_identity": registry["identity"],
                "software_versions": {**environment_versions(), "interpret-core": importlib.metadata.version("interpret-core")},
                "framework_source_hashes": {p.name: file_hash(p) for p in sorted(source.glob("*.py"))},
                "files": {name: file_hash(directory / name) for name in files},
                "historical_holdout_used": False, "live_model_artifact_created": False}
    _write_json(directory / "manifest.json", manifest)
    validate_manifest(root, directory)
    return manifest


def validate_manifest(root: Path, directory: Path) -> dict:
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    config, lock, _, _, registry = load_frozen_plan(root)
    if manifest["config_sha256"] != lock["config_sha256"] or manifest["split_registry_identity"] != registry["identity"]:
        raise ValueError("Phase 02 configuration or split mismatch")
    if manifest["software_versions"] != {**environment_versions(), "interpret-core": importlib.metadata.version("interpret-core")}:
        raise ValueError("Phase 02 software mismatch")
    source = Path(__file__).parent
    if manifest["framework_source_hashes"] != {p.name: file_hash(p) for p in sorted(source.glob("*.py"))}:
        raise ValueError("Phase 02 source mismatch")
    if not manifest["files"] or any(not (directory / name).exists() or file_hash(directory / name) != expected
                                    for name, expected in manifest["files"].items()):
        raise ValueError("Phase 02 artifact hash mismatch")
    folds = json.loads((directory / "evaluation.json").read_text(encoding="utf-8"))["folds"]
    validate_evaluation(config, registry, folds)
    return manifest
