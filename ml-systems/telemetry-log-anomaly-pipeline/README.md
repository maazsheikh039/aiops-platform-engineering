# Operational Telemetry & Log Anomaly Detection Pipeline

End-to-end AIOps anomaly detection, experiment tracking, explainability, and REST serving pipeline built on Numenta Anomaly Benchmark (NAB) machine temperature telemetry and LogHub BGL system logs.

## Objectives
- Convert incident windows into point-level labels and evaluate under strict chronological splits without autocorrelation leakage.
- Engineer causal lag, rolling-window, deviation, and calendar features for imbalanced tabular classification.
- Benchmark XGBoost and LightGBM baselines, tune LightGBM via Optuna with nested MLflow tracking, and register the champion model with alias-based promotion.
- Generate global and local TreeSHAP explanations with additivity verification for operator and audit review.
- Compare unsupervised PyTorch reconstruction autoencoders and Isolation Forest using both AUC and false-alarm episode rates.
- Detect metadata target leakage in log anomaly classifiers and serve the registered champion model over HTTP with schema enforcement.

## Tools Used
- Python (`pandas`, `numpy`, `scipy`, `scikit-learn`, `statsmodels`, `xgboost`, `lightgbm`, `optuna`, `shap`, `torch`, `matplotlib`, `joblib`)
- MLflow (`2.16.2` tracking server, Model Registry aliases, `mlflow models serve`)
- Docker (`ghcr.io/mlflow/mlflow:v2.16.2` with SQLite backend)
- CLI & Utilities (`git`, `curl`, `jq`, `bash`)

## Key Skills Demonstrated
- Leakage-free time-series splitting, STL decomposition, and PR-AUC / event-level evaluation on imbalanced telemetry.
- Bayesian hyperparameter optimization and alias-driven model lifecycle management.
- Model explainability (TreeSHAP) and target-leakage auditing on structured/unstructured log data.
- Reproducible feature parity between training and REST inference (`dataframe_split` + signature checks).

## Troubleshooting Log
- Fixed malformed environment/Docker/Git CLI flags and OCR/syntax defects in lab snippets (`libgomp1`, `env.sh` self-sourcing, `docker run` flags, sparse checkout syntax, `__pycache__/`, `check_lab.sh` run counter `N`).
- Enforced `mlflow.set_experiment()` ordering prior to `start_run()` so runs do not fall back to the Default experiment.
- Verified CPU-only PyTorch wheel installation and signature-enforced `400 BAD REQUEST` handling on missing feature columns.
