# metricsad — Server Metrics Anomaly Detection Pipeline

Packaged Python (`src/`-layout) AIOps pipeline for detecting anomalies in 5-minute server fleet telemetry (`cpu`, `mem`, `disk_io`, `net`, `latency`) with a leakage-free rolling feature transformer, time-aware evaluation, hyperparameter tuning, validated CLI scoring, a PyTorch CPU autoencoder comparison, headless `nbconvert` reporting, wheel packaging, and a PSI/KS drift-retraining gate.

## Objectives
- Generate deterministic multi-host server telemetry with diurnal patterns and labelled CPU, memory, and I/O anomaly episodes.
- Engineer 27 leakage-free per-host rolling features (`RollingFeatures`) that preserve input row order and chronological splits.
- Compare unsupervised (`IsolationForest`), semi-supervised (PyTorch CPU `AutoEncoder`), and tuned supervised (`RandomForestClassifier`) models using precision-recall metrics and validation-selected thresholds.
- Ship a validated console script (`metricsad-score`), `pytest` leakage/CLI suite, headless HTML report, wheel release (`v0.1.0`), and drift gate (`scripts/drift_check.py`).

## Tools Used
- Python 3.12, `venv`, `setuptools` (`pyproject.toml`), `build`
- `numpy` 1.26.4, `pandas` 2.2.2, `scikit-learn` 1.5.1, `scipy` 1.13.1, `joblib` 1.4.2
- `torch` 2.3.1+cpu (`nn.Module`, `DataLoader`)
- `matplotlib` (`Agg`), `nbformat`, `nbconvert`, `ipykernel`
- `pytest`, `git`

## Key Skills Demonstrated
- **Leakage-Free Time-Series ML:** `shift(1)` per-host rolling statistics, chronological train/val/test splits, `TimeSeriesSplit` search, and look-ahead leakage tests.
- **Model Governance & Serving:** Persisted `joblib` pipelines with `model_meta.json` version/threshold contracts, strict input schema validation (`exit 2`), and clean-room wheel verification.
- **AIOps & Drift Operations:** Semi-supervised autoencoder baselines, headless reporting, PSI/KS drift gating (`reports/drift.json`), and optional `best_params` retraining.

## Troubleshooting Log
- **Look-ahead leakage:** Enforced past-only rolling windows with `v.shift(1).rolling(...)` and verified regression detection with `tests/test_features.py::test_no_lookahead_leakage`.
- **Unpickling & version drift:** Installed `metricsad` as a wheel into an isolated `/tmp` venv and recorded `sklearn` / `numpy` / `pandas` versions in `models/model_meta.json`.
- **PSI bin edges:** Deduplicated quantile edges with `np.unique` and clamped outer bounds to `-np.inf` / `+np.inf` before computing histograms.
