import requests
import csv
import time
from collections import Counter
import math
import os

# ------------------------------------------------------------
# CONFIGURATION
# ------------------------------------------------------------

API_BASE = "http://127.0.0.1:5000/api"

# How many times to sample next-track per seed track
SAMPLES = 50

# Evaluation points
SIMILARITY_VALUES = [100, 50, 0]

K = 5   # Precision@K, nDCG@K

# Hard-coded closeness matrix
CLOSENESS = {
    "ambient":      {"ambient":1.0,"house":0.1125,"folk":0.1039,"rock":0.1268,"jazz":0.1415,"electronic":0.1765,"drum and bass":0.1563,"techno":0.1061},
    "house":        {"ambient":0.1125,"house":1.0,"folk":0.12,"rock":0.0972,"jazz":0.0811,"electronic":0.125,"drum and bass":0.1231,"techno":0.1429},
    "folk":         {"ambient":0.1039,"house":0.12,"folk":1.0,"rock":0.25,"jazz":0.1048,"electronic":0.0556,"drum and bass":0.0147,"techno":0.0},
    "rock":         {"ambient":0.1268,"house":0.0972,"folk":0.25,"rock":1.0,"jazz":0.0990,"electronic":0.1111,"drum and bass":0.0492,"techno":0.0328},
    "jazz":         {"ambient":0.1415,"house":0.0811,"folk":0.1048,"rock":0.0990,"jazz":1.0,"electronic":0.0650,"drum and bass":0.05,"techno":0.04},
    "electronic":   {"ambient":0.1765,"house":0.125,"folk":0.0556,"rock":0.1111,"jazz":0.0650,"electronic":1.0,"drum and bass":0.2537,"techno":0.1216},
    "drum and bass":{"ambient":0.1563,"house":0.1231,"folk":0.0147,"rock":0.0492,"jazz":0.05,"electronic":0.2537,"drum and bass":1.0,"techno":0.1633},
    "techno":       {"ambient":0.1061,"house":0.1429,"folk":0.0,"rock":0.0328,"jazz":0.04,"electronic":0.1216,"drum and bass":0.1633,"techno":1.0},
}


# ------------------------------------------------------------
# Utility functions
# ------------------------------------------------------------

def dcg(scores):
    """Compute Discounted Cumulative Gain."""
    return sum(rel / math.log2(idx + 2) for idx, rel in enumerate(scores))

def ndcg_at_k(relevance_scores, k):
    """Compute nDCG@K from true relevance scores."""
    ideal = sorted(relevance_scores, reverse=True)
    ideal_dcg = dcg(ideal[:k])
    if ideal_dcg == 0:
        return 0.0
    return dcg(relevance_scores[:k]) / ideal_dcg


# ------------------------------------------------------------
# Step 1: Load all tracks from /api/tracks
# ------------------------------------------------------------

def load_all_tracks():
    print("Loading dataset from backend...")
    r = requests.get(f"{API_BASE}/tracks")
    tracks = r.json()
    print(f"Loaded {len(tracks)} tracks.")
    return tracks


# ------------------------------------------------------------
# Step 2: Evaluate a single seed track under a fixed similarity S
# ------------------------------------------------------------

def evaluate_seed(seed_track, similarity):
    seed_id = seed_track["track_id"]
    seed_genre = seed_track["genre"]

    print(f"  → Evaluating seed {seed_id} ({seed_genre}), S={similarity}")

    freq = Counter()

    for _ in range(SAMPLES):
        url = f"{API_BASE}/next_track?current_id={seed_id}&similarity={similarity}"
        r = requests.get(url).json()
        returned = r["track"]
        freq[ returned["track_id"] ] += 1

        time.sleep(0.01)  # tiny delay to avoid spam bursts

    # Convert frequency counts into a ranked list
    ranked_ids = [tid for tid, _ in freq.most_common()]

    return freq, ranked_ids


# ------------------------------------------------------------
# Step 3: Compute metrics for a seed track
# ------------------------------------------------------------

def compute_metrics(seed_track, ranked_ids, all_tracks):
    seed_genre = seed_track["genre"]

    ranked_tracks = [next(t for t in all_tracks if t["track_id"] == tid)
                     for tid in ranked_ids]

    # ---- Precision@5 ----
    top_k = ranked_tracks[:K]
    correct = sum(1 for t in top_k if t["genre"] == seed_genre)
    precision = correct / K

    # ---- nDCG@5 ----
    relevance = []
    for t in top_k:
        g = t["genre"]
        relevance.append( CLOSENESS[seed_genre][g] )

    ndcg = ndcg_at_k(relevance, K)

    return precision, ndcg


# ------------------------------------------------------------
# Step 4: Run evaluation for all tracks across all S values
# ------------------------------------------------------------

def run_evaluation():
    all_tracks = load_all_tracks()

    # Create CSV output file
    csv_file = os.path.join("data", "eval_outputs", "evaluation_results.csv")
    os.makedirs(os.path.join("data", "eval_outputs"), exist_ok=True)
    f = open(csv_file, "w", newline="", encoding="utf-8")
    writer = csv.writer(f)
    writer.writerow(["seed_id","seed_genre","S","precision@5","nDCG@5"])

    # Summary for printing
    summary = []

    for seed in all_tracks:
        for S in SIMILARITY_VALUES:

            freq, ranking = evaluate_seed(seed, S)
            precision, ndcg = compute_metrics(seed, ranking, all_tracks)

            writer.writerow([seed["track_id"], seed["genre"], S, precision, ndcg])
            summary.append((seed["genre"], S, precision, ndcg))

    f.close()
    print(f"\nSaved CSV → {csv_file}\n")

    # Print clean summary grouped by S
    print("=== SUMMARY BY SIMILARITY ===")
    for S in SIMILARITY_VALUES:
        results = [r for r in summary if r[1] == S]
        avg_prec = sum(r[2] for r in results) / len(results)
        avg_ndcg = sum(r[3] for r in results) / len(results)

        print(f"\nS = {S}")
        print(f"  Avg Precision@5 = {avg_prec:.3f}")
        print(f"  Avg nDCG@5      = {avg_ndcg:.3f}")

    print("\nDone.")


# ------------------------------------------------------------
# Entry point
# ------------------------------------------------------------

if __name__ == "__main__":
    print("\n=== UNSTUCK.FM EVALUATION SCRIPT ===\n")
    run_evaluation()
