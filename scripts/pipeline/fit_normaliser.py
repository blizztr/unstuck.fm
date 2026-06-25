"""
fit_normaliser.py

Fits (learns) dataset-level normalisation parameters for Unstuck.fm MFCC features.

Purpose
- Compute per-dimension mean (mu) and standard deviation (sigma) across the dataset for:
  1) mfcc_mean.npy
  2) mfcc_delta_mean.npy

Outputs
- data/features/global_norm.json
    Contains mu/sigma vectors + dataset snapshot metadata for reproducible normalisation.
- data/eval_outputs/normalisation_check.txt
    Quick sanity check showing z-scored MFCC means/stds (should be ~0/~1).

Notes
- "Fit" here means estimating mu/sigma from the current dataset snapshot.
- These parameters are applied later to z-score MFCC vectors before similarity computation.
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
    parser.add_argument("--n_mfcc", type=int, default=20)
    args = parser.parse_args()

    features_root = os.path.join("data", "features")
    os.makedirs(features_root, exist_ok=True)
    os.makedirs(os.path.join("data", "eval_outputs"), exist_ok=True)

    mfcc_means = []
    mfcc_deltas = []

    with open(args.csv, "r", encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        for row in r:
            tid = (row.get("track_id") or "").strip()
            if not tid:
                continue

            mean_path = os.path.join(features_root, tid, "mfcc_mean.npy")
            delta_path = os.path.join(features_root, tid, "mfcc_delta_mean.npy")
            if not (os.path.exists(mean_path) and os.path.exists(delta_path)):
                continue

            mfcc_means.append(load_vec(mean_path))
            mfcc_deltas.append(load_vec(delta_path))

    if not mfcc_means:
        raise RuntimeError("No MFCC vectors found. Check data/features/<track_id>/mfcc_mean.npy")

    X_mean = np.vstack(mfcc_means)
    X_delta = np.vstack(mfcc_deltas)

    if X_mean.shape[1] != args.n_mfcc or X_delta.shape[1] != args.n_mfcc:
        raise RuntimeError(f"MFCC dim mismatch: got mean {X_mean.shape}, delta {X_delta.shape}, expected {args.n_mfcc}")

    mean_mu = X_mean.mean(axis=0)
    mean_sigma = X_mean.std(axis=0, ddof=0)
    delta_mu = X_delta.mean(axis=0)
    delta_sigma = X_delta.std(axis=0, ddof=0)

    # Avoid divide-by-zero
    mean_sigma = np.where(mean_sigma == 0, 1.0, mean_sigma)
    delta_sigma = np.where(delta_sigma == 0, 1.0, delta_sigma)

    norm = {
        "dataset_snapshot": os.path.basename(args.csv),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "n_tracks_used": int(X_mean.shape[0]),
        "mfcc_dim": int(args.n_mfcc),
        "mfcc_mean": {"mu": mean_mu.tolist(), "sigma": mean_sigma.tolist()},
        "mfcc_delta_mean": {"mu": delta_mu.tolist(), "sigma": delta_sigma.tolist()},
    }

    out_json = os.path.join(features_root, "global_norm.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(norm, f, indent=2)

    # Sanity check: z-scored vectors should be ~0 mean, ~1 std across dataset
    Z = (X_mean - mean_mu) / mean_sigma
    z_mu = Z.mean(axis=0)
    z_sigma = Z.std(axis=0, ddof=0)

    check_path = os.path.join("data", "eval_outputs", "normalisation_check.txt")
    with open(check_path, "w", encoding="utf-8") as f:
        f.write(f"dataset_snapshot={norm['dataset_snapshot']}\n")
        f.write(f"n_tracks_used={norm['n_tracks_used']}\n")
        f.write(f"mfcc_dim={norm['mfcc_dim']}\n")
        f.write("zscore_mean_first5=" + ",".join(f"{x:.4f}" for x in z_mu[:5]) + "\n")
        f.write("zscore_std_first5=" + ",".join(f"{x:.4f}" for x in z_sigma[:5]) + "\n")

    print("Wrote:", out_json)
    print("Wrote:", check_path)
    print("Tracks used:", X_mean.shape[0])
    print("Dims:", X_mean.shape[1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())