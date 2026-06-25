import argparse
import csv
import hashlib
import os
import time
from datetime import datetime

import requests


def guess_ext(content_type: str | None, head_bytes: bytes) -> str:
    ct = (content_type or "").lower()

    if "audio/mpeg" in ct or "audio/mp3" in ct:
        return ".mp3"
    if "audio/mp4" in ct or "audio/x-m4a" in ct or "video/mp4" in ct:
        return ".m4a"
    if head_bytes.startswith(b"ID3"):
        return ".mp3"
    if len(head_bytes) >= 12 and head_bytes[4:8] == b"ftyp":
        return ".m4a"
    return ".mp3"


def ensure_dirs():
    os.makedirs("data/audio_cache_full", exist_ok=True)
    os.makedirs("data/manifests", exist_ok=True)


def already_cached(track_id: str) -> str | None:
    """
    Return the existing cached path if this track is already cached, else None.
    """
    base = os.path.join("data", "audio_cache_full", track_id)
    for ext in (".mp3", ".m4a", ".wav"):
        p = base + ext
        if os.path.exists(p) and os.path.getsize(p) > 0:
            return p
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="data/datasets/unstuck_dataset_snapshot_2026-03-04.csv")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--sleep", type=float, default=0.15)
    args = parser.parse_args()

    ensure_dirs()

    manifest_path = "data/manifests/audio_cache_manifest.csv"
    write_header = not os.path.exists(manifest_path)

    with open(args.csv, "r", encoding="utf-8-sig", newline="") as f_in, \
         open(manifest_path, "a", encoding="utf-8", newline="") as f_out:

        reader = csv.DictReader(f_in)
        writer = csv.DictWriter(
            f_out,
            fieldnames=[
                "track_id", "audio_url", "cached_path", "download_status",
                "http_status", "bytes", "content_type", "audio_sha256",
                "cached_at", "error_message"
            ]
        )
        if write_header:
            writer.writeheader()

        count = 0
        for row in reader:
            track_id = (row.get("track_id") or "").strip()
            audio_url = (row.get("audio_url") or "").strip()
            if not track_id or not audio_url:
                continue

            if args.limit and count >= args.limit:
                break

            existing = already_cached(track_id)
            if existing:
                # Already cached: skip download and do not add a new manifest row
                count += 1
                continue

            try:
                headers = {"User-Agent": "UnstuckFM-cache/1.0"}
                r = requests.get(audio_url, stream=True, headers=headers, timeout=args.timeout)
                http_status = r.status_code
                r.raise_for_status()

                first_chunk = next(r.iter_content(chunk_size=8192))
                content_type = r.headers.get("Content-Type")
                ext = guess_ext(content_type, first_chunk)

                out_path = os.path.join("data", "audio_cache_full", f"{track_id}{ext}")

                total = 0
                h = hashlib.sha256()
                with open(out_path, "wb") as out:
                    out.write(first_chunk)
                    h.update(first_chunk)
                    total += len(first_chunk)

                    for chunk in r.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            out.write(chunk)
                            h.update(chunk)
                            total += len(chunk)

                writer.writerow({
                    "track_id": track_id,
                    "audio_url": audio_url,
                    "cached_path": out_path.replace("\\", "/"),
                    "download_status": "ok",
                    "http_status": http_status,
                    "bytes": total,
                    "content_type": content_type or "",
                    "audio_sha256": h.hexdigest(),
                    "cached_at": datetime.utcnow().isoformat() + "Z",
                    "error_message": ""
                })
                f_out.flush()

            except Exception as e:
                writer.writerow({
                    "track_id": track_id,
                    "audio_url": audio_url,
                    "cached_path": "",
                    "download_status": "fail",
                    "http_status": getattr(locals().get("r", None), "status_code", ""),
                    "bytes": "",
                    "content_type": "",
                    "audio_sha256": "",
                    "cached_at": datetime.utcnow().isoformat() + "Z",
                    "error_message": str(e)
                })
                f_out.flush()

            count += 1
            time.sleep(args.sleep)


    print("Caching complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())