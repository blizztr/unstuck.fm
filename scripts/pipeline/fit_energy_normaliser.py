"""
fit_energy_normaliser.py

Fits (learns) dataset-level normalisation parameters for Unstuck.fm energy features.

Purpose
- Compute per-dimension mean (mu) and standard deviation (sigma) across the dataset for:
  1) energy_vector.npy

Outputs
- data/features/global_energy_norm.json
    Contains mu/sigma vectors + dataset snapshot metadata for reproducible normalisation.
- data/eval_outputs/energy_sanity_check.txt
    Quick sanity check showing z-scored energy means/stds (should be ~0/~1).

Notes
- "Fit" here means estimating mu/sigma from the current dataset snapshot.
- These parameters are applied later to z-score energy vectors before similarity computation.
"""

import argparse
import csv
import json
import os
from datetime import datetime, timezone

import numpy as np


def load_vec(path: str) -> np.ndarray:
    v = np.load(path)
    return v.astype(np.float64)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="data/datasets/unstuck_dataset_snapshot_2026-03-04.csv")
    parser.add_argument("--energy_dim", type=int, default=5)
    args = parser.parse_args()

    features_root = os.path.join("data", "features")
    os.makedirs(features_root, exist_ok=True)
    os.makedirs(os.path.join("data", "eval_outputs"), exist_ok=True)

    energy_vectors = []

    with open(args.csv, "r", encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        for row in r:
            tid = (row.get("track_id") or "").strip()
            if not tid:
                continue

            energy_path = os.path.join(features_root, tid, "energy_vector.npy")
            if not os.path.exists(energy_path):
                continue

            energy_vectors.append(load_vec(energy_path))

    if not energy_vectors:
        raise RuntimeError("No energy vectors found. Check data/features/<track_id>/energy_vector.npy")

    X = np.vstack(energy_vectors)

    if X.shape[1] != args.energy_dim:
        raise RuntimeError(f"Energy dim mismatch: got {X.shape}, expected second dim {args.energy_dim}")

    mu = X.mean(axis=0)
    sigma = X.std(axis=0, ddof=0)

    # Avoid divide-by-zero
    sigma = np.where(sigma == 0, 1.0, sigma)

    norm = {
        "dataset_snapshot": os.path.basename(args.csv),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "n_tracks_used": int(X.shape[0]),
        "energy_dim": int(args.energy_dim),
        "energy_vector": {"mu": mu.tolist(), "sigma": sigma.tolist()},
    }

    out_json = os.path.join(features_root, "global_energy_norm.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(norm, f, indent=2)

    # Sanity check: z-scored vectors should be ~0 mean, ~1 std across dataset
    Z = (X - mu) / sigma
    z_mu = Z.mean(axis=0)
    z_sigma = Z.std(axis=0, ddof=0)

    check_path = os.path.join("data", "eval_outputs", "energy_sanity_check.txt")
    with open(check_path, "w", encoding="utf-8") as f:
        f.write(f"dataset_snapshot={norm['dataset_snapshot']}\n")
        f.write(f"n_tracks_used={norm['n_tracks_used']}\n")
        f.write(f"energy_dim={norm['energy_dim']}\n")
        f.write("zscore_mean_all=" + ",".join(f"{x:.4f}" for x in z_mu) + "\n")
        f.write("zscore_std_all=" + ",".join(f"{x:.4f}" for x in z_sigma) + "\n")

    print("Wrote:", out_json)
    print("Wrote:", check_path)
    print("Tracks used:", X.shape[0])
    print("Dims:", X.shape[1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())