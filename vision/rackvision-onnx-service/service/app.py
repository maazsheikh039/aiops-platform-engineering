import io
import os
import time
import numpy as np
from fastapi import FastAPI, File, HTTPException, Response, UploadFile
from PIL import Image, UnidentifiedImageError
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from ort_detector import OrtDetector

MODEL_PATH = os.getenv("MODEL_PATH", "/app/model.onnx")
MODEL_VERSION = os.getenv("MODEL_VERSION", "rackvision-v1")
CONF = float(os.getenv("CONF_THRESHOLD", "0.25"))
MAX_BYTES = 5 * 1024 * 1024

detector = OrtDetector(MODEL_PATH, conf=CONF, iou=0.5)
REQS = Counter("cv_requests_total", "Prediction requests", ["status"])
LAT = Histogram("cv_inference_seconds", "Model inference latency", buckets=(0.005, 0.01, 0.02, 0.04, 0.08, 0.16, 0.32, 0.64, 1.28))
DETS = Counter("cv_detections_total", "Detections returned, by class", ["class_name"])
CONFH = Histogram("cv_detection_confidence", "Confidence of returned detections", buckets=(0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0))
BRIGHT = Histogram("cv_input_brightness", "Mean grayscale brightness", buckets=(16, 32, 48, 64, 80, 96, 128, 160, 255))
EMPTY = Counter("cv_empty_predictions_total", "Requests that returned zero detections")

app = FastAPI(title="RackVision detector")


@app.get("/healthz")
def healthz():
    return {"status": "ok", "model": MODEL_VERSION, "classes": detector.names, "imgsz": detector.imgsz, "conf_threshold": CONF}


@app.post("/predict")
def predict(file: UploadFile = File(...)):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        REQS.labels(status="too_large").inc()
        raise HTTPException(status_code=413, detail="image larger than 5 MB")
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
        img = img.convert("RGB")
    except (UnidentifiedImageError, OSError):
        REQS.labels(status="bad_request").inc()
        raise HTTPException(status_code=400, detail="file is not a decodable image")
    brightness = float(np.asarray(img.convert("L"), dtype=np.float32).mean())
    t0 = time.perf_counter()
    dets = detector(img)
    dt = time.perf_counter() - t0
    LAT.observe(dt)
    BRIGHT.observe(brightness)
    REQS.labels(status="ok").inc()
    if not dets:
        EMPTY.inc()
    for d in dets:
        DETS.labels(class_name=d["class_name"]).inc()
        CONFH.observe(d["confidence"])
    return {"model": MODEL_VERSION, "inference_ms": round(dt * 1000, 2), "image_size": list(img.size), "brightness": round(brightness, 1), "detections": dets}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
