"""
candidate_leaderboard.py

Generate a top-10 candidate leaderboard for one current track using the same
hybrid scoring logic as Unstuck.fm.

Run example:
python scripts/evaluation/candidate_leaderboard.py --track-id 12345 --preset ambient --genre-control 35 --metadata 15 --timbre 55 --rhythm 20 --energy 10 --recent-ids 999,888,777
"""

import argparse
import csv
import json
import os
import random

import matplotlib.pyplot as plt

from backend.mir.normaliser import FeatureStore
from backend.similarity import (
    build_genre_tag_sets,
    build_genre_closeness_matrix,
    hybrid_similarity,
)

CSV_PATH = "data/datasets/unstuck_dataset_snapshot_2026-03-04.csv"
OUT_DIR = "data/eval_outputs"

FEATURE_STORE = FeatureStore()


def parse_tags(raw_tags: str) -> list[str]:
    if not raw_tags:
        return []
    return [tag.strip().lower() for tag in raw_tags.split(",") if tag.strip()]


def load_dataset_from_csv(csv_path: str) -> list[dict]:
    dataset = []
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            dataset.append(
                {
                    "track_id": (row.get("track_id") or "").strip(),
                    "title": (row.get("title") or "").strip(),
                    "artist": (row.get("artist") or "").strip(),
                    "genre": (row.get("genre") or "").strip().lower(),
                    "tags": parse_tags(row.get("tags", "")),
                }
            )
    return dataset


def choose_target_genre(dataset, current_track, user_selected_genre, similarity, seed):
    random.seed(seed)

    baseline_genre = user_selected_genre if user_selected_genre else current_track["genre"]
    stay_probability = similarity / 100.0
    did_stay = random.random() < stay_probability
    closeness_score = None

    if did_stay:
        return baseline_genre, baseline_genre, did_stay, closeness_score

    genre_tag_sets = build_genre_tag_sets(dataset)
    closeness_matrix = build_genre_closeness_matrix(genre_tag_sets)

    all_genres = list(genre_tag_sets.keys())
    drift_genres = [genre for genre in all_genres if genre != baseline_genre]

    if not drift_genres:
        return baseline_genre, baseline_genre, did_stay, closeness_score

    drift_weights = [
        closeness_matrix.get(baseline_genre, {}).get(genre, 0.0)
        for genre in drift_genres
    ]

    if sum(drift_weights) == 0:
        target_genre = random.choice(drift_genres)
    else:
        target_genre = random.choices(drift_genres, weights=drift_weights, k=1)[0]

    closeness_score = closeness_matrix.get(baseline_genre, {}).get(target_genre, None)
    return baseline_genre, target_genre, did_stay, closeness_score


def apply_recency_policy(score, candidate_id, recent_ids):
    HARD_BLOCK_WINDOW = 3
    RECENCY_DECAY_START = 3

    if candidate_id in recent_ids[:HARD_BLOCK_WINDOW]:
        return None, "hard_block"

    adjusted = score
    note = ""

    if candidate_id in recent_ids:
        position = recent_ids.index(candidate_id)
        if position >= RECENCY_DECAY_START:
            decay = max(0.3, 1 - (position * 0.1))
            adjusted *= decay
            note = f"decay_{decay:.2f}"

    return adjusted, note


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--track-id", required=True)
    parser.add_argument("--preset", default="")
    parser.add_argument("--genre-control", type=float, default=50.0)
    parser.add_argument("--metadata", type=float, default=25.0)
    parser.add_argument("--timbre", type=float, default=35.0)
    parser.add_argument("--rhythm", type=float, default=20.0)
    parser.add_argument("--energy", type=float, default=20.0)
    parser.add_argument("--recent-ids", default="")
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)

    dataset = load_dataset_from_csv(CSV_PATH)
    current_track = next((t for t in dataset if t["track_id"] == args.track_id), None)
    if current_track is None:
        raise ValueError(f"track_id '{args.track_id}' not found")

    preset = args.preset.strip().lower() if args.preset.strip() else None
    recent_ids = [x.strip() for x in args.recent_ids.split(",") if x.strip()]

    weights = {
        "metadata": args.metadata,
        "timbre": args.timbre,
        "rhythm": args.rhythm,
        "energy": args.energy,
    }

    baseline_genre, target_genre, did_stay, closeness_score = choose_target_genre(
        dataset=dataset,
        current_track=current_track,
        user_selected_genre=preset,
        similarity=args.genre_control,
        seed=args.seed,
    )

    candidates = [
        track for track in dataset
        if track["genre"] == target_genre and track["track_id"] != current_track["track_id"]
    ]

    if not candidates:
        candidates = [track for track in dataset if track["track_id"] != current_track["track_id"]]

    current_features = FEATURE_STORE.load_track_features(current_track["track_id"])
    ranked_rows = []

    for candidate in candidates:
        candidate_features = FEATURE_STORE.load_track_features(candidate["track_id"])

        hybrid_score_raw, breakdown = hybrid_similarity(
            current_track,
            candidate,
            current_features,
            candidate_features,
            weights=weights,
        )

        hybrid_score_final, recency_note = apply_recency_policy(
            hybrid_score_raw,
            candidate["track_id"],
            recent_ids,
        )

        if hybrid_score_final is None:
            continue

        ranked_rows.append(
            {
                "track_id": candidate["track_id"],
                "title": candidate["title"],
                "artist": candidate["artist"],
                "genre": candidate["genre"],
                "metadata_score": round(breakdown["metadata"], 6),
                "timbre_score": round(breakdown["timbre"], 6),
                "rhythm_score": round(breakdown["rhythm"], 6),
                "energy_score": round(breakdown["energy"], 6),
                "weight_metadata": round(breakdown["weights"]["metadata"], 6),
                "weight_timbre": round(breakdown["weights"]["timbre"], 6),
                "weight_rhythm": round(breakdown["weights"]["rhythm"], 6),
                "weight_energy": round(breakdown["weights"]["energy"], 6),
                "contrib_metadata": round(breakdown["contributions"]["metadata"], 6),
                "contrib_timbre": round(breakdown["contributions"]["timbre"], 6),
                "contrib_rhythm": round(breakdown["contributions"]["rhythm"], 6),
                "contrib_energy": round(breakdown["contributions"]["energy"], 6),
                "hybrid_score_raw": round(hybrid_score_raw, 6),
                "hybrid_score_final": round(hybrid_score_final, 6),
                "recency_note": recency_note,
            }
        )

    ranked_rows.sort(key=lambda row: row["hybrid_score_final"], reverse=True)
    top_rows = ranked_rows[:10]

    if not top_rows:
        raise ValueError("No candidates available after filtering.")

    safe_id = current_track["track_id"]

    csv_path = os.path.join(OUT_DIR, f"candidate_leaderboard_{safe_id}.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(top_rows[0].keys()))
        writer.writeheader()
        writer.writerows(top_rows)

    json_path = os.path.join(OUT_DIR, f"candidate_context_{safe_id}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "current_track_id": current_track["track_id"],
                "current_title": current_track["title"],
                "current_artist": current_track["artist"],
                "current_genre": current_track["genre"],
                "baseline_genre": baseline_genre,
                "target_genre": target_genre,
                "did_stay": did_stay,
                "closeness_score": closeness_score,
                "genre_control": args.genre_control,
                "weights": weights,
                "recent_ids": recent_ids,
                "seed": args.seed,
            },
            f,
            indent=2,
        )

    labels = [f"{row['title'][:24]}" for row in top_rows]
    scores = [row["hybrid_score_final"] for row in top_rows]

    plt.figure(figsize=(11, 6))
    plt.barh(labels[::-1], scores[::-1])
    plt.xlabel("Final hybrid score")
    plt.ylabel("Candidate track")
    plt.title(f"Top 10 candidates for current track: {current_track['title']}")
    plt.tight_layout()

    png_path = os.path.join(OUT_DIR, f"candidate_leaderboard_{safe_id}.png")
    plt.savefig(png_path, dpi=220)
    plt.close()

    print("Saved:")
    print(csv_path)
    print(json_path)
    print(png_path)
    print("\nTop 10:")
    for i, row in enumerate(top_rows, start=1):
        print(
            f"{i:02d}. {row['title']} | "
            f"meta={row['metadata_score']:.3f} "
            f"timbre={row['timbre_score']:.3f} "
            f"rhythm={row['rhythm_score']:.3f} "
            f"energy={row['energy_score']:.3f} "
            f"final={row['hybrid_score_final']:.3f}"
        )


if __name__ == "__main__":
    main()