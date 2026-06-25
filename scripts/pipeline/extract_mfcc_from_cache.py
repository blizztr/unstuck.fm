import argparse
import csv
import os
from datetime import datetime, timezone

import numpy as np
import librosa

def mfcc_already_extracted(track_id: str) -> bool:
    p = os.path.join("data", "features", track_id, "mfcc_mean.npy")
    return os.path.exists(p) and os.path.getsize(p) > 0

def find_cached_audio(track_id: str) -> str | None:
    base = os.path.join("data", "audio_cache_full", track_id)
    for ext in (".mp3", ".m4a", ".wav"):
        path = base + ext
        if os.path.exists(path):
            return path
    return None


def ensure_dirs():
    os.makedirs("data/features", exist_ok=True)
    os.makedirs("data/manifests", exist_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="data/datasets/unstuck_dataset_snapshot_2026-03-04.csv")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--sr", type=int, default=22050)
    parser.add_argument("--n_mfcc", type=int, default=20)
    args = parser.parse_args()

    ensure_dirs()

    manifest_path = "data/manifests/features_manifest.csv"
    write_header = not os.path.exists(manifest_path)

    with open(args.csv, "r", encoding="utf-8-sig", newline="") as f_in, \
         open(manifest_path, "a", encoding="utf-8", newline="") as f_out:

        reader = csv.DictReader(f_in)

        if write_header:
            f_out.write("track_id,features_status,sample_rate,duration_sec,mfcc_dim,extracted_at,error_message\n")

        count = 0
        for row in reader:
            track_id = (row.get("track_id") or "").strip()
            if not track_id:
                continue

            if args.limit and count >= args.limit:
                break

            audio_path = find_cached_audio(track_id)
            if audio_path is None:
                # Not cached yet 
                count += 1
                continue

            if mfcc_already_extracted(track_id):
                count += 1
                continue

            try:
                y, sr = librosa.load(audio_path, sr=args.sr, mono=True)
                if y is None or len(y) == 0:
                    raise ValueError("Empty audio array after load")

                mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=args.n_mfcc)
                mfcc_delta = librosa.feature.delta(mfcc)

                mfcc_mean = mfcc.mean(axis=1)
                mfcc_delta_mean = mfcc_delta.mean(axis=1)

                out_dir = os.path.join("data", "features", track_id)
                os.makedirs(out_dir, exist_ok=True)

                np.save(os.path.join(out_dir, "mfcc_mean.npy"), mfcc_mean)
                np.save(os.path.join(out_dir, "mfcc_delta_mean.npy"), mfcc_delta_mean)

                duration_sec = len(y) / sr

                f_out.write(
                    f"{track_id},ok,{sr},{duration_sec:.2f},{args.n_mfcc},"
                    f"{datetime.now(timezone.utc).isoformat()},\n"
                )
                f_out.flush()

            except Exception as e:
                f_out.write(
                    f"{track_id},fail,{args.sr},,,"  # duration unknown on fail
                    f"{datetime.now(timezone.utc).isoformat()},{str(e).replace(',', ';')}\n"
                )
                f_out.flush()

            count += 1

    print("MFCC extraction complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())