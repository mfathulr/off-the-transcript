from __future__ import annotations

import hashlib

import numpy as np
from sklearn.model_selection import StratifiedKFold, StratifiedGroupKFold

from .config import digest


def _fold(train: np.ndarray, validation: np.ndarray, repeat: int, number: int) -> dict:
    train_ids = sorted(map(int, train))
    validation_ids = sorted(map(int, validation))
    if set(train_ids) & set(validation_ids):
        raise ValueError("Training and validation overlap")
    identity = digest({"repeat": repeat, "fold": number, "train": train_ids, "validation": validation_ids})
    return {"repeat": repeat, "fold": number, "train": train_ids, "validation": validation_ids, "identity": identity}


def build_registry(y, outer_folds: int, inner_folds: int, outer_seed: int, inner_seed: int, repeats: int = 1) -> dict:
    labels = np.asarray(y, dtype=int)
    if set(labels) != {0, 1}:
        raise ValueError("Both classes required")
    ids = np.arange(len(labels))
    outer = []
    for repeat in range(repeats):
        outer_cv = StratifiedKFold(outer_folds, shuffle=True, random_state=outer_seed + repeat)
        for number, (training, validation) in enumerate(outer_cv.split(ids, labels)):
            fold = _fold(training, validation, repeat, number)
            local = np.asarray(fold["train"])
            inner_cv = StratifiedKFold(inner_folds, shuffle=True, random_state=inner_seed + repeat * 100 + number)
            fold["inner"] = [_fold(local[a], local[b], repeat, j) for j, (a, b) in enumerate(inner_cv.split(local, labels[local]))]
            outer.append(fold)
    for repeat in range(repeats):
        covered = [i for fold in outer if fold["repeat"] == repeat for i in fold["validation"]]
        if sorted(covered) != ids.tolist():
            raise ValueError("Every row must receive exactly one outer prediction per repeat")
    registry = {"n_rows": len(labels), "label_sha256": hashlib.sha256(labels.tobytes()).hexdigest(),
                "strategy": "individual_stratified", "outer_folds": outer_folds, "inner_folds": inner_folds,
                "repeats": repeats, "outer_seed": outer_seed, "inner_seed": inner_seed, "outer": outer}
    registry["identity"] = digest(registry)
    return registry


def verify_registry(registry: dict, y) -> None:
    labels = np.asarray(y, dtype=int)
    if len(labels) != registry["n_rows"] or hashlib.sha256(labels.tobytes()).hexdigest() != registry["label_sha256"]:
        raise ValueError("Registry label identity mismatch")
    body = {k: v for k, v in registry.items() if k != "identity"}
    if digest(body) != registry["identity"]:
        raise ValueError("Split registry hash mismatch")
    ids = list(range(len(labels)))
    for repeat in range(registry["repeats"]):
        folds = [f for f in registry["outer"] if f["repeat"] == repeat]
        if sorted(i for f in folds for i in f["validation"]) != ids:
            raise ValueError("Outer prediction coverage mismatch")
        for fold in folds:
            if _fold(np.asarray(fold["train"]), np.asarray(fold["validation"]), repeat, fold["fold"])["identity"] != fold["identity"]:
                raise ValueError("Outer fold identity mismatch")
            if set(fold["train"]) & set(fold["validation"]):
                raise ValueError("Outer fold overlap")
            for inner in fold["inner"]:
                if _fold(np.asarray(inner["train"]), np.asarray(inner["validation"]), repeat, inner["fold"])["identity"] != inner["identity"]:
                    raise ValueError("Inner fold identity mismatch")
                if set(inner["train"] + inner["validation"]) != set(fold["train"]):
                    raise ValueError("Inner fold does not partition outer training")


def profile_grouped_sensitivity_splits(X, y, predictors: list[str], folds: int = 5, seed: int = 42):
    groups = np.asarray(X[predictors].astype(str).agg("\x1f".join, axis=1))
    cv = StratifiedGroupKFold(n_splits=folds, shuffle=True, random_state=seed)
    return [_fold(train, validation, 0, number) for number, (train, validation) in enumerate(cv.split(X, y, groups))]


def assert_matching_folds(left: list[str], right: list[str]) -> None:
    if left != right or len(left) != len(set(left)):
        raise ValueError("Incompatible fold identities")
