import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from selection import choose_first_track, choose_next_track

HISTORY_LIMIT = 15
RECENCY_WINDOW = 10

with open(PROJECT_ROOT / "dataset.json", encoding="utf-8") as f:
    dataset = json.load(f)

row_index = {track["track_id"]: i + 1 for i, track in enumerate(dataset)}

history = []
current_track = choose_first_track(dataset, genre=None, similarity=0)

print("first_track =", row_index[current_track["track_id"]], current_track["track_id"], current_track["title"])

for step in range(10):
    updated_history = (history + [current_track])[-HISTORY_LIMIT:]
    recent_ids = [track["track_id"] for track in updated_history[-RECENCY_WINDOW:]][::-1]

    next_track, explanation = choose_next_track(
        dataset=dataset,
        current_id=current_track["track_id"],
        user_selected_genre=None,
        similarity=0,
        recent_ids=recent_ids,
    )

    idx = row_index[next_track["track_id"]]
    print(
        step + 1,
        idx,
        next_track["track_id"],
        next_track["title"],
        next_track["genre"],
        "old50" if idx <= 50 else "new157"
    )

    history = updated_history
    current_track = next_track