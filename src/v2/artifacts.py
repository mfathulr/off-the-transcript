from __future__ import annotations

import hashlib
import importlib.metadata
import json
import platform
from pathlib import Path

import joblib
import numpy as np

from .config import digest
from .splits import verify_registry


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def environment_versions() -> dict:
    names = ["numpy", "pandas", "scikit-learn", "scipy", "joblib", "statsmodels",
             "catboost", "xgboost", "shap", "fastapi", "pytest"]
    return {"python": platform.python_version(), **{name: importlib.metadata.version(name) for name in names}}


def framework_hashes() -> dict:
    return {p.name: file_hash(p) for p in sorted(Path(__file__).parent.glob("*.py"))}


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def save_run(root: Path, run_id: str, config: dict, registry: dict, evaluation: dict, locked: dict) -> Path:
    if not run_id or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for c in run_id):
        raise ValueError("Invalid run identifier")
    first_repeat = sorted((item for item in evaluation["predictions"] if item["repeat"] == 0), key=lambda p: p["row_id"])
    verify_registry(registry, [item["y"] for item in first_repeat])
    directory = root / "experiments" / "v2" / run_id
    if directory.exists():
        raise FileExistsError("Run identifier already exists; v2 artifacts are immutable")
    directory.mkdir(parents=True)
    paths = {name: directory / name for name in ("config.json", "splits.json", "evaluation.json", "model.joblib", "oof.npz")}
    _write_json(paths["config.json"], config)
    _write_json(paths["splits.json"], registry)
    _write_json(paths["evaluation.json"], evaluation)
    joblib.dump({"model": locked["model"], "mapping": locked["mapping"], "calibration": locked["calibration"]}, paths["model.joblib"])
    np.savez_compressed(paths["oof.npz"], row_id=np.asarray([p["row_id"] for p in evaluation["predictions"]]),
                        repeat=np.asarray([p["repeat"] for p in evaluation["predictions"]]),
                        fold_identity=np.asarray([p["fold_identity"] for p in evaluation["predictions"]]),
                        y=np.asarray([p["y"] for p in evaluation["predictions"]]),
                        probability=np.asarray([p["probability"] for p in evaluation["predictions"]]))
    manifest = {"run_id": run_id, "experiment_version": config["experiment_version"],
                "source_sha256": config["data"]["source_sha256"],
                "development_sha256": config["data"]["development_sha256"],
                "historical_holdout_sha256": config["data"]["historical_holdout_sha256"],
                "split_registry_identity": registry["identity"], "configuration_hash": digest(config),
                "seeds": config["seeds"], "environment_versions": environment_versions(),
                "framework_source_hashes": framework_hashes(),
                "candidate_registry": config["candidate_registry"], "selected": locked["selected"],
                "calibration": locked["calibration"], "policy": locked["policy"],
                "files": {name: file_hash(path) for name, path in paths.items()},
                "research_export_hashes": {}}
    _write_json(directory / "manifest.json", manifest)
    validate_run(directory, expected_config=config)
    return directory


def validate_run(directory: Path, expected_config: dict | None = None) -> dict:
    path = directory / "manifest.json"
    if not path.exists():
        raise ValueError("Run manifest missing")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    required = {"config.json", "splits.json", "evaluation.json", "model.joblib", "oof.npz"}
    if set(manifest.get("files", {})) != required:
        raise ValueError("Incomplete run files")
    if manifest.get("environment_versions") != environment_versions():
        raise ValueError("Run software environment mismatch")
    if manifest.get("framework_source_hashes") != framework_hashes():
        raise ValueError("Run framework source mismatch")
    for name, expected in manifest["files"].items():
        artifact = directory / name
        if not artifact.exists() or file_hash(artifact) != expected:
            raise ValueError(f"Corrupted or stale run artifact: {name}")
    config = json.loads((directory / "config.json").read_text(encoding="utf-8"))
    registry = json.loads((directory / "splits.json").read_text(encoding="utf-8"))
    evaluation = json.loads((directory / "evaluation.json").read_text(encoding="utf-8"))
    if digest(config) != manifest["configuration_hash"] or (expected_config is not None and digest(config) != digest(expected_config)):
        raise ValueError("Run configuration mismatch")
    if registry["identity"] != manifest["split_registry_identity"] or evaluation["split_registry_identity"] != registry["identity"]:
        raise ValueError("Run split registry mismatch")
    predictions = evaluation["predictions"]
    if len(predictions) != registry["n_rows"] * registry["repeats"]:
        raise ValueError("Run prediction coverage mismatch")
    for repeat in range(registry["repeats"]):
        rows = [p for p in predictions if p["repeat"] == repeat]
        if sorted(p["row_id"] for p in rows) != list(range(registry["n_rows"])):
            raise ValueError("Run prediction identity mismatch")
        expected = {i: fold["identity"] for fold in registry["outer"] if fold["repeat"] == repeat for i in fold["validation"]}
        if any(p["fold_identity"] != expected[p["row_id"]] for p in rows):
            raise ValueError("Run prediction fold mismatch")
    with np.load(directory / "oof.npz", allow_pickle=False) as oof:
        if (not np.array_equal(oof["row_id"], [p["row_id"] for p in predictions])
                or not np.array_equal(oof["repeat"], [p["repeat"] for p in predictions])
                or not np.array_equal(oof["fold_identity"], [p["fold_identity"] for p in predictions])
                or not np.array_equal(oof["y"], [p["y"] for p in predictions])
                or not np.allclose(oof["probability"], [p["probability"] for p in predictions])):
            raise ValueError("OOF and evaluation mismatch")
    return manifest


def load_run_model(directory: Path, expected_config: dict | None = None):
    validate_run(directory, expected_config)
    return joblib.load(directory / "model.joblib")
