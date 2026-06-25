import json
import sys
from pathlib import Path

# Add backend/ to path so similarity.py can be imported
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from similarity import build_genre_tag_sets, build_genre_closeness_matrix

# Load dataset.json from project root
DATASET_PATH = Path(__file__).resolve().parents[2] / "dataset.json"

with open(DATASET_PATH, "r", encoding="utf-8") as f:
    dataset = json.load(f)

# Build tag sets
genre_tag_sets = build_genre_tag_sets(dataset)

# Build closeness matrix
closeness_matrix = build_genre_closeness_matrix(genre_tag_sets)

print("GENRE TAG SETS:")
print(genre_tag_sets)
print("\nGENRE CLOSENESS MATRIX:")
for g1, row in closeness_matrix.items():
    print(g1, row)