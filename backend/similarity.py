"""
similarity.py
Genre-level and track-level similarity utilities.

Implements:
 - Genre tag extraction
 - Jaccard similarity
 - Genre closeness matrix construction
 - Track-level similarity (unused in Dec 18 prototype)
"""
import numpy as np



def build_genre_tag_sets(dataset):
    """
    Construct a mapping: genre → set of all tags appearing in tracks of that genre.
    """
    genre_tags = {}

    for track in dataset:
        genre = track["genre"]
        tags = track.get("tags", [])

        if genre not in genre_tags:
            genre_tags[genre] = set()

        for tag in tags:
            genre_tags[genre].add(tag)

    return genre_tags


def compute_jaccard(set_a, set_b):
    """
    Compute Jaccard similarity between two tag sets.

    J(A, B) = |A ∩ B| / |A ∪ B|

    Returns float in [0,1].
    """
    if not set_a and not set_b:
        return 0.0

    intersection = set_a.intersection(set_b)
    union = set_a.union(set_b)

    if not union:
        return 0.0

    return len(intersection) / len(union)


def build_genre_closeness_matrix(genre_tags):
    """
    Construct a dict-of-dicts closeness matrix:

    {
        "ambient": {"ambient": 1.0, "rock": 0.12, ...},
        "rock": {...},
        ...
    }

    Values come from Jaccard similarity of aggregated tag sets.
    """
    genres = list(genre_tags.keys())
    matrix = {}

    for g1 in genres:
        matrix[g1] = {}
        for g2 in genres:
            if g1 == g2:
                matrix[g1][g2] = 1.0
            else:
                matrix[g1][g2] = compute_jaccard(genre_tags[g1], genre_tags[g2])

    return matrix


def track_similarity(track_a, track_b):
    """
    Simple tag-overlap similarity between individual tracks.

    Not used in Dec 18 prototype.
    Future expansion in Phase 4.
    """
    tags_a = set(track_a.get("tags", []))
    tags_b = set(track_b.get("tags", []))

    if not tags_a and not tags_b:
        return 0.0

    intersection = len(tags_a.intersection(tags_b))
    union = len(tags_a.union(tags_b))

    return intersection / union


def cosine_similarity_safe(vec_a, vec_b):
    """
    Compute cosine similarity between two numeric vectors safely.

    The raw cosine similarity range is [-1, 1]. For easier fusion with
    overlap-based measures such as Jaccard similarity, the result is
    remapped to the [0, 1] range.

    Returns:
        float: similarity score in the range [0, 1]. Returns 0.0 if
        either vector is missing or has zero magnitude.
    """
    if vec_a is None or vec_b is None:
        return 0.0

    norm_a = np.linalg.norm(vec_a)
    norm_b = np.linalg.norm(vec_b)

    if norm_a == 0 or norm_b == 0:
        return 0.0

    cosine = float(np.dot(vec_a, vec_b) / (norm_a * norm_b))

    # Remap from [-1, 1] to [0, 1] for easier score fusion.
    return (cosine + 1.0) / 2.0


def sim_metadata(track_a, track_b):
    """
    Compute metadata similarity between two tracks using Jaccard overlap
    over the track tag sets.

    This represents the semantic / mood layer of the current baseline
    hybrid recommender. If either track has no tags, the similarity is
    treated as 0.0.

    Returns:
        float: metadata similarity in the range [0, 1].
    """
    tags_a = set(track_a.get("tags", []))
    tags_b = set(track_b.get("tags", []))

    if not tags_a or not tags_b:
        return 0.0

    intersection = len(tags_a & tags_b)
    union = len(tags_a | tags_b)

    if union == 0:
        return 0.0

    return intersection / union


def sim_timbre(track_a_features, track_b_features):
    """
    Compute timbre similarity using z-score-normalised MFCC descriptors.

    Two components are combined:
    - mfcc_mean_z: average timbral profile
    - mfcc_delta_mean_z: average timbral change over time

    The MFCC mean component is given slightly higher weight because it
    provides the stronger baseline timbral signature.

    Returns:
        float: timbre similarity in the range [0, 1].
    """
    mfcc_mean_sim = cosine_similarity_safe(
        track_a_features.get("mfcc_mean_z"),
        track_b_features.get("mfcc_mean_z")
    )

    mfcc_delta_sim = cosine_similarity_safe(
        track_a_features.get("mfcc_delta_mean_z"),
        track_b_features.get("mfcc_delta_mean_z")
    )

    return 0.7 * mfcc_mean_sim + 0.3 * mfcc_delta_sim


def sim_rhythm(track_a_features, track_b_features):
    """
    Compute rhythm similarity using the z-score-normalised rhythm vector.

    The rhythm vector includes compact descriptors such as tempo, onset
    statistics, beat interval statistics, and beat count.

    Returns:
        float: rhythm similarity in the range [0, 1].
    """
    return cosine_similarity_safe(
        track_a_features.get("rhythm_vector_z"),
        track_b_features.get("rhythm_vector_z")
    )


def sim_energy(track_a_features, track_b_features):
    """
    Compute energy similarity using the z-score-normalised RMS-based
    energy vector.

    Returns:
        float: energy similarity in the range [0, 1].
    """
    return cosine_similarity_safe(
        track_a_features.get("energy_vector_z"),
        track_b_features.get("energy_vector_z")
    )


def normalise_hybrid_weights(weights):
    """
    Convert raw slider values into relative weights that sum to 1.0.

    This implements the UI weighting model where each slider expresses
    relative importance rather than an absolute fixed proportion.
    """
    safe_weights = {
        "metadata": max(0.0, float(weights.get("metadata", 0.0))),
        "timbre": max(0.0, float(weights.get("timbre", 0.0))),
        "rhythm": max(0.0, float(weights.get("rhythm", 0.0))),
        "energy": max(0.0, float(weights.get("energy", 0.0))),
    }

    total = sum(safe_weights.values())

    if total == 0:
        return {
            "metadata": 0.25,
            "timbre": 0.35,
            "rhythm": 0.20,
            "energy": 0.20,
        }

    return {key: value / total for key, value in safe_weights.items()}


def hybrid_similarity(
    track_a,
    track_b,
    track_a_features,
    track_b_features,
    weights=None,
):
    """
    Compute the baseline hybrid similarity score between two tracks.

    The current baseline combines:
    - metadata / semantic similarity
    - timbre similarity
    - rhythm similarity
    - energy similarity

    Genre structure is intentionally handled outside this function in the
    recommendation policy. This function only scores how similar two
    tracks are once they are under consideration as candidates.

    Args:
        track_a (dict): source/current track record
        track_b (dict): candidate track record
        track_a_features (dict): loaded feature bundle for track_a
        track_b_features (dict): loaded feature bundle for track_b
        weights (dict, optional): component weights. If omitted, the
            baseline default weights are used.

    Returns:
        tuple:
            - final_score (float): weighted hybrid similarity
            - breakdown (dict): component-level similarity scores
    """
    if weights is None:
        weights = {
            "metadata": 25,
            "timbre": 35,
            "rhythm": 20,
            "energy": 20,
        }
    
    weights = normalise_hybrid_weights(weights)

    metadata_score = sim_metadata(track_a, track_b)
    timbre_score = sim_timbre(track_a_features, track_b_features)
    rhythm_score = sim_rhythm(track_a_features, track_b_features)
    energy_score = sim_energy(track_a_features, track_b_features)

    final_score = (
        weights["metadata"] * metadata_score
        + weights["timbre"] * timbre_score
        + weights["rhythm"] * rhythm_score
        + weights["energy"] * energy_score
    )

    breakdown = {
        "metadata": metadata_score,
        "timbre": timbre_score,
        "rhythm": rhythm_score,
        "energy": energy_score,
        "weights": weights,
        "contributions": {
            "metadata": weights["metadata"] * metadata_score,
            "timbre": weights["timbre"] * timbre_score,
            "rhythm": weights["rhythm"] * rhythm_score,
            "energy": weights["energy"] * energy_score,
        },
    }

    return final_score, breakdown