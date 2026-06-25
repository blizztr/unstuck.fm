import argparse
import csv
import os
from datetime import datetime, timezone

import numpy as np
import librosa


def rhythm_already_extracted(track_id: str) -> bool:
    p = os.path.join("data", "features", track_id, "rhythm_vector.npy")
    return os.path.exists(p) and os.path.getsize(p) > 0


def find_cached_audio(track_id: str) -> str | None:
    base = os.path.join("data", "audio_cache_full", track_id)
    for ext in (".mp3", ".m4a", ".wav"):
        path = base + ext
        if os.path.exists(path):
            return path
    return None


def ensure_dirs():
    os.makedirs("data", exist_ok=True)
    os.makedirs(os.path.join("data", "features"), exist_ok=True)
    os.makedirs(os.path.join("data", "manifests"), exist_ok=True)


def compute_rhythm_vector(y: np.ndarray, sr: int) -> np.ndarray:
    """
    Compute a compact rhythm summary vector for one track.

    Vector layout:
    [0] tempo_bpm
    [1] onset_strength_mean
    [2] onset_strength_std
    [3] beat_interval_mean_sec
    [4] beat_interval_std_sec
    [5] beat_count
    """
    onset_env = librosa.onset.onset_strength(y=y, sr=sr)

    if onset_env is None or len(onset_env) == 0:
        raise ValueError("Empty onset envelope")

    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr, onset_envelope=onset_env)

    # Some librosa versions return tempo as a scalar, others as a 1-element ndarray.
    tempo_arr = np.asarray(tempo).reshape(-1)
    if tempo_arr.size == 0:
        raise ValueError("Tempo estimate is empty")
    tempo_bpm = float(tempo_arr[0])

    beat_times = librosa.frames_to_time(beat_frames, sr=sr)

    onset_mean = float(np.mean(onset_env))
    onset_std = float(np.std(onset_env))

    if beat_times is not None and len(beat_times) >= 2:
        beat_intervals = np.diff(beat_times)
        beat_interval_mean = float(np.mean(beat_intervals))
        beat_interval_std = float(np.std(beat_intervals))
    else:
        beat_interval_mean = 0.0
        beat_interval_std = 0.0

    beat_count = float(len(beat_times)) if beat_times is not None else 0.0

    rhythm_vector = np.array(
        [
            tempo_bpm,
            onset_mean,
            onset_std,
            beat_interval_mean,
            beat_interval_std,
            beat_count,
        ],
        dtype=np.float32,
    )

    return rhythm_vector


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="data/datasets/unstuck_dataset_snapshot_2026-03-04.csv")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--sr", type=int, default=22050)
    args = parser.parse_args()

    ensure_dirs()

    manifest_path = "data/manifests/rhythm_manifest.csv"
    write_header = not os.path.exists(manifest_path)

    with open(args.csv, "r", encoding="utf-8-sig", newline="") as f_in, \
         open(manifest_path, "a", encoding="utf-8", newline="") as f_out:

        reader = csv.DictReader(f_in)

        if write_header:
            f_out.write(
                "track_id,rhythm_status,sample_rate,duration_sec,rhythm_dim,"
                "tempo_bpm,beat_count,extracted_at,error_message\n"
            )

        count = 0
        for row in reader:
            track_id = (row.get("track_id") or "").strip()
            if not track_id:
                continue

            if args.limit and count >= args.limit:
                break

            audio_path = find_cached_audio(track_id)
            if audio_path is None:
                count += 1
                continue

            if rhythm_already_extracted(track_id):
                count += 1
                continue

            try:
                y, sr = librosa.load(audio_path, sr=args.sr, mono=True)
                if y is None or len(y) == 0:
                    raise ValueError("Empty audio array after load")

                rhythm_vector = compute_rhythm_vector(y, sr)

                out_dir = os.path.join("data", "features", track_id)
                os.makedirs(out_dir, exist_ok=True)

                np.save(os.path.join(out_dir, "rhythm_vector.npy"), rhythm_vector)

                duration_sec = len(y) / sr
                tempo_bpm = float(rhythm_vector[0])
                beat_count = int(rhythm_vector[5])

                f_out.write(
                    f"{track_id},ok,{sr},{duration_sec:.2f},{len(rhythm_vector)},"
                    f"{tempo_bpm:.2f},{beat_count},"
                    f"{datetime.now(timezone.utc).isoformat()},\n"
                )
                f_out.flush()

            except Exception as e:
                f_out.write(
                    f"{track_id},fail,{args.sr},,,,,"
                    f"{datetime.now(timezone.utc).isoformat()},{str(e).replace(',', ';')}\n"
                )
                f_out.flush()

            count += 1

    print("Rhythm extraction complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())