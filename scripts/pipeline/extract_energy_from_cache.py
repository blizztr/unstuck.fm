import argparse
import csv
import os
from datetime import datetime, timezone

import numpy as np
import librosa


def energy_already_extracted(track_id: str) -> bool:
    p = os.path.join("data", "features", track_id, "energy_vector.npy")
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


def compute_energy_vector(y: np.ndarray) -> np.ndarray:
    """
    Compute a compact energy summary vector for one track.

    Vector layout:
    [0] rms_mean
    [1] rms_std
    [2] rms_p25
    [3] rms_p50
    [4] rms_p75
    """
    rms = librosa.feature.rms(y=y).flatten()

    if rms is None or len(rms) == 0:
        raise ValueError("Empty RMS vector")

    rms_mean = float(np.mean(rms))
    rms_std = float(np.std(rms))
    rms_p25 = float(np.percentile(rms, 25))
    rms_p50 = float(np.percentile(rms, 50))
    rms_p75 = float(np.percentile(rms, 75))

    energy_vector = np.array(
        [
            rms_mean,
            rms_std,
            rms_p25,
            rms_p50,
            rms_p75,
        ],
        dtype=np.float32,
    )

    return energy_vector


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="data/datasets/unstuck_dataset_snapshot_2026-03-04.csv")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--sr", type=int, default=22050)
    args = parser.parse_args()

    ensure_dirs()

    manifest_path = "data/manifests/energy_manifest.csv"
    write_header = not os.path.exists(manifest_path)

    with open(args.csv, "r", encoding="utf-8-sig", newline="") as f_in, \
         open(manifest_path, "a", encoding="utf-8", newline="") as f_out:

        reader = csv.DictReader(f_in)

        if write_header:
            f_out.write(
                "track_id,energy_status,sample_rate,duration_sec,energy_dim,"
                "rms_mean,rms_std,extracted_at,error_message\n"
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

            if energy_already_extracted(track_id):
                count += 1
                continue

            try:
                y, sr = librosa.load(audio_path, sr=args.sr, mono=True)
                if y is None or len(y) == 0:
                    raise ValueError("Empty audio array after load")

                energy_vector = compute_energy_vector(y)

                out_dir = os.path.join("data", "features", track_id)
                os.makedirs(out_dir, exist_ok=True)

                np.save(os.path.join(out_dir, "energy_vector.npy"), energy_vector)

                duration_sec = len(y) / sr
                rms_mean = float(energy_vector[0])
                rms_std = float(energy_vector[1])

                f_out.write(
                    f"{track_id},ok,{sr},{duration_sec:.2f},{len(energy_vector)},"
                    f"{rms_mean:.6f},{rms_std:.6f},"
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

    print("Energy extraction complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())