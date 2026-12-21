import os
import joblib
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, Field
from features import build_features, METRICS

MODEL_DIR = os.environ.get("MODEL_DIR", "/app/models")
clf = joblib.load(f"{MODEL_DIR}/ticket_clf.joblib")
det = joblib.load(f"{MODEL_DIR}/iforest.joblib")

app = FastAPI(title="NovaRetail AIOps inference API", version="1.0.0")


class Ticket(BaseModel):
    text: str = Field(min_length=3, max_length=2000)


class MetricPoint(BaseModel):
    timestamp: str
    cpu: float
    mem: float
    latency_ms: float
    error_rate: float
    req_rate: float


class MetricWindow(BaseModel):
    points: list[MetricPoint] = Field(min_length=16, max_length=1440)


@app.get("/health")
def health():
    return {"status": "ok", "models": ["ticket_clf", "iforest"], "detector_window": det["window"]}


@app.post("/v1/classify")
def classify(t: Ticket):
    proba = clf.predict_proba([t.text])[0]
    probs = {str(c): round(float(p), 4) for c, p in zip(clf.classes_, proba)}
    best = max(probs, key=probs.get)
    return {"category": best, "confidence": probs[best], "probabilities": probs}


@app.post("/v1/anomaly")
def anomaly(w: MetricWindow):
    df = pd.DataFrame([p.model_dump() for p in w.points])
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    feats = build_features(df, window=det["window"])[det["features"]]
    score = float(-det["model"].score_samples(feats.iloc[[-1]])[0])
    last = feats.iloc[-1]
    z = {m: round(float(last[f"{m}_zscore"]), 2) for m in METRICS}
    top = sorted(z, key=lambda k: abs(z[k]), reverse=True)[:2]
    return {
        "timestamp": str(df["timestamp"].iloc[-1]),
        "score": round(score, 4),
        "threshold": round(det["threshold"], 4),
        "is_anomaly": score > det["threshold"],
        "top_signals": {k: z[k] for k in top},
    }
