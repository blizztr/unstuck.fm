"""
plot_mfcc_pca.py

Generates a PCA "music map" from z-scored MFCC mean vectors.

Inputs:
- data/datasets/unstuck_dataset_snapshot_2026-03-04.csv
- data/features/<track_id>/mfcc_mean.npy
- data/features/global_norm.json

Outputs:
- data/eval_outputs/mfcc_pca.png
"""

import csv
import json
import os

import numpy as np
import matplotlib.pyplot as plt
from sklearn.decomposition import PCA

CSV_PATH = "data/datasets/unstuck_dataset_snapshot_2026-03-04.csv"
NORM_PATH = "data/features/global_norm.json"
OUT_PATH = "data/eval_outputs/mfcc_pca.png"


def load_all_mfcc_means():
    tids, rows = [], []
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        for row in r:
            tid = (row.get("track_id") or "").strip()
            p = os.path.join("data", "features", tid, "mfcc_mean.npy")
            if tid and os.path.exists(p):
                tids.append(tid)
                rows.append(np.load(p))
    if not rows:
        raise RuntimeError("No mfcc_mean.npy files found. Check data/features/<track_id>/mfcc_mean.npy")
    return tids, np.vstack(rows)


def main():
    os.makedirs("data/eval_outputs", exist_ok=True)

    tids, X = load_all_mfcc_means()

    norm = json.load(open(NORM_PATH, encoding="utf-8"))
    mu = np.array(norm["mfcc_mean"]["mu"], dtype=np.float64)
    sigma = np.array(norm["mfcc_mean"]["sigma"], dtype=np.float64)

    Z = (X - mu) / sigma

    pca = PCA(n_components=2, random_state=0)
    P = pca.fit_transform(Z)

    plt.figure()
    plt.scatter(P[:, 0], P[:, 1], s=12)
    plt.title(f"PCA of z-scored MFCC mean vectors (n={len(tids)})")
    plt.xlabel("PC1")
    plt.ylabel("PC2")
    plt.tight_layout()
    plt.savefig(OUT_PATH, dpi=200)
    plt.show()

    print("Saved:", OUT_PATH)
    print("Explained variance ratio:", pca.explained_variance_ratio_)


if __name__ == "__main__":
    main()