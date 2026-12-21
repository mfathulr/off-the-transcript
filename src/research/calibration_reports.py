from __future__ import annotations

import gzip
import hashlib
import importlib.metadata
import json
from collections import Counter
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import t
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from statsmodels.stats.proportion import proportion_confint

from src.research.calibration import load_plan, validate_folds
from src.research.integrity import environment_versions, file_hash
from src.research.metrics import probability_metrics, subgroup_table


COLORS = {"rf_regularized": "#214E44", "xgboost": "#C78B83", "ebm_additive": "#D8B574",
          "spline_logistic": "#668EAA", "spline_logistic_combined": "#806994", "dummy": "#888888"}
METRICS = ("average_precision", "roc_auc", "brier_score", "log_loss")


def write_json(path: Path, value):
    path.write_text(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False), encoding="utf-8")


def write_gzip(path: Path, value):
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=6) as handle:
        json.dump(value, handle, sort_keys=True, separators=(",", ":"), allow_nan=False)


def read_gzip(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return json.load(handle)


def _metric(y, p, name):
    if name == "average_precision": return float(average_precision_score(y, p))
    if name == "roc_auc": return float(roc_auc_score(y, p))
    if name == "brier_score": return float(brier_score_loss(y, p))
    if name == "log_loss": return float(log_loss(y, np.clip(p, 1e-12, 1-1e-12), labels=[0, 1]))
    raise ValueError(name)


def conditional_intervals(y, p, seed, draws):
    rng = np.random.default_rng(seed)
    values = {metric: [] for metric in METRICS}
    for _ in range(draws):
        ids = rng.integers(0, len(y), len(y))
        yy, pp = y[ids], p[ids]
        if len(np.unique(yy)) < 2:
            continue
        for metric in METRICS:
            values[metric].append(_metric(yy, pp, metric))
    return {metric: [float(x) for x in np.quantile(v, [0.025, 0.975])] for metric, v in values.items()}


def _repeat_predictions(folds, repeat, family=None, method=None, complete=False):
    entries = []
    for fold in folds:
        if fold["repeat"] != repeat: continue
        selected = fold["complete_selection"]
        f = selected["family"] if complete else family
        candidate = next(c for c in fold["candidate_results"] if c["family"] == f)
        m = selected["method"] if complete else (method or candidate["selected_method"])
        p = candidate["methods"][m]["predictions"]
        entries.extend(zip(fold["validation_ids"], fold["validation_y"], p))
    entries.sort(key=lambda row: row[0])
    if [row[0] for row in entries] != list(range(len(entries))):
        raise ValueError("Repeat prediction identities incomplete")
    return np.asarray([r[1] for r in entries], dtype=int), np.asarray([r[2] for r in entries], dtype=float)


def _reliability(y, p, bins):
    frame = pd.DataFrame({"y": y, "p": p})
    frame["bin"] = pd.qcut(frame.p.rank(method="first"), q=bins, labels=False)
    out = []
    for index, group in frame.groupby("bin"):
        count = len(group); positive = int(group.y.sum())
        out.append({"bin": int(index), "n": count, "positive_n": positive,
                    "mean_probability": float(group.p.mean()), "observed_rate": positive/count,
                    "observed_rate_ci_95": list(map(float, proportion_confint(positive, count, method="wilson")))})
    return out


def _bands(config, X, y, p):
    out = []
    for band in config["probability_bands"]:
        mask = (p >= band["lower"]) & (p < band["upper"] if band["upper"] < 1 else p <= band["upper"])
        n = int(mask.sum()); positive = int(y[mask].sum())
        distribution = {}
        for column in ("Gender", "Relationship_status"):
            distribution[column] = {str(k): int(v) for k, v in X.loc[mask, column].value_counts().items()}
        out.append({"band": band["name"], "n": n, "fraction": n/len(y), "positive_n": positive,
                    "observed_rate": positive/n if n else None,
                    "observed_rate_ci_95": list(map(float, proportion_confint(positive, n, method="wilson"))) if n else None,
                    "mean_probability": float(p[mask].mean()) if n else None,
                    "calibration_discrepancy": float(y[mask].mean()-p[mask].mean()) if n else None,
                    "subgroup_distribution": distribution})
    return out


def _subgroups(config, X, y, p):
    frame = X.copy().reset_index(drop=True)
    frame["Gender_x_Relationship_status_audit"] = frame.Gender.astype(str)+" x "+frame.Relationship_status.astype(str)
    rows = []
    for column in config["subgroups"]:
        for row in subgroup_table(frame, y, p, column, threshold=config["descriptive_threshold"],
                                  minimum_n=config["minimum_subgroup_n"],
                                  minimum_events=config["minimum_subgroup_positive"]):
            n = row["n"]
            if n < config["minimum_subgroup_n"]:
                rows.append({"group_feature": column, "group": row["group"], "n": n,
                             "insufficient_data": True, "details_suppressed": True})
                continue
            positive = row["positive_n"]
            row["negative_n"] = n-positive
            mask = frame[column].astype(str).eq(row["group"]).to_numpy()
            row["mean_predicted_probability"] = float(np.asarray(p)[mask].mean())
            row["observed_rate_ci_95"] = list(map(float, proportion_confint(positive, n, method="wilson")))
            row["calibration_gap"] = row["prevalence"]-row["mean_predicted_probability"]
            yy = np.asarray(y)[mask]
            pp = np.asarray(p)[mask]
            seed = int(hashlib.sha256(f"{column}:{row['group']}".encode()).hexdigest()[:8], 16)
            rng = np.random.default_rng(seed)
            draws = rng.integers(0, n, size=(200, n))
            row["mean_probability_conditional_ci_95"] = np.quantile(pp[draws].mean(axis=1), [.025, .975]).tolist()
            row["calibration_gap_conditional_ci_95"] = np.quantile((yy[draws]-pp[draws]).mean(axis=1), [.025, .975]).tolist()
            rows.append(row)
    return rows


def _paired(folds, left, right, metric, repeats):
    differences = []
    conditional = []
    for repeat in range(repeats):
        y, lp = _repeat_predictions(folds, repeat, family=left)
        _, rp = _repeat_predictions(folds, repeat, family=right)
        differences.append(_metric(y, lp, metric)-_metric(y, rp, metric))
        rng=np.random.default_rng(500+repeat+int(hashlib.sha256(f"{left}:{metric}".encode()).hexdigest()[:6],16))
        draws=[]
        for _ in range(300):
            ids=rng.integers(0,len(y),len(y))
            if len(np.unique(y[ids]))<2: continue
            draws.append(_metric(y[ids],lp[ids],metric)-_metric(y[ids],rp[ids],metric))
        conditional.append(np.quantile(draws,[.025,.975]).tolist())
    mean = float(np.mean(differences))
    sd = float(np.std(differences, ddof=1))
    margin = float(t.ppf(.975, repeats-1)*sd/np.sqrt(repeats))
    return {"mean_difference": mean, "repeat_differences": differences,
            "within_repeat_paired_conditional_ci_95": conditional,
            "exploratory_repeat_t_interval_95": [mean-margin, mean+margin],
            "limitation": "Three repeats reuse the same observations; interval reflects split variability approximately, not independent sampling or study adaptation."}


def summarize(config, X, y, folds):
    repeats = config["cv"]["outer_repeats"]
    candidate_names = [c["family"] for c in config["candidates"]]
    summary = {"scope": {"development_n": len(y), "positive_n": int(y.sum()), "repeats": repeats,
                          "outer_folds_per_repeat": config["cv"]["outer_folds"]},
               "candidates": {}, "complete_selection": {}, "calibration": {}, "selection_stability": {},
               "fold_diagnostics": {},
               "paired_vs_rf": {}, "subgroups": {}, "relationship_across_models": {},
               "probability_bands": {}, "reliability": {},
               "uncertainty_note": "Within-repeat bootstrap intervals condition on observed rows and already fitted predictions. Repeats share observations; no interval captures prior development-data adaptation or external transport."}
    for family in candidate_names:
        rows = []
        for repeat in range(repeats):
            yy, p = _repeat_predictions(folds, repeat, family=family)
            metrics = probability_metrics(yy, p, reference_prevalence=float(yy.mean()))
            rows.append({"repeat": repeat, "metrics": metrics,
                         "conditional_ci_95": conditional_intervals(yy, p, config["seeds"]["uncertainty"]+repeat,
                                                                     config["uncertainty"]["conditional_bootstrap_draws"])})
            summary["reliability"][f"{family}:{repeat}"] = _reliability(yy, p, config["uncertainty"]["reliability_bins"])
            if family in ("rf_regularized", "xgboost", "ebm_additive", "spline_logistic", "spline_logistic_combined"):
                subset = _subgroups(config, X, yy, p)
                summary["relationship_across_models"][f"{family}:{repeat}"] = [r for r in subset if r["group_feature"] in
                    ("Relationship_status", "Gender_x_Relationship_status_audit") and
                    (r["group_feature"] == "Relationship_status" or "In a Relationship" in r["group"])]
        summary["candidates"][family] = rows
        fold_rows = [next(c for c in f["candidate_results"] if c["family"] == family) for f in folds]
        summary["fold_diagnostics"][family] = {
            "selected_method_outer_ap_mean": float(np.mean([c["methods"][c["selected_method"]]["metrics"]["average_precision"] for c in fold_rows])),
            "selected_method_outer_ap_sd": float(np.std([c["methods"][c["selected_method"]]["metrics"]["average_precision"] for c in fold_rows],ddof=1)),
            "train_validation_ap_gap_mean": float(np.mean([c["methods"][c["selected_method"]]["ap_gap"] for c in fold_rows])),
            "fit_seconds_mean": float(np.mean([c["fit_seconds"] for c in fold_rows])),
            "predict_seconds_mean": float(np.mean([c["predict_seconds"] for c in fold_rows])),
            "complexity_examples": [fold_rows[0]["complexity"]]}
        summary["calibration"][family] = {}
        for method in config["calibration"]["methods"]:
            by_repeat = []
            for repeat in range(repeats):
                yy, pp = _repeat_predictions(folds, repeat, family=family, method=method)
                by_repeat.append({"repeat": repeat, "metrics": probability_metrics(yy, pp, reference_prevalence=float(yy.mean()))})
            summary["calibration"][family][method] = by_repeat
        if family != "rf_regularized":
            summary["paired_vs_rf"][family] = {m: _paired(folds, family, "rf_regularized", m, repeats) for m in METRICS}
    complete = []
    for repeat in range(repeats):
        yy, p = _repeat_predictions(folds, repeat, complete=True)
        complete.append({"repeat": repeat, "metrics": probability_metrics(yy, p, reference_prevalence=float(yy.mean())),
                         "conditional_ci_95": conditional_intervals(yy, p, config["seeds"]["uncertainty"]+100+repeat,
                                                                     config["uncertainty"]["conditional_bootstrap_draws"])})
        summary["subgroups"][str(repeat)] = _subgroups(config, X, yy, p)
        summary["probability_bands"][str(repeat)] = _bands(config, X, yy, p)
        summary["reliability"][f"complete:{repeat}"] = _reliability(yy, p, config["uncertainty"]["reliability_bins"])
    summary["complete_selection"] = complete
    selected_fold_rows = []
    for fold in folds:
        selected = fold["complete_selection"]
        candidate = next(c for c in fold["candidate_results"] if c["family"] == selected["family"])
        selected_fold_rows.append(candidate["methods"][selected["method"]])
    summary["complete_fold_diagnostics"] = {
        "outer_ap_mean": float(np.mean([r["metrics"]["average_precision"] for r in selected_fold_rows])),
        "outer_ap_sd": float(np.std([r["metrics"]["average_precision"] for r in selected_fold_rows], ddof=1)),
        "train_validation_ap_gap_mean": float(np.mean([r["ap_gap"] for r in selected_fold_rows]))}
    summary["selection_stability"] = {
        "complete_family": dict(Counter(f["complete_selection"]["family"] for f in folds)),
        "complete_method": dict(Counter(f["complete_selection"]["method"] for f in folds)),
        "candidate_method": {family: dict(Counter(next(c for c in f["candidate_results"] if c["family"] == family)["selected_method"]
                                                   for f in folds)) for family in candidate_names},
        "hyperparameter": {family: dict(Counter(str(next(c for c in f["candidate_results"] if c["family"] == family)
                                                   ["selected_hyperparameter"]["parameter_index"]) for f in folds))
                           for family in candidate_names}}
    return summary


def make_charts(config, summary, folds, directory):
    families = [c["family"] for c in config["candidates"]]
    labels = {"rf_regularized":"Random Forest", "xgboost":"XGBoost", "ebm_additive":"Additive EBM",
              "spline_logistic":"Spline logistic", "spline_logistic_combined":"Spline + interactions", "dummy":"Prevalence only"}
    fig, ax = plt.subplots(figsize=(9, 5))
    values = [np.mean([r["metrics"]["average_precision"] for r in summary["candidates"][f]]) for f in families]
    ax.barh(np.arange(len(families)), values, color=[COLORS[f] for f in families]); ax.set_yticks(np.arange(len(families)), [labels[f] for f in families]); ax.invert_yaxis()
    ax.set_xlim(0, .60); ax.set_xlabel("Within-repeat pooled AP, mean of 3 repeats"); ax.set_title("Development-set repeated nested CV · n=3,571")
    for i,v in enumerate(values): ax.text(v+.006,i,f"{v:.3f}",va="center")
    fig.tight_layout(); fig.savefig(directory/"candidate_comparison.png",dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(9, 5))
    for index, family in enumerate(families[:-1]):
        values = [np.mean([r["metrics"]["brier_score"] for r in summary["calibration"][family][m]])
                  for m in config["calibration"]["methods"]]
        ax.scatter(np.arange(3)+(index-2)*.055, values, s=52, label=labels[family], color=COLORS[family])
    ax.set_xticks(range(3),["Native","Sigmoid","Isotonic"]); ax.set_ylabel("Brier score · lower is better"); ax.set_title("Calibration strategies · development n=3,571, 3 repeats")
    ax.legend(fontsize=8,ncol=2); fig.tight_layout(); fig.savefig(directory/"calibration_methods.png",dpi=160); plt.close(fig)
    fig,ax=plt.subplots(figsize=(6,6)); ax.plot([0,1],[0,1],color="#777777",linestyle="--",label="Ideal")
    for family in ("rf_regularized","xgboost","ebm_additive","spline_logistic"):
        rows=summary["reliability"][f"{family}:0"]
        ax.errorbar([r["mean_probability"] for r in rows],[r["observed_rate"] for r in rows],
                    yerr=[[r["observed_rate"]-r["observed_rate_ci_95"][0] for r in rows],
                          [r["observed_rate_ci_95"][1]-r["observed_rate"] for r in rows]],
                    marker="o",capsize=2,label=labels[family],color=COLORS[family])
    ax.set(xlim=(0,.8),ylim=(0,.8),xlabel="Mean predicted probability",ylabel="Observed positive-label rate",
           title="Reliability, repeat 1 · n=3,571; Wilson 95% intervals")
    ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(directory/"reliability.png",dpi=160); plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,4))
    for index,family in enumerate(families[:-1]):
        rates=[]
        for repeat in range(config["cv"]["outer_repeats"]):
            item=next(r for r in summary["relationship_across_models"][f"{family}:{repeat}"]
                      if r["group_feature"]=="Relationship_status" and r["group"]=="In a Relationship")
            rates.append(item["mean_predicted_probability"])
        ax.scatter(np.arange(1,4)+(index-2)*.045,rates,s=52,label=labels[family],color=COLORS[family])
    ax.set_xticks([1,2,3]); ax.set_xlabel("Outer repeat"); ax.set_ylabel("Mean predicted probability"); ax.set_title("In a Relationship subgroup · n=1,173, positives=134")
    ax.legend(fontsize=8,ncol=2); fig.tight_layout(); fig.savefig(directory/"relationship_probability.png",dpi=160); plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,4))
    bands=summary["probability_bands"]["0"]
    positions=np.arange(3)
    ax.bar(positions,[r["n"] for r in bands],color=["#85A99C","#D8B574","#C78B83"])
    ax.set_xticks(positions,[r["band"] for r in bands]); ax.set_ylabel("Observations"); ax.set_title("Historical descriptive score bands · complete procedure, repeat 1 · n=3,571")
    ax.set_ylim(0,max(r["n"] for r in bands)+250)
    for i,r in enumerate(bands): ax.text(i,r["n"]+25,f"n={r['n']}; positives={r['positive_n']}",ha="center",fontsize=9)
    fig.tight_layout(); fig.savefig(directory/"probability_bands.png",dpi=160); plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4)); counts=summary["selection_stability"]["complete_family"]
    ax.barh([labels[k] for k in counts],[counts[k] for k in counts],color=[COLORS[k] for k in counts]); ax.set_xlim(0,15); ax.set_xlabel("Outer folds selected, of 15"); ax.set_title("Complete procedure family stability · n=3,571")
    fig.tight_layout(); fig.savefig(directory/"selection_stability.png",dpi=160); plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4))
    comparisons=[f for f in families if f!="rf_regularized"]
    for i,family in enumerate(comparisons):
        result=summary["paired_vs_rf"][family]["average_precision"]
        ax.scatter(result["repeat_differences"],np.repeat(i,3)+[-.14,0,.14],s=34,color=COLORS[family],alpha=.7)
        ax.scatter([result["mean_difference"]],[i],s=85,marker="D",color=COLORS[family])
    ax.axvline(0,color="#777777",linewidth=1)
    ax.set_yticks(range(len(comparisons)),[labels[f] for f in comparisons]); ax.set_xlabel("AP difference versus Random Forest")
    ax.set_title("Paired AP differences · each repeat and mean diamond · n=3,571")
    fig.tight_layout(); fig.savefig(directory/"paired_ap.png",dpi=160); plt.close(fig)
    curve=summary.get("learning_curve",{}).get("rows",[])
    if curve:
        fig,ax=plt.subplots(figsize=(7,4))
        x=[r["n_train"] for r in curve]
        ax.plot(x,[r["train_ap"] for r in curve],marker="o",label="Training AP",color="#214E44")
        ax.plot(x,[r["validation_ap"] for r in curve],marker="o",label="Inner validation AP",color="#C78B83")
        ax.set(xlabel="Outer-training observations fitted",ylabel="Average precision",title="Random Forest learning curve · first training split only")
        ax.legend(); fig.tight_layout(); fig.savefig(directory/"learning_curve.png",dpi=160); plt.close(fig)


def write_manifest(root, directory, config, lock, registry):
    source=Path(__file__).parent
    files={p.name:file_hash(p) for p in directory.iterdir() if p.is_file() and p.name!="manifest.json"}
    manifest={"config_sha256":lock["config_sha256"],"split_registry_identity":registry["identity"],
              "development_sha256":config["development_sha256"],
              "software_versions":{**environment_versions(),"interpret-core":importlib.metadata.version("interpret-core")},
              "framework_source_hashes":{p.name:file_hash(p) for p in sorted(source.glob("*.py"))},"files":files,
              "runner_source_hashes":{p.name:file_hash(p) for p in [root/"scripts/run_phase04.py",root/"scripts/freeze_phase04.py"]},
              "holdout_evaluated":False}
    write_json(directory/"manifest.json",manifest)
    return manifest


def validate_manifest(root, directory):
    config,lock,X,y,registry,_=load_plan(root)
    manifest=json.loads((directory/"manifest.json").read_text())
    if manifest["config_sha256"]!=lock["config_sha256"] or manifest["split_registry_identity"]!=registry["identity"]:
        raise ValueError("Phase 04 config or split mismatch")
    if manifest["software_versions"]!={**environment_versions(),"interpret-core":importlib.metadata.version("interpret-core")}:
        raise ValueError("Software mismatch")
    source=Path(__file__).parent
    if manifest["framework_source_hashes"]!={p.name:file_hash(p) for p in sorted(source.glob("*.py"))}:
        raise ValueError("Source mismatch")
    if manifest["runner_source_hashes"]!={p.name:file_hash(p) for p in [root/"scripts/run_phase04.py",root/"scripts/freeze_phase04.py"]}:
        raise ValueError("Runner source mismatch")
    if any(not (directory/name).exists() or file_hash(directory/name)!=expected for name,expected in manifest["files"].items()):
        raise ValueError("Artifact hash mismatch")
    folds=read_gzip(directory/"evaluation.json.gz")
    validate_folds(config,registry,y,folds)
    if "final_pipeline.joblib" in manifest["files"]:
        model=joblib.load(directory/"final_pipeline.joblib")
        p=model.predict_proba(X.iloc[:10])
        if p.shape!=(10,2) or not np.isfinite(p).all() or not np.allclose(p.sum(axis=1),1):
            raise ValueError("Final pipeline incompatible")
    return manifest
