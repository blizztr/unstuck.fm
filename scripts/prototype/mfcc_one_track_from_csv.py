"""
mfcc_one_track_from_csv.py

One-track pipeline test:
1) Read track_id + audio_url from the CSV (old dataset)
2) Download full MP3 into data/audio_cache_full/<track_id>.mp3
3) Compute MFCC mean + delta MFCC mean
4) Save into data/features/<track_id>/

Run example:
python backend/mir/mfcc_one_track_from_csv.py --csv unstuck_dataset.csv --track_id 1393688
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import sys
from datetime import datetime

import numpy as np
import requests
import librosa


def find_row_by_track_id(csv_path: str, track_id: str) -> dict:
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        # normalize header names once (strip spaces)
        fieldnames = [h.strip() for h in (reader.fieldnames or [])]
        if "track_id" not in fieldnames:
            raise ValueError(f"CSV must contain a 'track_id' column. Found: {fieldnames}")

        # DictReader uses original fieldnames; map strip->original
        header_map = {h.strip(): h for h in (reader.fieldnames or [])}

        for row in reader:
            rid = (row.get(header_map["track_id"]) or "").strip()
            if rid == track_id:
                return row

    raise ValueError(f"track_id {track_id} not found in {csv_path}")


def download_to_cache(audio_url: str, out_path: str, timeout: int = 60) -> tuple[int, str]:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    headers = {
        # Some hosts behave better with a UA
        "User-Agent": "UnstuckFM/feature-extractor (python requests)",
    }

    r = requests.get(audio_url, stream=True, headers=headers, timeout=timeout)
    r.raise_for_status()

    sha = hashlib.sha256()
    total = 0

    with open(out_path, "wb") as f:
        for chunk in r.iter_content(chunk_size=1024 * 1024):
            if chunk:
                f.write(chunk)
                sha.update(chunk)
                total += len(chunk)

    return total, sha.hexdigest()


def extract_mfcc(audio_path: str, out_dir: str, sr: int = 22050, n_mfcc: int = 20) -> None:
    os.makedirs(out_dir, exist_ok=True)

    y, sr_loaded = librosa.load(audio_path, sr=sr, mono=True)

    if y is None or len(y) == 0:
        raise ValueError("Audio loaded as empty array. File may be corrupted or unsupported.")

    mfcc = librosa.feature.mfcc(y=y, sr=sr_loaded, n_mfcc=n_mfcc)
    mfcc_delta = librosa.feature.delta(mfcc)

    mfcc_mean = mfcc.mean(axis=1)
    mfcc_delta_mean = mfcc_delta.mean(axis=1)

    np.save(os.path.join(out_dir, "mfcc_mean.npy"), mfcc_mean)
    np.save(os.path.join(out_dir, "mfcc_delta_mean.npy"), mfcc_delta_mean)

    duration_sec = len(y) / sr_loaded
    print(f"Audio duration: {duration_sec:.2f}s")
    print(f"MFCC shape: {mfcc.shape}  (n_mfcc, frames)")
    print(f"Saved: {os.path.join(out_dir, 'mfcc_mean.npy')}")
    print(f"Saved: {os.path.join(out_dir, 'mfcc_delta_mean.npy')}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="Path to unstuck_dataset.csv (old)")
    parser.add_argument("--track_id", required=True, help="Track ID to process (string)")
    args = parser.parse_args()

    row = find_row_by_track_id(args.csv, args.track_id)

    # Expecting column name 'audio_url'
    audio_url = (row.get("audio_url") or "").strip()
    if not audio_url:
        raise ValueError("Row found, but 'audio_url' is empty for this track_id.")

    project_root = os.getcwd()

    cache_path = os.path.join(project_root, "data", "audio_cache_full", f"{args.track_id}.mp3")
    features_dir = os.path.join(project_root, "data", "features", str(args.track_id))

    print("track_id:", args.track_id)
    print("audio_url:", audio_url)

    if not os.path.exists(cache_path):
        print("Downloading to cache:", cache_path)
        bytes_written, sha256 = download_to_cache(audio_url, cache_path)
        print("Downloaded bytes:", bytes_written)
        print("SHA256:", sha256)
    else:
        print("Cache hit (file already exists):", cache_path)

    print("Extracting MFCC to:", features_dir)
    extract_mfcc(cache_path, features_dir)

    # Minimal “manifest line” (you can later expand this to a real CSV manifest)
    print("Done:", datetime.utcnow().isoformat() + "Z")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as e:
        print("ERROR:", str(e), file=sys.stderr)
        raise