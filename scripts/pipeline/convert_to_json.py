"""
convert_to_json.py
------------------
Convert the curated Unstuck.fm CSV dataset into the JSON format used by
the Flask backend during recommendation.

Input:
    data/datasets/unstuck_dataset_snapshot_2026-03-04.csv

Output:
    dataset.json

Notes
-----
- The backend loader currently reads dataset.json from the project root.
- This script converts selected fields into more useful JSON types:
    - duration -> int
    - tags -> list[str]
- All other fields are preserved as strings unless empty.
"""

import csv
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent[2]
INPUT_CSV = PROJECT_ROOT / "data" / "datasets" / "unstuck_dataset_snapshot_2026-03-04.csv"
OUTPUT_JSON = PROJECT_ROOT / "dataset.json"


def parse_tags(raw_value):
    """
    Convert a comma-separated tag string into a clean list of tags.

    Empty values return an empty list.
    """
    if raw_value is None:
        return []

    raw_value = raw_value.strip()
    if not raw_value:
        return []

    return [tag.strip() for tag in raw_value.split(",") if tag.strip()]


def parse_int(raw_value, default=0):
    """
    Convert a CSV string value to integer safely.

    Empty or invalid values return the provided default.
    """
    try:
        return int(raw_value)
    except (TypeError, ValueError):
        return default


rows = []

with open(INPUT_CSV, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    for row in reader:
        # Convert duration from CSV string to integer for cleaner downstream use.
        row["duration"] = parse_int(row.get("duration"), default=0)

        # Convert tag string into a list so similarity logic can use set overlap.
        row["tags"] = parse_tags(row.get("tags", ""))

        rows.append(row)

with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
    json.dump(rows, f, indent=2, ensure_ascii=False)

print(f"Converted {len(rows)} rows.")
print(f"Wrote JSON to: {OUTPUT_JSON}")