"""
plot_genre_closeness.py

Visualises the genre-to-genre closeness matrix used by the Stage 2 drift logic
in Unstuck.fm.

What this script produces:
1. A heatmap of the full genre closeness matrix
2. A CSV copy of the matrix for spreadsheet / appendix use
3. A bar chart showing drift weights from one chosen baseline genre

Why this matters:
These values are not decorative. They are the actual genre-level values used
when the recommender decides to drift away from the baseline genre.
"""

import argparse
import csv
import os
from collections import defaultdict

import matplotlib.pyplot as plt
import numpy as np


def parse_tags(raw_tags: str) -> list[str]:
    """
    Parse the dataset's comma-separated tags field into a clean lowercase list.
    """
    if not raw_tags:
        return []

    return [
        tag.strip().lower()
        for tag in raw_tags.split(",")
        if tag.strip()
    ]


def load_dataset_rows(csv_path: str) -> list[dict]:
    """
    Load rows from the curated CSV snapshot.
    """
    rows = []
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def build_genre_tag_sets(rows: list[dict]) -> dict[str, set[str]]:
    """
    Build the same genre -> tag-set mapping used by the recommender logic.
    """
    genre_tags = defaultdict(set)

    for row in rows:
        genre = (row.get("genre") or "").strip().lower()
        if not genre:
            continue

        tags = parse_tags(row.get("tags", ""))
        for tag in tags:
            genre_tags[genre].add(tag)

    return dict(genre_tags)


def compute_jaccard(set_a: set[str], set_b: set[str]) -> float:
    """
    Compute Jaccard similarity between two tag sets.
    """
    if not set_a and not set_b:
        return 0.0

    union = set_a | set_b
    if not union:
        return 0.0

    return len(set_a & set_b) / len(union)


def build_genre_closeness_matrix(genre_tags: dict[str, set[str]]) -> tuple[list[str], np.ndarray]:
    """
    Build a square closeness matrix ordered by sorted genre name.
    """
    genres = sorted(genre_tags.keys())
    n = len(genres)
    matrix = np.zeros((n, n), dtype=np.float64)

    for i, g1 in enumerate(genres):
        for j, g2 in enumerate(genres):
            if g1 == g2:
                matrix[i, j] = 1.0
            else:
                matrix[i, j] = compute_jaccard(genre_tags[g1], genre_tags[g2])

    return genres, matrix


def save_matrix_csv(genres: list[str], matrix: np.ndarray, out_csv: str) -> None:
    """
    Save the closeness matrix to CSV for spreadsheet use.
    """
    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["genre"] + genres)

        for i, genre in enumerate(genres):
            writer.writerow([genre] + [f"{value:.6f}" for value in matrix[i]])


def plot_heatmap(genres: list[str], matrix: np.ndarray, out_png: str) -> None:
    """
    Plot a readable heatmap of the full closeness matrix.
    """
    plt.figure(figsize=(9, 7))
    im = plt.imshow(matrix, aspect="auto")

    plt.xticks(range(len(genres)), genres, rotation=45, ha="right")
    plt.yticks(range(len(genres)), genres)

    plt.title("Genre Closeness Matrix\nJaccard overlap of aggregated genre tag vocabularies")
    plt.xlabel("Target genre")
    plt.ylabel("Baseline genre")

    cbar = plt.colorbar(im)
    cbar.set_label("Jaccard similarity")

    for i in range(len(genres)):
        for j in range(len(genres)):
            plt.text(j, i, f"{matrix[i, j]:.2f}", ha="center", va="center", fontsize=8)

    plt.tight_layout()
    plt.savefig(out_png, dpi=220)
    plt.close()


def plot_drift_distribution(
    genres: list[str],
    matrix: np.ndarray,
    baseline_genre: str,
    out_png: str
) -> None:
    """
    Plot only the outbound drift weights for one baseline genre.

    This is useful in the video because it answers:
    'If the system drifts away from ambient, where is it most likely to go?'
    """
    if baseline_genre not in genres:
        raise ValueError(f"Baseline genre '{baseline_genre}' not found. Available: {genres}")

    idx = genres.index(baseline_genre)

    target_genres = []
    weights = []

    for j, genre in enumerate(genres):
        if genre == baseline_genre:
            continue
        target_genres.append(genre)
        weights.append(float(matrix[idx, j]))

    plt.figure(figsize=(9, 5))
    plt.bar(target_genres, weights)
    plt.title(f"Drift weights from baseline genre: {baseline_genre}")
    plt.xlabel("Drift target genre")
    plt.ylabel("Jaccard closeness weight")
    plt.xticks(rotation=35, ha="right")
    plt.tight_layout()
    plt.savefig(out_png, dpi=220)
    plt.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--csv",
        default="data/datasets/unstuck_dataset_snapshot_2026-03-04.csv",
        help="Path to the curated dataset CSV"
    )
    parser.add_argument(
        "--baseline",
        default="ambient",
        help="Genre to use for the drift distribution chart"
    )
    parser.add_argument(
        "--outdir",
        default="data/eval_outputs",
        help="Directory where plots and CSV should be saved"
    )
    args = parser.parse_args()

    os.makedirs(args.outdir, exist_ok=True)

    rows = load_dataset_rows(args.csv)
    genre_tags = build_genre_tag_sets(rows)
    genres, matrix = build_genre_closeness_matrix(genre_tags)

    heatmap_path = os.path.join(args.outdir, "genre_closeness_heatmap.png")
    matrix_csv_path = os.path.join(args.outdir, "genre_closeness_matrix.csv")
    drift_path = os.path.join(args.outdir, f"drift_distribution_{args.baseline}.png")

    save_matrix_csv(genres, matrix, matrix_csv_path)
    plot_heatmap(genres, matrix, heatmap_path)
    plot_drift_distribution(genres, matrix, args.baseline.lower(), drift_path)

    print("Saved:")
    print(" ", heatmap_path)
    print(" ", matrix_csv_path)
    print(" ", drift_path)

    print("\nTop cross-genre links:")
    pairs = []
    for i, g1 in enumerate(genres):
        for j, g2 in enumerate(genres):
            if i != j:
                pairs.append((g1, g2, float(matrix[i, j])))

    pairs.sort(key=lambda x: x[2], reverse=True)
    for g1, g2, score in pairs[:12]:
        print(f"{g1:15s} -> {g2:15s} : {score:.4f}")


if __name__ == "__main__":
    main()