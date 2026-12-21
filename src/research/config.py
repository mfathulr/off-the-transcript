from __future__ import annotations

import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform

from src.research.legacy_methods import load_prepared_data


def canonical_bytes(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value: object) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def load_config(root: Path, smoke: bool = False) -> dict:
    config = json.loads((root / "configs/history/smoke.json").read_text(encoding="utf-8"))
    prepared = load_prepared_data(root)
    for key, manifest_key in (("source_sha256", "source_sha256"), ("development_sha256", "train_sha256"), ("historical_holdout_sha256", "test_sha256")):
        if config["data"][key] != prepared.manifest[manifest_key]:
            raise ValueError(f"Configuration data identity mismatch: {key}")
    if config["predictors"] != prepared.manifest["modeling_features"]:
        raise ValueError("Configuration predictor scope mismatch")
    if set(config["predictors"]) & set(config["excluded_predictors"]):
        raise ValueError("Excluded predictor entered modeling scope")
    for package, recorded in config["software_versions"].items():
        actual = ".".join(platform.python_version_tuple()[:2]) if package == "python" else importlib.metadata.version(package)
        if actual != recorded:
            raise ValueError(f"Configuration software version mismatch: {package}: {actual} != {recorded}")
    if smoke:
        config["cv"]["outer_folds"] = config["cv"]["smoke_outer_folds"]
        config["cv"]["inner_folds"] = config["cv"]["smoke_inner_folds"]
        config["calibration_options"] = ["uncalibrated", "sigmoid"]
        config["candidate_registry"]["rf_regularized"]["search"] = {
            "n_estimators": [30], "max_depth": [4], "min_samples_leaf": [15],
            "max_features": ["sqrt"], "class_weight": [None],
        }
        config["candidate_registry"]["logistic"]["search"] = {"C": [1.0], "class_weight": [None]}
    return config
