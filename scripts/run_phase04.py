from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score
from sklearn.model_selection import train_test_split

from src.phase04.experiment import load_plan, make_model, run_outer_fold, validate_folds
from src.phase04.reporting import make_charts, read_gzip, summarize, validate_manifest, write_gzip, write_json, write_manifest


def learning_curve(config, phase02, X, y, fold, first_result):
    candidate = next(c for c in config["candidates"] if c["family"] == config["learning_curve"]["candidate"])
    selected = next(c for c in first_result["candidate_results"] if c["family"] == candidate["family"])["selected_hyperparameter"]
    inner = fold["inner"][0]
    training = np.asarray(inner["train"])
    validation = np.asarray(inner["validation"])
    out = []
    for fraction in config["learning_curve"]["fractions"]:
        if fraction == 1:
            ids = training
        else:
            ids, _ = train_test_split(training, train_size=fraction, stratify=y[training],
                                      random_state=config["seeds"]["inner"])
        model = make_model(candidate, selected["parameters"], config["seeds"]["estimator"])
        model.fit(X.iloc[ids], y[ids])
        out.append({"fraction": fraction, "n_train": len(ids),
                    "train_ap": float(average_precision_score(y[ids], model.predict_proba(X.iloc[ids])[:, 1])),
                    "validation_ap": float(average_precision_score(y[validation], model.predict_proba(X.iloc[validation])[:, 1]))})
    return {"candidate": candidate["family"], "fold_identity": fold["identity"],
            "scope": "first outer-training partition only; first inner validation partition", "rows": out}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.root.resolve()
    config, lock, X, y, registry, phase02 = load_plan(root)
    directory = root / "experiments/v2" / config["experiment_id"]
    directory.mkdir(parents=True, exist_ok=True)
    write_json(directory/"config.json",config)
    write_json(directory/"lock.json",lock)
    write_gzip(directory/"splits.json.gz",registry)
    checkpoints=directory/"checkpoints"
    checkpoints.mkdir(exist_ok=True)
    start=time.perf_counter()
    folds=[]
    for number, fold in enumerate(registry["outer"]):
        path=checkpoints/f"fold_{number:02d}.json.gz"
        if path.exists():
            result=read_gzip(path)
            if result["fold_identity"]!=fold["identity"]:
                raise ValueError("Stale checkpoint")
            print(f"loaded fold {number+1}/{len(registry['outer'])}",flush=True)
        else:
            result=run_outer_fold(config,phase02,X,y,fold)
            write_gzip(path,result)
            print(f"completed fold {number+1}/{len(registry['outer'])} in {(time.perf_counter()-start)/60:.1f} min",flush=True)
        folds.append(result)
    validate_folds(config,registry,y,folds)
    write_gzip(directory/"evaluation.json.gz",folds)
    summary=summarize(config,X,y,folds)
    summary["protocol_deviations"]=[{"type":"fit_count_bookkeeping_correction",
                                     "frozen_estimator_fit_estimate":config["compute_budget"]["total_estimator_fits_before_final"],
                                     "actual_estimator_fits_before_final":2160,
                                     "reason":"The frozen arithmetic omitted 270 calibration-crossfit base refits. The registered candidate grid, split protocol, and 30-minute wall estimate were unchanged."}]
    summary["learning_curve"]=learning_curve(config,phase02,X,y,registry["outer"][0],folds[0])
    write_json(directory/"summary.json",summary)
    make_charts(config,summary,folds,directory)
    write_manifest(root,directory,config,lock,registry)
    validate_manifest(root,directory)
    print(f"Phase 04 evaluation complete in {(time.perf_counter()-start)/60:.1f} min; manifest validated",flush=True)


if __name__=="__main__":
    main()
