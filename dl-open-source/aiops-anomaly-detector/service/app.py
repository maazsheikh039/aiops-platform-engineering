"""ONNX Runtime anomaly scoring service with Prometheus instrumentation."""
import json, os
from typing import List
import numpy as np
import onnxruntime as ort
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

MODEL_DIR = os.environ.get("MODEL_DIR", "/app/model")
SCALER_PATH = os.environ.get("SCALER_PATH", os.path.join(MODEL_DIR, "scaler.json"))
ORT_THREADS = int(os.environ.get("ORT_THREADS", "1"))

opts = ort.SessionOptions()
opts.intra_op_num_threads = ORT_THREADS
opts.inter_op_num_threads = 1
SESSION = ort.InferenceSession(os.path.join(MODEL_DIR, "ae.onnx"), sess_options=opts, providers=["CPUExecutionProvider"])
INPUT_NAME = SESSION.get_inputs()[0].name

with open(SCALER_PATH) as f:
    SCALER = json.load(f)
with open(os.path.join(MODEL_DIR, "threshold.json")) as f:
    THRESHOLD = float(json.load(f)["threshold"])
with open(os.path.join(MODEL_DIR, "model_config.json")) as f:
    CFG = json.load(f)

FEATURES = SCALER["features"]
MEAN = np.asarray(SCALER["mean"], dtype=np.float32)
STD = np.asarray(SCALER["std"], dtype=np.float32)
WINDOW, NF = int(CFG["window"]), int(CFG["n_features"])

SCORED = Counter("anomaly_windows_scored_total", "Telemetry windows scored")
FLAGGED = Counter("anomaly_windows_flagged_total", "Windows flagged as anomalous")
INFER = Histogram("anomaly_inference_seconds", "ONNX Runtime inference latency", buckets=(0.0005, 0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5))
LAST = Gauge("anomaly_last_score", "Most recent anomaly score")

class WindowIn(BaseModel):
    window: List[List[float]]

class BatchIn(BaseModel):
    windows: List[List[List[float]]]

app = FastAPI(title="aiops-anomaly-detector", version="1.0")

def _to_array(obj) -> np.ndarray:
    try:
        return np.asarray(obj, dtype=np.float32)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=f"ragged input: {e}")

def _score(batch: np.ndarray):
    if batch.ndim != 3 or batch.shape[1:] != (WINDOW, NF):
        raise HTTPException(status_code=422, detail=f"expected shape (batch, {WINDOW}, {NF}), got {tuple(batch.shape)}")
    x = ((batch - MEAN) / STD).astype(np.float32)
    with INFER.time():
        recon = SESSION.run(None, {INPUT_NAME: x})[0]
    per_feature = ((recon - x) ** 2).mean(axis=1)
    scores = per_feature.mean(axis=1)
    flags = scores > THRESHOLD
    SCORED.inc(len(scores)); FLAGGED.inc(int(flags.sum())); LAST.set(float(scores[-1]))
    return scores, flags, per_feature

@app.get("/health")
def health():
    return {"status": "ok", "run_id": CFG["run_id"], "threshold": THRESHOLD, "window": WINDOW, "features": FEATURES, "ort_threads": ORT_THREADS}

@app.post("/score")
def score(req: WindowIn):
    scores, flags, per_feature = _score(_to_array([req.window]))
    return {"score": round(float(scores[0]), 6), "threshold": round(THRESHOLD, 6), "is_anomaly": bool(flags[0]), "top_feature": FEATURES[int(per_feature[0].argmax())]}

@app.post("/score_batch")
def score_batch(req: BatchIn):
    scores, flags, _ = _score(_to_array(req.windows))
    return {"scores": scores.tolist(), "is_anomaly": flags.tolist()}

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
