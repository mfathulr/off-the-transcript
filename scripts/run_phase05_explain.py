from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.phase05.explain import ebm_reference, rf_permutation


def main():
    root = Path.cwd()
    directory = root / "experiments/v2/phase05a_evidence_001"
    directory.mkdir(parents=True, exist_ok=True)
    result = {"rf_permutation": rf_permutation(root), "ebm_reference": ebm_reference(root)}
    (directory / "explainability.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    rows = [r for r in result["rf_permutation"]["rows"] if not r["feature"].startswith("group_")]
    rows = sorted(rows, key=lambda r: r["ap_drop_mean"], reverse=True)
    fig, ax = plt.subplots(figsize=(8, 5))
    ordered = rows[::-1]
    ax.barh([r["feature"] for r in ordered], [r["ap_drop_mean"] for r in ordered], color="#214E44")
    ax.axvline(0, color="#666666", linewidth=1)
    ax.set_xlim(0, max(r["ap_drop_mean"] for r in ordered) * 1.15)
    for index, row in enumerate(ordered):
        ax.text(row["ap_drop_mean"] + .002, index, f"{row['ap_drop_mean']:.3f}", va="center", fontsize=8)
    ax.set_xlabel("Mean held-out AP drop after permutation")
    ax.set_title("RF candidate · held-out permutation · n=3,571")
    fig.tight_layout()
    fig.savefig(directory / "rf_heldout_permutation.png", dpi=160)
    plt.close(fig)
    print("Phase 05A explainability complete", flush=True)


if __name__ == "__main__":
    main()
