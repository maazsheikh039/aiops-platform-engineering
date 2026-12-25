# Gated Incident Predictor MLOps Pipeline on Kubernetes

End-to-end model lifecycle for a microservice incident predictor: SHA-256 dataset validation, SQLite-backed MLflow tracking and alias promotion (`champion`, `challenger`, `previous`), a Pydantic-validated FastAPI service with Prometheus metrics, non-root Docker builds, `kind` rolling updates/rollbacks, PSI/KS drift monitoring, and automated champion/challenger gating.

## Objectives
- Fingerprint and validate telemetry datasets before training or promotion.
- Track hyperparameters, data hashes, signatures, and F1-tuned thresholds in MLflow.
- Serve a self-contained artifact behind separate liveness (`/healthz`) and readiness (`/readyz`) probes.
- Detect covariate and concept drift, retrain on combined regimes, and gate rollouts automatically.

## Tools Used
- Python 3, NumPy, pandas, SciPy, scikit-learn, joblib, MLflow
- FastAPI, Uvicorn, Pydantic, prometheus-client, pytest, httpx, requests
- Docker, `kind`, `kubectl`, jq, bash

## Key Skills Demonstrated
- **Reproducible ML Lineage**: Manifest checksums, stratified splits, idempotent registry registration, and alias-driven promotion.
- **Operable Inference Services**: Input range validation, readiness gating on model load, Prometheus histograms/counters, and contract tests.
- **Kubernetes Rollout Safety**: Non-root security contexts, read-only root filesystems, `maxUnavailable: 0`, and diagnosing `ImagePullBackOff` / readiness failures.
- **Drift-Triggered Retraining**: PSI/KS reporting, delayed-label evaluation, and no-forgetting champion/challenger gates.

## Troubleshooting Log
- **Broken PDF extraction syntax**: Fixed missing underscores in feature names (`mem_util`, `io_wait`, `error_rate`), `kind` API version (`v1alpha4`), `Dockerfile` flags, and `jq` / `kubectl` quoting.
- **Corrupted telemetry gate**: Verified `validate_data.py` exits non-zero on out-of-range and `NaN` inputs.
- **Failed Kubernetes rollouts**: Verified `maxUnavailable: 0` and `/readyz` kept traffic healthy during `ImagePullBackOff` and bad `MODEL_DIR` drills prior to rollback.
