from __future__ import annotations

import importlib.metadata
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from src.research.candidates import load_frozen_plan
from src.research.integrity import environment_versions, file_hash
from src.research.metrics import paired_fold_difference, subgroup_table
from .features import load_plan, validate_outputs


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def _summarize_rows(rows: list[dict], y: np.ndarray, n_features: int) -> dict:
    predictions = sorted((pair for row in rows for pair in row["predictions"]), key=lambda p: p[0])
    ids = [i for i, _ in predictions]
    if ids != list(range(len(y))):
        raise ValueError("Pooled OOF coverage mismatch")
    probability = [p for _, p in predictions]
    return {"n": len(y), "positive_n": int(y.sum()), "prevalence": float(y.mean()),
            "ap_mean": float(np.mean([r["metrics"]["average_precision"] for r in rows])),
            "ap_sd": float(np.std([r["metrics"]["average_precision"] for r in rows], ddof=1)),
            "ap_pooled": float(average_precision_score(y, probability)),
            "roc_auc_mean": float(np.mean([r["metrics"]["roc_auc"] for r in rows])),
            "brier_mean": float(np.mean([r["metrics"]["brier_score"] for r in rows])),
            "brier_skill_mean": float(np.mean([r["metrics"]["brier_skill_score"] for r in rows])),
            "log_loss_mean": float(np.mean([r["metrics"]["log_loss"] for r in rows])),
            "train_ap_mean": float(np.mean([r["train_ap"] for r in rows])),
            "ap_gap_mean": float(np.mean([r["ap_gap"] for r in rows])),
            "fit_seconds_mean": float(np.mean([r["fit_seconds"] for r in rows])),
            "input_features": n_features,
            "encoded_features_or_terms": rows[0]["complexity"].get("encoded_features", rows[0]["complexity"].get("terms")),
            "model_complexity_example": rows[0]["complexity"]}


def summarize(config: dict, X: pd.DataFrame, y: np.ndarray, fixed: list[dict], retuned: list[dict]) -> tuple[pd.DataFrame, dict]:
    all_rows = [row for fold in fixed for row in fold["rows"]] + [row for fold in retuned for row in fold["candidate_rows"]]
    keys = list(dict.fromkeys((r["stage"], r["family"], r["representation"]) for r in all_rows))
    table_rows = []
    for stage, family, representation in keys:
        rows = [r for r in all_rows if (r["stage"], r["family"], r["representation"]) == (stage, family, representation)]
        if len(rows) != 5 or len({r["fold_identity"] for r in rows}) != 5:
            raise ValueError("Missing matching outer folds")
        if stage in ("group", "relationship", "retuned_candidate"):
            from .features import columns_for
            n_features = len(columns_for(config, representation))
        else:
            n_features = len(config["predictors"])
        table_rows.append({"stage": stage, "family": family, "representation": representation,
                           **_summarize_rows(rows, y, n_features)})
    table = pd.DataFrame(table_rows)
    references = {"group": "all", "relationship": "all", "numerical": "age_cost_spline",
                  "interaction": "none", "retuned_candidate": "all"}
    paired = []
    for stage, family, representation in keys:
        reference_name = references[stage]
        if representation == reference_name:
            continue
        left = sorted((r for r in all_rows if (r["stage"], r["family"], r["representation"]) == (stage, family, representation)), key=lambda r: r["fold"])
        right = sorted((r for r in all_rows if (r["stage"], r["family"], r["representation"]) == (stage, family, reference_name)), key=lambda r: r["fold"])
        a = [{"fold_identity": r["fold_identity"], "ap": r["metrics"]["average_precision"]} for r in left]
        b = [{"fold_identity": r["fold_identity"], "ap": r["metrics"]["average_precision"]} for r in right]
        result = paired_fold_difference(a, b, "ap", 5)
        paired.append({"stage": stage, "family": family, "representation": representation,
                       "reference": reference_name, **result})
    complete = []
    for fold in retuned:
        selected = fold["complete_selection"]
        row = next(r for r in fold["candidate_rows"] if r["family"] == selected["family"]
                   and r["representation"] == selected["representation"])
        complete.append(row)
    complete_summary = _summarize_rows(complete, y, len(config["predictors"]))
    relationship_subgroups = []
    for family in config["relationship_matrix"]["models"]:
        for representation in config["relationship_matrix"]["representations"]:
            rows = [r for r in all_rows if r["stage"] == "relationship" and r["family"] == family
                    and r["representation"] == representation]
            predictions = sorted((pair for row in rows for pair in row["predictions"]), key=lambda p: p[0])
            probability = np.asarray([p for _, p in predictions])
            frame = X.copy().reset_index(drop=True)
            frame["Gender_x_Relationship_status_audit"] = frame.Gender.astype(str) + " × " + frame.Relationship_status.astype(str)
            for column in ("Relationship_status", "Gender_x_Relationship_status_audit"):
                for result in subgroup_table(frame, y, probability, column, threshold=0.5,
                                             minimum_n=30, minimum_events=5):
                    mask = frame[column].astype(str).eq(result["group"]).to_numpy()
                    relationship_subgroups.append({"family": family, "representation": representation, **result,
                                                   "mean_predicted_probability": float(np.mean(probability[mask])),
                                                   "median_predicted_probability": float(np.median(probability[mask]))})
    selected = [f["complete_selection"] for f in retuned]
    stability = {"representation_counts": dict(Counter(r["representation"] for r in selected)),
                 "family_counts": dict(Counter(r["family"] for r in selected)),
                 "selected_by_fold": [{"fold_identity": f["fold_identity"], "family": r["family"],
                                       "representation": r["representation"], "parameters": r["parameters"],
                                       "inner_ap": r["inner_ap"]} for f, r in zip(retuned, selected)],
                 "note": "Prespecified representation-selection frequency; no supervised global feature selector was used."}
    report = {"paired_ap": paired, "complete_selection": complete_summary, "selection_stability": stability,
              "relationship_subgroups": relationship_subgroups,
              "limitations": ["Exploratory feature matrix with many correlated comparisons and no confirmatory multiplicity claim.",
                              "Phase 03 shortlist and fixed settings were informed by prior development-data experiments.",
                              "Five outer folds give imprecise uncertainty; corrected intervals are exploratory.",
                              "Subgroup rates, especially zero-event strata, are descriptive and non-causal."]}
    return table, report


def create_figures(directory: Path, table: pd.DataFrame, report: dict) -> list[str]:
    plt.rcParams.update({"font.size": 9, "figure.dpi": 120})
    files = []
    group = table.loc[table.stage.eq("group")]
    for suffix, representations, title in [
        ("group_only.png", ["only_demographic", "only_academic", "only_social", "only_economic", "all"], "Standalone feature groups"),
        ("drop_group.png", ["drop_demographic", "drop_academic", "drop_social", "drop_economic", "all"], "Drop-one-group ablations"),
    ]:
        subset = group.loc[group.representation.isin(representations)]
        pivot = subset.pivot(index="representation", columns="family", values="ap_mean").loc[representations]
        fig, ax = plt.subplots(figsize=(9, 4.6))
        pivot.plot.barh(ax=ax, color=["#214E44", "#D8B574"])
        ax.axvline(0.2691, color="#C78B83", linestyle="--", label="Development prevalence")
        ax.set(xlim=(0, 0.6), xlabel="Mean outer-fold AP (n=3,571; 5 folds)", ylabel="", title=title)
        ax.legend(fontsize=8); fig.tight_layout(); files.append(_save(fig, directory, suffix))
    for stage, name, title in [("relationship", "relationship.png", "Relationship-status dependency"),
                               ("numerical", "numerical.png", "Numerical representations"),
                               ("interaction", "interactions.png", "Controlled interactions")]:
        subset = table.loc[table.stage.eq(stage)]
        pivot = subset.pivot(index="representation", columns="family", values="ap_mean")
        fig, ax = plt.subplots(figsize=(9, max(4, len(pivot) * 0.55)))
        pivot.plot.barh(ax=ax, color=["#214E44", "#85A99C", "#D8B574"][:len(pivot.columns)])
        ax.set(xlim=(0, 0.6), xlabel="Mean outer-fold AP (n=3,571; 5 folds)", ylabel="", title=title)
        ax.legend(fontsize=8); fig.tight_layout(); files.append(_save(fig, directory, name))
    subset = table.loc[table.stage.eq("retuned_candidate")]
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    for family, family_rows in subset.groupby("family"):
        ax.scatter(family_rows.input_features, family_rows.ap_mean, label=family, s=60)
        for _, row in family_rows.iterrows():
            ax.annotate(row.representation, (row.input_features, row.ap_mean), xytext=(3, 4), textcoords="offset points", fontsize=8)
    ax.set(xlabel="Input predictors", ylabel="Mean outer-fold AP", xlim=(4.5, 10.8),
           title="Retuned performance versus feature count (n=3,571)")
    ax.legend(); fig.tight_layout(); files.append(_save(fig, directory, "performance_complexity.png"))
    subgroup = pd.DataFrame(report["relationship_subgroups"])
    focus = subgroup.loc[subgroup.group_feature.eq("Relationship_status") & subgroup.group.eq("In a Relationship")]
    variants = list(dict.fromkeys(focus.representation))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    offsets = [-0.15, 0.0, 0.15]
    colors = ["#214E44", "#D8B574", "#C78B83"]
    for (family, rows), offset, color in zip(focus.groupby("family"), offsets, colors):
        positions = [variants.index(value) + offset for value in rows.representation]
        axes[0].scatter(rows.mean_predicted_probability, positions, color=color, label=family)
        axes[1].scatter(rows.brier_score, positions, color=color, label=family)
    axes[0].set(xlabel="Mean model probability", title="Score distribution")
    axes[1].set(xlabel="Brier score (lower is better)", title="Probability error")
    for ax in axes:
        ax.set_yticks(range(len(variants)), variants)
        ax.invert_yaxis()
        ax.legend(fontsize=7)
    fig.suptitle("Descriptive subgroup comparison (n=1,173; 134 recorded Yes; 5 outer folds)")
    fig.tight_layout(); files.append(_save(fig, directory, "subgroup_probability.png"))
    stability = report["selection_stability"]["representation_counts"]
    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.barh(list(stability), list(stability.values()), color="#214E44")
    ax.set(xlim=(0, 5), xlabel="Outer folds selecting representation (of 5)",
           title="Prespecified representation-selection frequency")
    fig.tight_layout(); files.append(_save(fig, directory, "selection_stability.png"))
    return files


def _save(fig, directory: Path, filename: str) -> str:
    fig.savefig(directory / filename, dpi=160)
    plt.close(fig)
    return filename


def save_manifest(root: Path, directory: Path, config: dict, lock: dict, registry: dict,
                  filenames: list[str]) -> dict:
    source = Path(__file__).parent
    manifest = {"run_id": config["experiment_id"], "experiment_version": config["experiment_version"],
                "config_sha256": lock["config_sha256"], "development_sha256": config["development_sha256"],
                "phase02_reference_sha256": config["phase02_reference"]["evaluation_sha256"],
                "split_registry_identity": registry["identity"],
                "software_versions": {**environment_versions(), "interpret-core": importlib.metadata.version("interpret-core")},
                "framework_source_hashes": {p.name: file_hash(p) for p in sorted(source.glob("*.py"))},
                "files": {name: file_hash(directory / name) for name in filenames},
                "historical_holdout_used": False, "live_model_artifact_created": False}
    write_json(directory / "manifest.json", manifest)
    validate_manifest(root, directory)
    return manifest


def validate_manifest(root: Path, directory: Path) -> dict:
    config, lock, X, y, registry, _ = load_plan(root)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest["config_sha256"] != lock["config_sha256"] or manifest["split_registry_identity"] != registry["identity"]:
        raise ValueError("Phase 03 config or split mismatch")
    if manifest["software_versions"] != {**environment_versions(), "interpret-core": importlib.metadata.version("interpret-core")}:
        raise ValueError("Phase 03 software mismatch")
    source = Path(__file__).parent
    if manifest["framework_source_hashes"] != {p.name: file_hash(p) for p in sorted(source.glob("*.py"))}:
        raise ValueError("Phase 03 source mismatch")
    if not manifest["files"] or any(not (directory / name).exists() or file_hash(directory / name) != expected
                                    for name, expected in manifest["files"].items()):
        raise ValueError("Phase 03 artifact hash mismatch")
    evaluation = json.loads((directory / "evaluation.json").read_text(encoding="utf-8"))
    validate_outputs(config, registry, evaluation["fixed"], evaluation["retuned"])
    return manifest
