#!/usr/bin/env python3
import json, sys
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import build_features, METRICS
from aiops_eval import report

ROOT = Path(__file__).resolve().parent.parent
TRAIN_ROWS, WINDOW, CHOSEN_BUDGET = 7200, 15, 0.03

df = pd.read_csv(ROOT / "data/metrics.csv", parse_dates=["timestamp"])
X = build_features(df, WINDOW)
y = df["is_anomaly"].to_numpy()
X_train, X_test, y_test = X.iloc[:TRAIN_ROWS], X.iloc[TRAIN_ROWS:], y[TRAIN_ROWS:]
print(f"train={len(X_train)} test={len(X_test)} test_anomalies={int(y_test.sum())}\n")

z_cols = [f"{m}_zscore" for m in METRICS]
baseline = (X_test[z_cols].abs() > 4).any(axis=1).to_numpy()
report("baseline |z|>4", y_test, baseline)

model = IsolationForest(n_estimators=200, max_samples=512, random_state=42, n_jobs=2)
model.fit(X_train)
train_scores = -model.score_samples(X_train)
test_scores = -model.score_samples(X_test)

print("\nThreshold sweep (alert budget = share of training minutes flagged):")
results = {}
for budget in [0.01, 0.02, 0.03, 0.05]:
    thr = float(np.quantile(train_scores, 1 - budget))
    results[budget] = (thr, report(f"iforest budget={budget:.2f}", y_test, test_scores > thr))

thr, chosen = results[CHOSEN_BUDGET]
joblib.dump(
    {"model": model, "features": list(X.columns), "window": WINDOW, "threshold": thr},
    ROOT / "models/iforest.joblib",
)
pd.DataFrame({
    "timestamp": df["timestamp"].iloc[TRAIN_ROWS:].dt.strftime("%Y-%m-%d %H:%M:%S").values,
    "score": test_scores,
    "flag": (test_scores > thr).astype(int),
    "label": y_test,
}).to_csv(ROOT / "reports/iforest_test_scores.csv", index=False)

with open(ROOT / "reports/iforest_metrics.json", "w") as fh:
    json.dump({**chosen, "threshold": thr, "budget": CHOSEN_BUDGET}, fh, indent=2)
print(f"\nSaved models/iforest.joblib (budget={CHOSEN_BUDGET}, threshold={thr:.4f})")
