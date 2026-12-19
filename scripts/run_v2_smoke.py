"""Execute a bounded correctness check on development data; scores are not research results."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.utils import load_prepared_data
from src.v2.artifacts import save_run, validate_run
from src.v2.config import digest, load_config
from src.v2.runner import fit_locked, run_nested
from src.v2.quality import audit_data
from src.v2.splits import build_registry


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="phase01_smoke_001")
    args = parser.parse_args()
    prepared = load_prepared_data(ROOT)
    config = load_config(ROOT, smoke=True)
    registry = build_registry(prepared.y_train, config["cv"]["outer_folds"], config["cv"]["inner_folds"],
                              config["seeds"]["outer"], config["seeds"]["inner"])
    evaluation = run_nested(config, prepared.X_train, prepared.y_train, registry)
    evaluation["data_quality"] = audit_data(prepared.train, prepared.test, config["predictors"])
    locked = fit_locked(config, prepared.X_train, prepared.y_train)
    directory = save_run(ROOT, args.run_id, config, registry, evaluation, locked)
    validate_run(directory, config)
    print(f"NON-FINAL smoke run: {directory}")
    print(f"Split registry: {registry['identity']}")
    print(f"Evaluation digest: {digest(evaluation)}")
    print(f"Outer-fold AP: {[round(f['metrics']['average_precision'], 4) for f in evaluation['complete_procedure_folds']]}")
    print(f"Locked selection: {locked['selected']['family']} / {locked['calibration']}")


if __name__ == "__main__":
    main()
