"""
normaliser.py
--------------
Utility layer for loading and normalising precomputed MIR feature vectors
for the Unstuck.fm recommender.

Purpose
-------
This module centralises feature-loading and z-score normalisation logic
for the handcrafted audio descriptors used by the hybrid recommender.

Supported feature families
- MFCC mean vectors
- MFCC delta mean vectors
- Rhythm vectors
- Energy vectors

Design notes
------------
- Paths are resolved relative to this file so the code remains stable
  regardless of the current working directory.
- Global normalisation statistics are loaded once during initialisation.
- Per-track feature bundles are cached in memory after first access to
  reduce repeated disk reads during recommendation requests.
- Missing or malformed feature files do not crash the recommender.
  Instead, the loader returns None for unavailable components so the
  ranking layer can fall back gracefully.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np


class FeatureStore:
    """
    Load and cache precomputed MIR feature vectors for track-level scoring.
    """

    def __init__(self) -> None:
        """
        Initialise the feature store and load global normalisation metadata.
        """
        self.project_root = Path(__file__).resolve().parents[2]
        self.features_root = self.project_root / "data" / "features"

        self.mfcc_norm = self._load_json(self.features_root / "global_norm.json")
        self.rhythm_norm = self._load_json(self.features_root / "global_rhythm_norm.json")
        self.energy_norm = self._load_json(self.features_root / "global_energy_norm.json")

        # Cache feature bundles in memory so recommendation requests
        # do not repeatedly hit the filesystem for the same track.
        self._track_cache: Dict[str, Dict[str, Optional[np.ndarray]]] = {}

    def _load_json(self, path: Path) -> Dict[str, Any]:
        """
        Load a JSON file from disk.

        Returns an empty dictionary if the file does not exist so the
        recommender can fail gracefully rather than crashing immediately.
        """
        if not path.exists():
            return {}

        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _load_npy(self, path: Path) -> Optional[np.ndarray]:
        """
        Load a NumPy array from disk and cast it to float32.

        Returns None if the file does not exist or cannot be read.
        """
        if not path.exists():
            return None

        try:
            return np.asarray(np.load(path), dtype=np.float32)
        except Exception:
            return None

    def _safe_zscore(
        self,
        vector: Optional[np.ndarray],
        mean: Optional[np.ndarray],
        std: Optional[np.ndarray],
    ) -> Optional[np.ndarray]:
        """
        Apply element-wise z-score normalisation safely.

        Returns None if any input is missing or if the vector shapes do
        not align with the fitted normaliser statistics.
        """
        if vector is None or mean is None or std is None:
            return None

        if vector.shape != mean.shape or vector.shape != std.shape:
            return None

        safe_std = np.where(std == 0, 1.0, std)
        return (vector - mean) / safe_std

    def _nested_json_array(
        self,
        payload: Dict[str, Any],
        outer_key: str,
        inner_key: str,
    ) -> Optional[np.ndarray]:
        """
        Extract a numeric array from a nested JSON structure.

        Example:
            payload["mfcc_mean"]["mu"]
            payload["rhythm_vector"]["sigma"]
        """
        outer = payload.get(outer_key)
        if not isinstance(outer, dict):
            return None

        value = outer.get(inner_key)
        if value is None:
            return None

        return np.asarray(value, dtype=np.float32)

    def _get_track_dir(self, track_id: str) -> Path:
        """
        Return the feature directory for a given track ID.
        """
        return self.features_root / str(track_id)

    def load_track_features(self, track_id: str) -> Dict[str, Optional[np.ndarray]]:
        """
        Load and cache all supported features for a track.

        Returns a dictionary containing both raw and z-score-normalised
        vectors. Missing vectors are represented as None so the caller
        can degrade gracefully during similarity scoring.
        """
        track_id = str(track_id)

        if track_id in self._track_cache:
            return self._track_cache[track_id]

        track_dir = self._get_track_dir(track_id)

        mfcc_mean = self._load_npy(track_dir / "mfcc_mean.npy")
        mfcc_delta_mean = self._load_npy(track_dir / "mfcc_delta_mean.npy")
        rhythm_vector = self._load_npy(track_dir / "rhythm_vector.npy")
        energy_vector = self._load_npy(track_dir / "energy_vector.npy")

        mfcc_mean_z = self._safe_zscore(
            mfcc_mean,
            self._nested_json_array(self.mfcc_norm, "mfcc_mean", "mu"),
            self._nested_json_array(self.mfcc_norm, "mfcc_mean", "sigma"),
        )

        mfcc_delta_mean_z = self._safe_zscore(
            mfcc_delta_mean,
            self._nested_json_array(self.mfcc_norm, "mfcc_delta_mean", "mu"),
            self._nested_json_array(self.mfcc_norm, "mfcc_delta_mean", "sigma"),
        )

        rhythm_vector_z = self._safe_zscore(
            rhythm_vector,
            self._nested_json_array(self.rhythm_norm, "rhythm_vector", "mu"),
            self._nested_json_array(self.rhythm_norm, "rhythm_vector", "sigma"),
        )

        energy_vector_z = self._safe_zscore(
            energy_vector,
            self._nested_json_array(self.energy_norm, "energy_vector", "mu"),
            self._nested_json_array(self.energy_norm, "energy_vector", "sigma"),
        )

        feature_bundle = {
            "mfcc_mean": mfcc_mean,
            "mfcc_delta_mean": mfcc_delta_mean,
            "rhythm_vector": rhythm_vector,
            "energy_vector": energy_vector,
            "mfcc_mean_z": mfcc_mean_z,
            "mfcc_delta_mean_z": mfcc_delta_mean_z,
            "rhythm_vector_z": rhythm_vector_z,
            "energy_vector_z": energy_vector_z,
        }

        self._track_cache[track_id] = feature_bundle
        return feature_bundle