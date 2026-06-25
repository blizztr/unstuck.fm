import json
import sys
from pathlib import Path
from collections import Counter

# Add backend/ to Python's import path for this standalone test script.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from selection import choose_next_track

with open(PROJECT_ROOT / "dataset.json", encoding="utf-8") as f:
    dataset = json.load(f)

current_id = "2286013"   # replace if you want a different starting track
counts = Counter()

for _ in range(500):
    _, explanation = choose_next_track(
        dataset=dataset,
        current_id=current_id,
        user_selected_genre=None,
        similarity=0,
    )
    counts[explanation["target_genre"]] += 1

print("Target genre counts:")
for genre, count in counts.most_common():
    print(f"{genre}: {count}")