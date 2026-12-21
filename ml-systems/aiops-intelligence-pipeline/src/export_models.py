#!/usr/bin/env python3
import json, os, shutil, sys
from pathlib import Path
import joblib
import mlflow
import mlflow.sklearn
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aiops_eval import make_payload

ROOT = Path(__file__).resolve().parent.parent
TRAIN_ROWS = 7200
mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000"))

clf = mlflow.sklearn.load_model("models:/incident-classifier@champion")
joblib.dump(clf, ROOT / "serving/models/ticket_clf.joblib")
shutil.copy(ROOT / "models/iforest.joblib", ROOT / "serving/models/iforest.joblib")
shutil.copy(ROOT / "src/features.py", ROOT / "serving/app/features.py")

df = pd.read_csv(ROOT / "data/metrics.csv", parse_dates=["timestamp"])
s = pd.read_csv(ROOT / "reports/iforest_test_scores.csv")
idx_anom = TRAIN_ROWS + int(s[s.label == 1]["score"].idxmax())
idx_norm = TRAIN_ROWS + int(s[s.label == 0]["score"].idxmin())
for name, idx in [("anomaly", idx_anom), ("normal", idx_norm)]:
    with open(ROOT / f"reports/payload_{name}.json", "w") as fh:
        json.dump(make_payload(df, idx), fh)
    print(f"payload_{name}.json ends at {df.timestamp.iloc[idx]} type={df.anomaly_type.iloc[idx]}")
print("exported:", sorted(p.name for p in (ROOT / "serving/models").iterdir()))
