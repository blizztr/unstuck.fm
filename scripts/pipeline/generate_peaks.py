"""
generate_peaks.py
-----------------
Generates raw waveform data for Unstuck.fm track visualisation.

Unlike amplitude-based peak extraction, this script outputs the actual
oscillating audio signal — downsampled to a displayable resolution.
This produces the organic, asymmetric waveform shapes seen in the
reference image, where curves naturally go above and below the centre
line rather than being mirrored amplitude envelopes.

Run from PROJECT ROOT:
    python scripts/pipeline/generate_peaks.py --track_id 1393688
    python scripts/pipeline/generate_peaks.py --all

Output: data/peaks/<track_id>.json
"""

import os
import json
import argparse
import numpy as np

try:
    import librosa
except ImportError:
    print("ERROR: librosa not installed. Run: pip install librosa")
    exit(1)


# Number of raw samples to output per channel.
# 2000 gives enough oscillation detail to see the waveform's natural shape
# while remaining fast to render. Increase for more detail.
NUM_SAMPLES = 200

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AUDIO_DIR    = os.path.join(PROJECT_ROOT, "data", "audio_cache_full")
PEAKS_DIR    = os.path.join(PROJECT_ROOT, "data", "peaks")
DATASET_PATH = os.path.join(PROJECT_ROOT, "dataset.json")


def generate_waveform(audio_path, num_samples=NUM_SAMPLES):
    """
    Load audio and downsample to num_samples points per channel.
    Returns the raw oscillating signal — values between -1 and +1.
    """
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Not found: {audio_path}")

    y, sr = librosa.load(audio_path, mono=False, sr=None)

    if y.ndim == 1:
        channels = [y]
    else:
        channels = [y[0], y[1]]

    duration = librosa.get_duration(y=channels[0], sr=sr)

    result = []
    for channel in channels:
        # Downsample by averaging chunks — preserves the oscillating signal
        chunk_size = max(1, len(channel) // num_samples)
        samples = []
        for i in range(num_samples):
            start = i * chunk_size
            end = min(len(channel), start + chunk_size)
            chunk = channel[start:end]
            if len(chunk) == 0:
                samples.append(0.0)
            else:
                # Use peak amplitude with sign of mean to preserve
                # oscillation direction while keeping values large enough to render
                chunk_mean = float(np.mean(chunk))
                chunk_peak = float(np.max(np.abs(chunk)))
                sign = 1 if chunk_mean >= 0 else -1
                samples.append(round(sign * chunk_peak, 5))
        result.append(samples)

    return {
        "duration": round(duration, 3),
        "samples": result,  # raw oscillating signal, not amplitude peaks
    }


def save_waveform(track_id, data):
    os.makedirs(PEAKS_DIR, exist_ok=True)
    path = os.path.join(PEAKS_DIR, f"{track_id}.json")
    payload = {
        "track_id": track_id,
        "duration": data["duration"],
        "samples": data["samples"],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))
    size_kb = os.path.getsize(path) / 1024
    return path, size_kb


def process_track(track_id):
    extensions = [".mp3", ".flac", ".wav", ".ogg", ".m4a"]
    audio_path = None
    for ext in extensions:
        candidate = os.path.join(AUDIO_DIR, f"{track_id}{ext}")
        if os.path.exists(candidate):
            audio_path = candidate
            break

    if audio_path is None:
        print(f"  [SKIP] No audio file found for: {track_id}")
        return False

    print(f"  Processing: {os.path.basename(audio_path)}")
    try:
        data = generate_waveform(audio_path)
        path, size_kb = save_waveform(track_id, data)
        print(f"  Saved: {path}")
        print(f"  Duration: {data['duration']}s | Channels: {len(data['samples'])} | Samples: {len(data['samples'][0])} | Size: {size_kb:.1f}KB")
        return True
    except Exception as e:
        print(f"  [ERROR] {e}")
        return False


def process_all():
    if not os.path.exists(DATASET_PATH):
        print(f"ERROR: dataset.json not found at {DATASET_PATH}")
        return

    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    total = len(dataset)
    success = skipped = failed = 0

    print(f"Found {total} tracks")
    print("-" * 60)

    for i, track in enumerate(dataset, 1):
        track_id = track["track_id"]
        output_path = os.path.join(PEAKS_DIR, f"{track_id}.json")
        print(f"[{i}/{total}] {track_id}")

        if os.path.exists(output_path):
            print(f"  [SKIP] Already exists")
            skipped += 1
            continue

        ok = process_track(track_id)
        if ok:
            success += 1
        else:
            failed += 1

    print("-" * 60)
    print(f"Done. Success: {success} | Skipped: {skipped} | Failed: {failed}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--track_id", type=str)
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()

    if args.track_id:
        print(f"Generating waveform for: {args.track_id}")
        process_track(args.track_id)
    elif args.all:
        process_all()
    else:
        print("Usage:")
        print("  python scripts/pipeline/generate_peaks.py --track_id 1393688")
        print("  python scripts/pipeline/generate_peaks.py --all")