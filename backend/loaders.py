"""
loaders.py
Responsible for loading the dataset from local storage.

This implementation constructs an absolute path using __file__,
ensuring the dataset loads correctly regardless of the working directory.
(Original implementation for this project.)
"""

import json
import os

def load_dataset():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    json_path = os.path.join(project_root, "dataset.json")

    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)
