"""
server.py
HTTP interface layer for the Unstuck.fm recommender.

Responsibilities:
 - expose stateless GET endpoints
 - validate request parameters
 - delegate recommendation logic to selection.py
 - format errors consistently via utils.py

This module does not contain recommendation logic,
dataset processing, or state management.
"""
import os
import json

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask import send_file

from loaders import load_dataset
from selection import choose_first_track, choose_next_track
from utils import (
    api_error,
    validate_similarity,
    validate_current_id,
    normalise_genre,
)

app = Flask(__name__)
CORS(app)

# Load the dataset once when the server starts.
# The recommender then reuses this in-memory dataset across requests.
DATASET = load_dataset()
VALID_GENRES = {track["genre"] for track in DATASET}


def parse_recent_ids(raw_recent_ids):
    """
    Parse a comma-separated recent_ids query parameter into a clean list.

    Example:
        "123,456,789" -> ["123", "456", "789"]

    Empty values return an empty list.
    """
    if not raw_recent_ids:
        return []

    return [
        track_id.strip()
        for track_id in raw_recent_ids.split(",")
        if track_id.strip()
    ]


def parse_float_arg(name, default):
    """
    Parse a numeric query parameter safely.

    If the parameter is missing or invalid, return the supplied default.
    """
    raw_value = request.args.get(name, None)

    if raw_value in (None, ""):
        return float(default)

    try:
        return float(raw_value)
    except (TypeError, ValueError):
        return float(default)


def parse_bool_arg(name, default=False):
    """
    Parse a boolean query parameter from common string forms.
    """
    raw_value = request.args.get(name, None)

    if raw_value is None:
        return default

    return str(raw_value).strip().lower() in {"true", "1", "yes", "on"}


@app.get("/api/tracks")
def get_tracks():
    """
    Return the full dataset as an array of raw track objects.

    This endpoint performs no validation and always returns HTTP 200.
    It is primarily useful for frontend metadata preload, inspection,
    and debugging during development.
    """
    return jsonify(DATASET), 200


@app.get("/api/play_first")
def play_first():
    """
    Select the initial track for a listening session.

    Rules:
    - If a valid genre preset is provided, selection is restricted to that genre.
    - If the genre is omitted or invalid, selection is unrestricted.
    - The similarity parameter is accepted for API consistency, although
      it does not influence first-track selection.
    """
    raw_genre = request.args.get("genre")
    genre = normalise_genre(raw_genre, VALID_GENRES)

    # Structural genre-control slider.
    raw_genre_control = request.args.get("genre_control", 100)
    genre_control, error = validate_similarity(raw_genre_control)
    if error:
        return error

    # Hybrid feature weight controls.
    weights = {
        "timbre": parse_float_arg("timbre", 35),
        "rhythm": parse_float_arg("rhythm", 20),
        "energy": parse_float_arg("energy", 20),
        "metadata": parse_float_arg("tags", 25),
    }

    # Exploratory recommendation toggle.
    surprise = parse_bool_arg("surprise", default=False)

    track = choose_first_track(DATASET, genre, genre_control)
    if track is None:
        return api_error("No track available for the selected genre", 404)

    response = {
        "track": track,
        "explanation": {
            "reason": "first_track_selection",
            "baseline_genre": genre,
            "stay_probability": genre_control / 100.0,
            "did_stay": None,
            "target_genre": track.get("genre"),
            "closeness_score": None,
            "hybrid_score": None,

            "raw_slider_inputs": {
                "metadata": float(weights.get("metadata", 0.0)),
                "timbre": float(weights.get("timbre", 0.0)),
                "rhythm": float(weights.get("rhythm", 0.0)),
                "energy": float(weights.get("energy", 0.0)),
            },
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
        },
        "meta": {
            "model_version": "v2.1-hybrid-controls"
        }
    }

    return jsonify(response), 200


@app.get("/api/next_track")
def next_track():
    """
    Select the next track using the two-stage genre policy plus
    hybrid similarity ranking.

    Required:
    - current_id must exist in the dataset

    Optional:
    - genre preset: fixes the baseline genre
    - genre_control (0-100): controls stay vs drift probability
    - timbre / rhythm / energy / tags: hybrid feature weights
    - surprise: exploratory recommendation toggle
    - recent_ids: comma-separated list of recently played track IDs
    """
    current_id = request.args.get("current_id")

    # Validate current track ID.
    ok, error = validate_current_id(DATASET, current_id)
    if not ok:
        return error

    # Structural genre-control slider.
    raw_genre_control = request.args.get("genre_control", 100)
    genre_control, error = validate_similarity(raw_genre_control)
    if error:
        return error

    # Hybrid feature weight controls.
    weights = {
        "timbre": parse_float_arg("timbre", 35),
        "rhythm": parse_float_arg("rhythm", 20),
        "energy": parse_float_arg("energy", 20),
        "metadata": parse_float_arg("tags", 25),
    }

    # Exploratory recommendation toggle.
    surprise = parse_bool_arg("surprise", default=False)

    # Normalise the optional genre preset against known genres.
    raw_genre = request.args.get("genre")
    genre = normalise_genre(raw_genre, VALID_GENRES)

    # Parse recent listening history so the recommender can reduce loops.
    raw_recent_ids = request.args.get("recent_ids", "")
    recent_ids = parse_recent_ids(raw_recent_ids)

    # Delegate recommendation logic to the selection layer.
    track, explanation = choose_next_track(
        DATASET,
        current_id,
        genre,
        genre_control,
        recent_ids=recent_ids,
        weights=weights,
        surprise=surprise,
    )

    response = {
        "track": track,
        "explanation": explanation,
        "meta": {
            "model_version": "v2.1-hybrid-controls"
        }
    }

    return jsonify(response), 200



@app.get("/api/peaks/<track_id>")
def get_peaks(track_id):
    """
    Return pre-generated waveform peaks data for a given track.

    The peaks JSON contains downsampled audio signal data used by
    the frontend to render the SVG contour waveform. Also includes
    the track's audio_url for the waveform test page.
    """
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    peaks_path = os.path.join(project_root, "data", "peaks", f"{track_id}.json")

    if not os.path.exists(peaks_path):
        return api_error(f"Peaks not found for track {track_id}", 404)

    with open(peaks_path, "r", encoding="utf-8") as f:
        peaks_data = json.load(f)

    # Also return the audio_url from the dataset so the test page can play it
    track = next((t for t in DATASET if t["track_id"] == track_id), None)
    if track:
        peaks_data["audio_url"] = track.get("audio_url", "")

    return jsonify(peaks_data), 200



@app.get("/test")
def test_waveform():
    """
    Serve the standalone waveform test page for development use.
    """
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return send_file(os.path.join(project_root, "scripts", "waveform", "test_waveform.html"))

@app.get("/api/health")
def health():
    """Lightweight health check endpoint for uptime monitoring."""
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    # For local laptop testing:
    # - debug=True supports rapid iteration
    # - host="0.0.0.0" allows access from other devices on the same network
    app.run(host="0.0.0.0", port=5000, debug=True)