import csv, os, json
import numpy as np
import matplotlib.pyplot as plt

CSV_PATH = "data/datasets/unstuck_dataset_snapshot_2026-03-04.csv"
NORM_PATH = "data/features/global_norm.json"

def load_all_mfcc_means():
    rows = []
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        for row in r:
            tid = (row.get("track_id") or "").strip()
            p = f"data/features/{tid}/mfcc_mean.npy"
            if tid and os.path.exists(p):
                rows.append(np.load(p))
    return np.vstack(rows)  # (N, 20)

X = load_all_mfcc_means()

norm = json.load(open(NORM_PATH, encoding="utf-8"))
mu = np.array(norm["mfcc_mean"]["mu"])
sigma = np.array(norm["mfcc_mean"]["sigma"])

Z = (X - mu) / sigma

dim = 0  # MFCC dimension to visualise (0..19)

plt.figure()
plt.hist(X[:, dim], bins=30)
plt.title(f"MFCC dim {dim} BEFORE normalisation")
plt.xlabel("value")
plt.ylabel("count")
plt.show()

plt.figure()
plt.hist(Z[:, dim], bins=30)
plt.title(f"MFCC dim {dim} AFTER z-score normalisation")
plt.xlabel("z-score")
plt.ylabel("count")
plt.show()

print("Before: mean/std =", float(X[:, dim].mean()), float(X[:, dim].std()))
print("After:  mean/std =", float(Z[:, dim].mean()), float(Z[:, dim].std()))