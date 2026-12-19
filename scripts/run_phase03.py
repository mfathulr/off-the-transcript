"""Execute the frozen Phase 03 feature matrix using development rows only."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phase03.experiment import load_plan, run_fixed_fold, run_retuned_fold, validate_outputs
from src.phase03.reporting import create_figures, save_manifest, summarize, write_json


def main() -> None:
    config, lock, X, y, registry, reference = load_plan(ROOT)
    phase02_config = json.loads((ROOT / "configs/v2_phase02.json").read_text(encoding="utf-8"))
    directory = ROOT / "experiments" / "v2" / config["experiment_id"]
    if (directory / "manifest.json").exists():
        raise FileExistsError("Completed Phase 03 run is immutable")
    directory.mkdir(parents=True, exist_ok=True)
    progress = directory / "progress"
    progress.mkdir(exist_ok=True)
    for name, value in (("config.json", config), ("lock.json", lock), ("splits.json", registry)):
        path = directory / name
        if path.exists():
            if json.loads(path.read_text(encoding="utf-8")) != value:
                raise ValueError(f"Incompatible partial-run {name}")
        else:
            write_json(path, value)
    print(f"Frozen config: {lock['config_sha256']}; split: {registry['identity']}", flush=True)
    fixed, retuned = [], []
    for fold, prior in zip(registry["outer"], reference):
        checkpoint = progress / f"fold_{fold['fold']}.json"
        if checkpoint.exists():
            result = json.loads(checkpoint.read_text(encoding="utf-8"))
            if result["fixed"]["fold_identity"] != fold["identity"] or result["retuned"]["fold_identity"] != fold["identity"]:
                raise ValueError("Checkpoint fold mismatch")
            print(f"Reusing outer fold {fold['fold'] + 1}/5", flush=True)
        else:
            start = time.perf_counter()
            print(f"Running outer fold {fold['fold'] + 1}/5", flush=True)
            fixed_fold = run_fixed_fold(config, X, y, fold, prior)
            print(f"Fixed representations finished for fold {fold['fold'] + 1}/5", flush=True)
            retuned_fold = run_retuned_fold(config, phase02_config, X, y, fold)
            result = {"fixed": fixed_fold, "retuned": retuned_fold}
            write_json(checkpoint, result)
            print(f"Completed outer fold {fold['fold'] + 1}/5 in {(time.perf_counter() - start)/60:.2f} min; "
                  f"selected {retuned_fold['complete_selection']['family']} / {retuned_fold['complete_selection']['representation']}", flush=True)
        fixed.append(result["fixed"])
        retuned.append(result["retuned"])
    validate_outputs(config, registry, fixed, retuned)
    evaluation = {"experiment_version": config["experiment_version"], "split_registry_identity": registry["identity"],
                  "fixed": fixed, "retuned": retuned, "status": "exploratory_nested_feature_evaluation"}
    write_json(directory / "evaluation.json", evaluation)
    table, report = summarize(config, X, y, fixed, retuned)
    table.to_csv(directory / "comparison.csv", index=False)
    write_json(directory / "summary.json", report)
    figures = create_figures(directory, table, report)
    files = ["config.json", "lock.json", "splits.json", "evaluation.json", "comparison.csv", "summary.json", *figures]
    save_manifest(ROOT, directory, config, lock, registry, files)
    for checkpoint in progress.glob("fold_*.json"):
        checkpoint.unlink()
    progress.rmdir()
    print("Phase 03 complete; artifact manifest validated", flush=True)
    print(table[["stage", "family", "representation", "ap_mean", "ap_sd", "brier_mean", "ap_gap_mean"]].to_string(index=False), flush=True)
    print("Complete procedure:", report["complete_selection"], flush=True)


if __name__ == "__main__":
    main()
