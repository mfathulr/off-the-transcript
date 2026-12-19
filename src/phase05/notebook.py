from __future__ import annotations

import hashlib
import json
from pathlib import Path


def load_observatory(start: Path | None = None) -> dict:
    current = (start or Path.cwd()).resolve()
    for root in (current, *current.parents):
        path = root / "data/research/v2_observatory.json"
        manifest_path = root / "data/research/v2_observatory.manifest.json"
        if path.exists() and manifest_path.exists():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["export_sha256"]:
                raise ValueError("Research export hash mismatch")
            export = json.loads(path.read_text(encoding="utf-8"))
            if export["schema_version"] != manifest["schema_version"]:
                raise ValueError("Research export version mismatch")
            return export
    raise FileNotFoundError("Run from the repository or a notebook below it; v2 research export missing")
