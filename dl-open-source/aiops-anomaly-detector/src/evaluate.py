"""Calibrate the threshold on validation data and evaluate on the test week."""
import argparse, json, os
import numpy as np
import torch
import mlflow
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from model import WindowAutoencoder
from features import TYPES

p = argparse.ArgumentParser()
p.add_argument("--model-dir", required=True)
p.add_argument("--percentile", type=float, default=99.5)
args = p.parse_args()

cfg = json.load(open(f"{args.model_dir}/model_config.json"))
model = WindowAutoencoder(cfg["window"], cfg["n_features"], cfg["hidden"], cfg["bottleneck"])
model.load_state_dict(torch.load(f"{args.model_dir}/ae.pt", weights_only=True))
model.eval()

data = np.load("data/windows.npz")
def score(X):
    with torch.no_grad():
        r = model(torch.from_numpy(X)).numpy()
    return ((r - X) ** 2).mean(axis=(1, 2)).astype(np.float64)

val_err, test_err = score(data["X_val"]), score(data["X_test"])
thr = float(np.percentile(val_err, args.percentile))
y, types = data["y_test"], data["type_test"]
pred = (test_err > thr).astype(int)
prec = precision_score(y, pred, zero_division=0)
rec = recall_score(y, pred, zero_division=0)
f1 = f1_score(y, pred, zero_division=0)
tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
fpr = fp / (fp + tn)
per_type = {name: float(pred[types == code].mean()) for code, name in enumerate(TYPES[1:], start=1)}

np.save(f"{args.model_dir}/test_scores.npy", test_err)
result = {"threshold": thr, "percentile": args.percentile, "precision": prec, "recall": rec, "f1": f1, "fpr": fpr}
with open(f"{args.model_dir}/threshold.json", "w") as f:
    json.dump(result, f, indent=2)

mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
with mlflow.start_run(run_id=cfg["run_id"]):
    mlflow.log_metrics({**{k: v for k, v in result.items() if k != "percentile"}, **{f"recall_{k}": v for k, v in per_type.items()}})
    mlflow.log_param("threshold_percentile", args.percentile)
    mlflow.log_artifact(f"{args.model_dir}/threshold.json")
print(f"thr={thr:.4f} p={prec:.3f} r={rec:.3f} f1={f1:.3f}")
