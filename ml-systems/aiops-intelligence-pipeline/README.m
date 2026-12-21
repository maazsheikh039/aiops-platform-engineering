# AIOps Intelligence Pipeline: Telemetry, Logs, NLP & Drift Rollout

End-to-end AIOps pipeline covering leakage-free metric feature engineering, Isolation Forest, PyTorch autoencoder attribution, Drain3 log mining with OR/AND fusion, TF-IDF ticket classification, MLflow model registry aliases, Dockerized FastAPI serving, and PSI/KS drift retraining[cite: 35, 36, 44, 48, 53, 57, 60, 68].

## Objectives
- Build shared trailing/cyclical telemetry features to eliminate training-serving skew[cite: 36, 44].
- Compare unsupervised metric detectors using budget-based thresholds, event recall, and per-signal reconstruction error[cite: 36, 46, 48, 51].
- Mine Drain3 log templates, fuse rare-event and metric signals, and route tickets with CV-tuned TF-IDF + Logistic Regression[cite: 35, 36, 53, 57].
- Track runs in MLflow, serve models in FastAPI (`aiops-api:1.1`), and retrain/redeploy when PSI signals regime drift[cite: 35, 36, 60, 65, 68, 73].

## Tools Used
- Python (`numpy`, `pandas`, `scipy`, `scikit-learn`, `torch`, `joblib`, `drain3`, `fastapi`, `uvicorn`, `pydantic`)[cite: 35, 37, 65]
- MLflow (`2.14.1` tracking server, SQLite backend, Model Registry aliases)[cite: 35, 37, 60]
- Docker & CLI (`docker`, `curl`, `jq`, `git`)[cite: 35, 37, 66, 76]

## Key Skills Demonstrated
- Event-level vs. point-level alerting trade-offs and alert-budget threshold selection[cite: 36, 46, 78].
- Multi-signal observability fusion and root-cause explanation on streaming telemetry[cite: 36, 51, 53].
- Production container networking debugging (`127.0.0.1` vs. `0.0.0.0`) and drift-gated model promotion[cite: 65, 66, 68, 73].

## Troubleshooting Log
- Repaired PDF OCR/LaTeX syntax defects across data generation, feature engineering, autoencoder training, MLflow CLI flags, and `validate.sh`[cite: 38, 45, 50, 60, 76].
- Fixed the container Uvicorn loopback bind issue so host-published port `8000` reaches the FastAPI service[cite: 65, 66].
- Pinned matching `scikit-learn`, `numpy`, `pandas`, and `joblib` versions inside `serving/requirements.txt` to avoid pickle/version drift[cite: 65, 74].
