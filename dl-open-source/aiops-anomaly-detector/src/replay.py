"""Replay the raw test week through the service and compare with offline scores."""
import argparse, json, sys, time
import numpy as np
import pandas as pd
import requests
from sklearn.metrics import f1_score
from features import FEATURES, WINDOW, DAY, make_windows

p = argparse.ArgumentParser()
p.add_argument("--url", default="http://127.0.0.1:8000")
p.add_argument("--model-dir", required=True)
p.add_argument("--batch", type=int, default=256)
args = p.parse_args()

df = pd.read_csv("data/telemetry.csv")
W = make_windows(df[FEATURES].to_numpy(np.float32)[7 * DAY:], WINDOW, 1)
offline = np.load(f"{args.model_dir}/test_scores.npy")
thr = json.load(open(f"{args.model_dir}/threshold.json"))["threshold"]
y = np.load("data/windows.npz")["y_test"]

t0, scores = time.perf_counter(), []
for i in range(0, len(W), args.batch):
    r = requests.post(f"{args.url}/score_batch", json={"windows": W[i:i + args.batch].tolist()}, timeout=60)
    r.raise_for_status()
    scores.extend(r.json()["scores"])
svc = np.asarray(scores)
diff = float(np.abs(svc - offline).max())
agree = int(((svc > thr) == (offline > thr)).sum())
print(f"diff={diff:.3e} agree={agree}/{len(svc)} f1={f1_score(y, (svc > thr).astype(int)):.3f}")
sys.exit(0 if (diff <= 1e-3 and agree / len(svc) >= 0.999) else 1)
