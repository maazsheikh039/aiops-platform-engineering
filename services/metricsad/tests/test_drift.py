from pathlib import Path
import pytest

from metricsad.data import generate
from scripts.drift_check import main as drift_main


def test_drift_gate_passes_undrifted_and_fails_drifted(tmp_path):
    repo_root = Path(__file__).resolve().parents[1]
    model_path = repo_root / "models" / "model.joblib"
    meta_path = repo_root / "models" / "model_meta.json"
    train_csv = repo_root / "data" / "metrics.csv"
    baseline_csv = repo_root / "data" / "new_week.csv"

    if not (model_path.exists() and meta_path.exists() and train_csv.exists() and baseline_csv.exists()):
        pytest.skip("Requires trained model artifacts and generated datasets")

    # 1. Undrifted new_week.csv must pass (exit 0)
    ok_out = tmp_path / "drift_ok.json"
    rc_ok = drift_main(
        [
            "--train-csv", str(train_csv),
            "--baseline-csv", str(baseline_csv),
            "--input-csv", str(baseline_csv),
            "--model", str(model_path),
            "--meta", str(meta_path),
            "--out", str(ok_out),
        ]
    )
    assert rc_ok == 0

    # 2. Drifted week (net * 1.6, cpu + 10) must fail gate (exit 1)
    drifted_df = generate(days=7, seed=99, start="2024-03-01")
    drifted_df["net"] = (drifted_df["net"] * 1.6).round(2)
    drifted_df["cpu"] = (drifted_df["cpu"] + 10.0).clip(0, 100).round(2)
    drifted_csv = tmp_path / "drifted.csv"
    drifted_df.to_csv(drifted_csv, index=False)

    bad_out = tmp_path / "drift_bad.json"
    rc_bad = drift_main(
        [
            "--train-csv", str(train_csv),
            "--baseline-csv", str(baseline_csv),
            "--input-csv", str(drifted_csv),
            "--model", str(model_path),
            "--meta", str(meta_path),
            "--out", str(bad_out),
        ]
    )
    assert rc_bad == 1
