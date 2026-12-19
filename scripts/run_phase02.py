"""Run the frozen Phase 02 plan on development rows only."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phase02.experiment import load_frozen_plan, run_outer_fold, validate_evaluation
from src.phase02.reporting import (create_figures, representative_learning_curves,
                                   save_manifest, summarize)


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def main() -> None:
    config, lock, X, y, registry = load_frozen_plan(ROOT)
    directory = ROOT / "experiments" / "v2" / config["experiment_id"]
    if (directory / "manifest.json").exists():
        raise FileExistsError("Completed Phase 02 run is immutable")
    directory.mkdir(parents=True, exist_ok=True)
    progress = directory / "progress"
    progress.mkdir(exist_ok=True)
    for name, value in (("config.json", config), ("lock.json", lock), ("splits.json", registry)):
        path = directory / name
        if path.exists():
            if json.loads(path.read_text(encoding="utf-8")) != value:
                raise ValueError(f"Existing partial run has incompatible {name}")
        else:
            write_json(path, value)
    print(f"Frozen config: {lock['config_sha256']}; split: {registry['identity']}", flush=True)
    folds = []
    for fold in registry["outer"]:
        checkpoint = progress / f"fold_{fold['fold']}.json"
        if checkpoint.exists():
            result = json.loads(checkpoint.read_text(encoding="utf-8"))
            if result["fold_identity"] != fold["identity"]:
                raise ValueError("Checkpoint fold identity mismatch")
            print(f"Reusing completed outer fold {fold['fold'] + 1}/5", flush=True)
        else:
            start = time.perf_counter()
            print(f"Running outer fold {fold['fold'] + 1}/5", flush=True)
            result = run_outer_fold(config, X, y, fold)
            write_json(checkpoint, result)
            print(f"Completed outer fold {fold['fold'] + 1}/5 in {(time.perf_counter()-start)/60:.2f} min; "
                  f"selected {result['complete_selection']['family']}", flush=True)
        folds.append(result)
    validate_evaluation(config, registry, folds)
    evaluation = {"experiment_version": config["experiment_version"], "split_registry_identity": registry["identity"],
                  "folds": folds, "status": "full_nested_native_probabilities"}
    write_json(directory / "evaluation.json", evaluation)
    table, summary = summarize(config, registry, folds)
    table.to_csv(directory / "comparison.csv", index=False)
    print("Running prespecified representative learning curves", flush=True)
    learning = representative_learning_curves(config, X, y, registry)
    write_json(directory / "learning_curves.json", learning)
    write_json(directory / "summary.json", summary)
    figures = create_figures(directory, config, table, folds, learning)
    files = ["config.json", "lock.json", "splits.json", "evaluation.json", "comparison.csv",
             "learning_curves.json", "summary.json", *figures]
    save_manifest(ROOT, directory, config, lock, registry, files)
    for checkpoint in progress.glob("fold_*.json"):
        checkpoint.unlink()
    progress.rmdir()
    print("Run complete and artifact manifest validated", flush=True)
    print(table[["family", "ap_mean", "ap_sd", "roc_auc_mean", "brier_mean", "ap_gap_mean"]].to_string(index=False), flush=True)
    print("Complete procedure:", summary["complete_procedure"], flush=True)


if __name__ == "__main__":
    main()
