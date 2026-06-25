"""
plot_mfcc_pca_by_genre.py

PCA "music map" with points coloured by genre.

Inputs:
- data/datasets/unstuck_dataset_snapshot_2026-03-04.csv
- data/features/<track_id>/mfcc_mean.npy
- data/features/global_norm.json

Outputs:
- data/eval_outputs/mfcc_pca_by_genre.png
"""

import csv
import json
import os

import numpy as np
import matplotlib.pyplot as plt
from sklearn.decomposition import PCA

CSV_PATH = "data/datasets/unstuck_dataset_snapshot_2026-03-04.csv"
NORM_PATH = "data/features/global_norm.json"
OUT_PATH = "data/eval_outputs/mfcc_pca_by_genre.png"


def load_mfcc_and_genres():
    tids, genres, rows = [], [], []
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        for row in r:
            tid = (row.get("track_id") or "").strip()
            genre = (row.get("genre") or "").strip().lower()
            p = os.path.join("data", "features", tid, "mfcc_mean.npy")
            if tid and genre and os.path.exists(p):
                tids.append(tid)
                genres.append(genre)
                rows.append(np.load(p))
    if not rows:
        raise RuntimeError("No mfcc_mean.npy files found.")
    return tids, genres, np.vstack(rows)


def main():
    os.makedirs("data/eval_outputs", exist_ok=True)

    tids, genres, X = load_mfcc_and_genres()

    norm = json.load(open(NORM_PATH, encoding="utf-8"))
    mu = np.array(norm["mfcc_mean"]["mu"], dtype=np.float64)
    sigma = np.array(norm["mfcc_mean"]["sigma"], dtype=np.float64)
    Z = (X - mu) / sigma

    pca = PCA(n_components=2, random_state=0)
    P = pca.fit_transform(Z)

    # Assign each genre an integer colour index
    unique_genres = sorted(set(genres))
    genre_to_idx = {g: i for i, g in enumerate(unique_genres)}
    c = [genre_to_idx[g] for g in genres]

    plt.figure()
    sc = plt.scatter(P[:, 0], P[:, 1], c=c, s=12)
    plt.title(f"PCA of z-scored MFCC mean vectors by genre (n={len(tids)})")
    plt.xlabel("PC1")
    plt.ylabel("PC2")


    cbar = plt.colorbar(sc, ticks=range(len(unique_genres)))
    cbar.ax.set_yticklabels(unique_genres)
    cbar.set_label("genre")

    plt.tight_layout()
    plt.savefig(OUT_PATH, dpi=200)
    plt.show()

    print("Saved:", OUT_PATH)
    print("Explained variance ratio:", pca.explained_variance_ratio_)
    print("Genres:", ", ".join(unique_genres))


if __name__ == "__main__":
    main()