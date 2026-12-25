# Telemetry Anomaly Detection & Root-Cause Scoring Engine

From-scratch NumPy and SciPy AIOps scoring suite implementing z-score standardization, ridge regression, gradient-checked logistic regression, rank-based evaluation metrics, SVD-based PCA anomaly scoring, Cholesky multivariate Gaussian detection, a softmax MLP trained with Adam, and a deterministic batch scorer.

## Objectives
- Implement core statistical, optimization, and anomaly-scoring primitives without relying on opaque high-level estimators.
- Enforce leakage-free preprocessing (train-only fitting for supervised models; normal-only fitting for PCA and Gaussian baselines).
- Validate analytic gradients, linear-algebra identities, and statistical thresholds against reference libraries (`scikit-learn`, `scipy`).
- Package models into a deterministic, input-validated batch scoring CLI with automated regression tests.

## Tools Used
- Python 3, NumPy, SciPy (`linalg`, `stats`, `special`), pandas, scikit-learn, pytest
- Linux CLI, virtual environments, JSON model/report artifacts

## Key Skills Demonstrated
- **Numerical Optimization & Conditioning**: Hessian eigenvalue bounds, condition-number diagnostics, normal equations vs. `lstsq`, L2 ridge shrinkage, and finite-difference gradient checking.
- **Calibrated Alerting & Evaluation**: Mann-Whitney U ROC AUC with tie handling, cost-sensitive threshold selection, and fold-scoped k-fold cross-validation.
- **Unsupervised Telemetry Modeling**: Thin-SVD PCA reconstruction error, lower-triangular Cholesky Mahalanobis distance, chi-square tail calibration, and singular-covariance handling.
- **Production ML Engineering**: Softmax MLP backpropagation with Adam, schema/NaN input validation, deterministic JSON reporting, and `pytest` math invariants.

## Troubleshooting Log
- **Raw gradient-descent divergence**: Unscaled telemetry with `lr=0.01` exceeded the `2/L` stability bound and overflowed; standardized inputs reduced condition number and restored convergence.
- **Singular covariance matrix**: Adding a zero-variance `replicas` gauge caused Cholesky decomposition to raise `LinAlgError`; verified `--shrink` as a temporary patch and confirmed dropping constant columns is the proper fix.
- **Malformed telemetry batches**: Missing columns and `NaN` values are rejected explicitly with non-zero exit codes rather than imputed silently.
- **PDF/OCR & test-fixture fixes**: Restored `error_rate` naming, `np.logaddexp` / max-shifted `softmax` stability, `Standardizer` fitted-attribute consistency (`mean_`, `std_`), and matching row counts in `test_logreg_gradient`.
