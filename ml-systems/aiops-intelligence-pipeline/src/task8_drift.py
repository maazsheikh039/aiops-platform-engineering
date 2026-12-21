#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
import joblib
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from mlflow import MlflowClient
from scipy.stats import ks_2samp
from sklearn.ensemble import IsolationForest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import build_features, METRICS
from drift_core import psi
from aiops_eval import report

ROOT = Path(__file__).resolve().parent.parent
TRAIN_ROWS, DAY, MODEL_NAME = 7200, 1440, "metric-anomaly-detector"

ref = pd.read_csv(ROOT / "data/metrics.csv", parse_dates=["timestamp"]).iloc[:TRAIN_ROWS]
cur = pd.read_csv(ROOT / "data/metrics_week2.csv", parse_dates=["timestamp"])

print("Feature drift (reference = week-1 training window, current = week 2)")
drift = {}
for m in METRICS:
    p = psi(ref[m], cur[m])
    ks = ks_2samp(ref[m], cur[m])
    status = "SIGNIFICANT" if p > 0.25 else ("moderate" if p > 0.1 else "stable")
    drift[m] = {
        "psi": round(p, 4),
        "ks_stat": round(float(ks.statistic), 4),
        "ks_pvalue": float(ks.pvalue),
        "status": status,
    }
    print(f"  {m:<11} PSI={p:7.3f} KS={ks.statistic:.3f} p={ks.pvalue:.2e} {status}")

drifted = [m for m, v in drift.items() if v["psi"] > 0.25]
old = joblib.load(ROOT / "models/iforest.joblib")
Xc = build_features(cur, old["window"])[old["features"]]
y = cur["is_anomaly"].to_numpy()
d1, d2 = slice(0, DAY), slice(DAY, 2 * DAY)

old_scores = -old["model"].score_samples(Xc)
old_flags = (old_scores > old["threshold"]).astype(int)
report("old_model_week2_d2", y[d2], old_flags[d2])

new_model = IsolationForest(
    n_estimators=200, max_samples=512, random_state=42, n_jobs=2
).fit(Xc.iloc[d1])
new_scores = -new_model.score_samples(Xc)
threshold = float(np.quantile(new_scores[d1], 0.99))
new_flags = (new_scores > threshold).astype(int)
m_d2 = report("new_model_week2_d2", y[d2], new_flags[d2])

bundle = {
    "model": new_model,
    "features": old["features"],
    "window": old["window"],
    "threshold": threshold,
}
out_path = ROOT / "models/iforest_v2.joblib"
joblib.dump(bundle, out_path)

reports_dir = ROOT / "reports"
reports_dir.mkdir(exist_ok=True)
(reports_dir / "drift_week2.json").write_text(
    json.dumps({"drifted_metrics": drifted, "features": drift, "day2": m_d2}, indent=2)
)

uri = os.environ.get("MLFLOW_TRACKING_URI")
if uri:
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment("metric-anomaly-drift")
    with mlflow.start_run(run_name="iforest-retrained-week2"):
        mlflow.log_params({"n_estimators": 200, "max_samples": 512, "drifted_count": len(drifted)})
        mlflow.log_metrics({
            "d2_f1": m_d2["f1"],
            "d2_precision": m_d2["precision"],
            "d2_recall": m_d2["recall"],
            "threshold": threshold,
        })
        mlflow.sklearn.log_model(new_model, artifact_path="model", registered_model_name=MODEL_NAME)
        client = MlflowClient()
        versions = client.search_model_versions(f"name='{MODEL_NAME}'")
        if versions:
            latest = max(versions, key=lambda v: int(v.version))
            client.set_registered_model_alias(MODEL_NAME, "champion", latest.version)

print(f"Saved {out_path} (threshold={threshold:.4f})")
