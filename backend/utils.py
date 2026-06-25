"""
utils.py
Reusable helper functions for validation, error formatting,
and common backend operations.

This module provides:
 - api_error()      → unified JSON error formatter
 - validate_similarity()
 - validate_current_id()
 - normalise_genre()
"""

from flask import jsonify


# ------------------------------------------------------------
# Unified JSON error format
# ------------------------------------------------------------
def api_error(message, code):
    """
    Return a JSON error response with given HTTP status code.

    Example:
        return api_error("invalid similarity", 400)
    """
    return jsonify({"error": message}), code


# ------------------------------------------------------------
# Similarity validation (0–100)
# ------------------------------------------------------------
def validate_similarity(sim_raw):
    """
    Validate the similarity parameter.
    Returns (value, error_response_or_None).

    If invalid:
        returns (None, api_error(...))
    If valid:
        returns (int_value, None)
    """
    try:
        sim = int(sim_raw)
    except (ValueError, TypeError):
        return None, api_error("similarity must be an integer between 0 and 100", 400)

    if not (0 <= sim <= 100):
        return None, api_error("similarity must be between 0 and 100", 400)

    return sim, None


# ------------------------------------------------------------
# Current ID validation
# ------------------------------------------------------------
def validate_current_id(dataset, current_id):
    """
    Ensure current_id exists in dataset.
    Returns (True, None) if OK.
    Returns (False, api_error(...)) if not.
    """

    if current_id is None or current_id == "":
        return False, api_error("Missing required parameter: current_id", 400)

    ids = {t["track_id"] for t in dataset}
    if current_id not in ids:
        return False, api_error(f"Track with id {current_id} not found", 404)

    return True, None


# ------------------------------------------------------------
# Genre normalisation
# ------------------------------------------------------------
def normalise_genre(raw_genre, valid_genres):
    """
    Convert empty string → None.
    If genre not in dataset's allowed genres → None.
    """
    if raw_genre == "" or raw_genre is None:
        return None

    if raw_genre not in valid_genres:
        return None

    return raw_genre
