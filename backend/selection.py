"""
selection.py
Recommendation logic for Unstuck.fm.

Implements:
 - choose_first_track()
 - choose_next_track()

The Two-Stage Genre Similarity Model:
  Stage 1: stay vs drift (probability from similarity slider)
  Stage 2: weighted drift using genre closeness matrix

Hybrid Baseline Rule:
    - If the user selected a preset genre, the baseline genre is that genre.
    - Otherwise, the baseline genre is the genre of the current track.

Current baseline architecture:
    1. Use the two-stage genre model to determine the target genre.
    2. Rank candidate tracks within that target genre using the
       hybrid similarity function.
    3. Apply recency-aware repetition control so recently played tracks are either excluded or score-penalised.
"""

import random

from mir.normaliser import FeatureStore
from similarity import (
    build_genre_tag_sets,
    build_genre_closeness_matrix,
    hybrid_similarity,
)


# Shared feature store instance.
# This allows track-level MIR features to be cached across recommendation calls.
FEATURE_STORE = FeatureStore()


def choose_first_track(dataset, genre, similarity):
    """
    Select the first track of a listening session.

    Rules:
    - If the user selected a preset genre, choose a random track from that genre.
    - Otherwise, choose a random track from the full dataset.

    The similarity argument is accepted for API consistency, although it does
    not influence first-track selection.
    """
    if genre:
        candidates = [track for track in dataset if track["genre"] == genre]
        if candidates:
            return random.choice(candidates)

    return random.choice(dataset)


def choose_next_track(
    dataset, 
    current_id, 
    user_selected_genre, 
    similarity, 
    recent_ids=None,
    weights=None,
    surprise=False,
):



    """
    Select the next track using a two-stage genre policy followed by
    hybrid candidate ranking and recency-aware repetition control.

    Stage 1:
        Decide whether to stay in the baseline genre or drift away from it.

    Stage 2:
        If drifting, choose the next genre using the genre closeness matrix.

    Final ranking:
        Score all candidate tracks within the target genre using the hybrid
        similarity model, then apply recency-aware repetition control.
        Very recent tracks are excluded, while slightly older recent tracks
        receive a score penalty to reduce short recommendation loops.

    Args:
        dataset (list[dict]): Track records loaded from dataset.json.
        current_id (str): track_id of the currently playing track.
        user_selected_genre (str | None): Genre preset selected by the user.
        similarity (int | float): Slider value in the range 0-100 used as
            the stay-probability control.
        recent_ids (list[str] | None): recently played track IDs ordered
            from most recent to older. Used to reduce repetition and
            discourage short recommendation cycles.

    Returns:
        tuple:
            - next_track (dict): chosen candidate track
            - explanation (dict): explanation payload for the frontend
    """

    if recent_ids is None:
        recent_ids = []

    if weights is None:
        weights = {
            "metadata": 25,
            "timbre": 35,
            "rhythm": 20,
            "energy": 20,
        }
    raw_slider_inputs = {
        "metadata": float(weights.get("metadata", 0.0)),
        "timbre": float(weights.get("timbre", 0.0)),
        "rhythm": float(weights.get("rhythm", 0.0)),
        "energy": float(weights.get("energy", 0.0)),
    }


    stay_probability = similarity / 100.0

    # ------------------------------------------------------------
    # 1. Locate the current track
    # ------------------------------------------------------------
    current_track = next((track for track in dataset if track["track_id"] == current_id), None)

    if current_track is None:
        raise ValueError(f"Current track_id '{current_id}' was not found in the dataset.")

    current_genre = current_track["genre"]

    # ------------------------------------------------------------
    # 2. Determine the baseline genre
    # ------------------------------------------------------------
    # If the user selected a preset genre, use it as the structural baseline.
    # Otherwise, continue from the genre of the current track.
    baseline_genre = user_selected_genre if user_selected_genre else current_genre

    # ------------------------------------------------------------
    # 3. Stage 1: stay or drift
    # ------------------------------------------------------------
    did_stay = random.random() < stay_probability
    closeness_score = None

    if did_stay:
        target_genre = baseline_genre
    else:
        genre_tag_sets = build_genre_tag_sets(dataset)
        closeness_matrix = build_genre_closeness_matrix(genre_tag_sets)

        all_genres = list(genre_tag_sets.keys())
        drift_genres = [genre for genre in all_genres if genre != baseline_genre]

        # If there are no alternative genres, remain in the baseline genre.
        if not drift_genres:
            target_genre = baseline_genre
        else:
            drift_weights = [
                closeness_matrix.get(baseline_genre, {}).get(genre, 0.0)
                for genre in drift_genres
            ]

            # If all closeness values are zero, drift uniformly at random.
            if sum(drift_weights) == 0:
                target_genre = random.choice(drift_genres)
            else:
                target_genre = random.choices(drift_genres, weights=drift_weights, k=1)[0]

            closeness_score = closeness_matrix.get(baseline_genre, {}).get(target_genre, None)

    # ------------------------------------------------------------
    # 4. Build the candidate set
    # ------------------------------------------------------------
    candidates = [
        track for track in dataset
        if track["genre"] == target_genre and track["track_id"] != current_id
    ]

    # Fallback: if the target genre produces no candidates, consider all
    # other tracks in the dataset.
    if not candidates:
        candidates = [track for track in dataset if track["track_id"] != current_id]

    # Defensive fallback: if the dataset contains only one track, return
    # the current track along with a minimal explanation.
    if not candidates:
        explanation = {
            "reason": "single_track_fallback",
            "baseline_genre": baseline_genre,
            "stay_probability": stay_probability,
            "did_stay": did_stay,
            "target_genre": target_genre,
            "closeness_score": closeness_score,
            "hybrid_score": None,

            "raw_slider_inputs": raw_slider_inputs,
            "normalised_weights": {},
            "score_breakdown": {
                "metadata": None,
                "timbre": None,
                "rhythm": None,
                "energy": None,
            },
            "contributions": {
                "metadata": None,
                "timbre": None,
                "rhythm": None,
                "energy": None,
            },

            "surprise_used": bool(surprise),
        }

        return current_track, explanation

    # The recency-aware layer reduces circular recommendation behaviour.
    # Immediate repeats are blocked outright, while slightly older recent
    # tracks remain eligible but receive a score penalty.
    # ------------------------------------------------------------
    # Recency policy configuration
    # ------------------------------------------------------------
    HARD_BLOCK_WINDOW = 3      # Do not recommend the last 3 tracks
    RECENCY_DECAY_START = 3    # Begin soft penalty after this point

    # ------------------------------------------------------------
    # 5. Rank candidates using hybrid similarity
    # ------------------------------------------------------------
    current_features = FEATURE_STORE.load_track_features(current_track["track_id"])
    scored_candidates = []

    for candidate in candidates:

        candidate_id = candidate["track_id"]

        # ------------------------------------------------------------
        # Hard block extremely recent tracks
        # ------------------------------------------------------------
        if candidate_id in recent_ids[:HARD_BLOCK_WINDOW]:
            continue

        candidate_features = FEATURE_STORE.load_track_features(candidate_id)

        hybrid_score, score_breakdown = hybrid_similarity(
            current_track,
            candidate,
            current_features,
            candidate_features,
            weights=weights,
        )

        # ------------------------------------------------------------
        # Apply recency decay penalty
        # ------------------------------------------------------------
        if candidate_id in recent_ids:
            position = recent_ids.index(candidate_id)

            if position >= RECENCY_DECAY_START:
                # Older items get weaker penalty
                decay = max(0.3, 1 - (position * 0.1))
                hybrid_score *= decay

        scored_candidates.append({
            "track": candidate,
            "score": hybrid_score,
            "breakdown": score_breakdown,
        })

    # Defensive fallback: if every candidate was filtered out by recency,
    # fall back to the original candidate list without recency blocking.
    if not scored_candidates:
        for candidate in candidates:
            candidate_features = FEATURE_STORE.load_track_features(candidate["track_id"])

            hybrid_score, score_breakdown = hybrid_similarity(
                current_track,
                candidate,
                current_features,
                candidate_features,
                weights=weights,
            )

            scored_candidates.append({
                "track": candidate,
                "score": hybrid_score,
                "breakdown": score_breakdown,
            })

    # Sort candidates from highest similarity score to lowest.
    scored_candidates.sort(key=lambda item: item["score"], reverse=True)

    # Surprise mode keeps the same ranking logic but samples more
    # adventurously from the strongest candidates rather than always
    # selecting the top-ranked result.
    if surprise:
        top_n = min(5, len(scored_candidates))
        best_result = random.choice(scored_candidates[:top_n])
    else:
        best_result = scored_candidates[0]

    next_track = best_result["track"]
    best_score = best_result["score"]
    best_breakdown = best_result["breakdown"]

    # ------------------------------------------------------------
    # 6. Build the explanation payload
    # ------------------------------------------------------------
    explanation = {
        "reason": "two_stage_hybrid_baseline",
        "baseline_genre": baseline_genre,
        "stay_probability": stay_probability,
        "did_stay": did_stay,
        "target_genre": target_genre,
        "closeness_score": closeness_score,
        "hybrid_score": best_score,

        # What the user set in the UI
        "raw_slider_inputs": raw_slider_inputs,

        # What the model actually used after internal normalisation
        "normalised_weights": best_breakdown.get("weights", {}),

        # Unweighted component similarity scores
        "score_breakdown": {
            "metadata": best_breakdown.get("metadata", 0.0),
            "timbre": best_breakdown.get("timbre", 0.0),
            "rhythm": best_breakdown.get("rhythm", 0.0),
            "energy": best_breakdown.get("energy", 0.0),
        },

        # Weighted contribution of each component to the final score
        "contributions": best_breakdown.get("contributions", {}),

        "surprise_used": bool(surprise),
    }

    return next_track, explanation