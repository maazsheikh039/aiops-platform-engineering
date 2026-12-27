"""Drift-aware retraining gate using KS tests, PSI, and model alert rates."""
import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from metricsad.data import METRICS, generate, load_csv, time_split
from metricsad.model import build_rf_pipeline, evaluate, split_xy


def compute_psi(expected, actual, bins=10):
    """Compute Population Stability Index using quantile bins from expected."""
    expected = np.asarray(expected, dtype=float)
    actual = np.asarray(actual, dtype=float)
    quantiles = np.linspace(0, 100, bins + 1)
    edges = np.percentile(expected, quantiles)
    edges[0] = -np.inf
    edges[-1] = np.inf
    edges = np.unique(edges)
    if len(edges) < 3:
        return 0.0

    exp_counts, _ = np.histogram(expected, bins=edges)
    act_counts, _ = np.histogram(actual, bins=edges)

    eps = 1e-6
    exp_pct = np.clip(exp_counts / max(len(expected), 1), eps, None)
    act_pct = np.clip(act_counts / max(len(actual), 1), eps, None)
    return float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))


def score_alert_rate(pipe, df, threshold):
    X = df.drop(columns=["label"], errors="ignore")
    scores = pipe.predict_proba(X)[:, 1]
    preds = (scores >= threshold).astype(int)
    return float(preds.mean()), int(preds.sum()), scores


def main(argv=None):
    p = argparse.ArgumentParser(description="Check metric drift and optionally retrain")
    p.add_argument("--train-csv", default="data/metrics.csv")
    p.add_argument("--baseline-csv", default="data/new_week.csv")
    p.add_argument("--model", default="models/model.joblib")
    p.add_argument("--meta", default="models/model_meta.json")
    p.add_argument("--out", default="reports/drift.json")
    p.add_argument("--psi-threshold", type=float, default=0.2)
    p.add_argument("--seed", type=int, default=99)
    p.add_argument("--start", default="2024-03-01")
    p.add_argument("--days", type=int, default=7)
    p.add_argument("--input-csv", default=None, help="optional pre-generated drifted CSV")
    p.add_argument("--retrain", action="store_true", help="refit tuned RF on recent data if drifted")
    args = p.parse_args(argv)

    with open(args.meta) as f:
        meta = json.load(f)
    threshold = float(meta["threshold"])
    pipe = joblib.load(args.model)

    train_df, _, _ = time_split(load_csv(args.train_csv))
    baseline_df = load_csv(args.baseline_csv)

    if args.input_csv:
        drifted_df = load_csv(args.input_csv)
    else:
        drifted_df = generate(days=args.days, seed=args.seed, start=args.start)
        drifted_df["net"] = (drifted_df["net"] * 1.6).round(2)
        drifted_df["cpu"] = np.clip(drifted_df["cpu"] + 10.0, 0, 100).round(2)

    metrics_report = {}
    max_psi = 0.0
    for m in METRICS:
        ks_stat, ks_p = ks_2samp(train_df[m].to_numpy(), drifted_df[m].to_numpy())
        psi = compute_psi(train_df[m].to_numpy(), drifted_df[m].to_numpy(), bins=10)
        max_psi = max(max_psi, psi)
        metrics_report[m] = {
            "ks_stat": float(ks_stat),
            "ks_pvalue": float(ks_p),
            "psi": psi,
            "psi_exceeded": bool(psi > args.psi_threshold),
        }

    baseline_rate, baseline_alerts, _ = score_alert_rate(pipe, baseline_df, threshold)
    drifted_rate, drifted_alerts, drifted_scores = score_alert_rate(pipe, drifted_df, threshold)
    retraining_required = bool(max_psi > args.psi_threshold)

    report = {
        "psi_threshold": args.psi_threshold,
        "max_psi": max_psi,
        "retraining_required": retraining_required,
        "alert_rate": {
            "baseline_new_week": baseline_rate,
            "baseline_alerts": baseline_alerts,
            "drifted_week": drifted_rate,
            "drifted_alerts": drifted_alerts,
            "delta": drifted_rate - baseline_rate,
        },
        "metrics": metrics_report,
    }

    if args.retrain and retraining_required:
        best_params = meta.get("best_params", {})
        window = int(best_params.get("features__window", 12))
        rf_params = {
            k.removeprefix("clf__"): v
            for k, v in best_params.items()
            if k.startswith("clf__")
        }
        recent_df = pd.concat([train_df, drifted_df], ignore_index=True)
        X_rec, y_rec = split_xy(recent_df)
        retrained = build_rf_pipeline(window=window, **rf_params).fit(X_rec, y_rec)
        joblib.dump(retrained, args.model, compress=3)
        post_rate, post_alerts, post_scores = score_alert_rate(retrained, drifted_df, threshold)
        post_eval = evaluate(drifted_df["label"].to_numpy(), post_scores, threshold)
        report["retrain"] = {
            "performed": True,
            "rows_used": int(len(recent_df)),
            "post_drifted_alert_rate": post_rate,
            "post_drifted_alerts": post_alerts,
            "post_drifted_eval": post_eval,
        }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2))

    print(
        f"max_psi={max_psi:.3f} threshold={args.psi_threshold:.2f} "
        f"retraining_required={retraining_required}"
    )
    print(
        f"alert_rate: new_week={baseline_rate:.4f} ({baseline_alerts}) "
        f"drifted={drifted_rate:.4f} ({drifted_alerts})"
    )
    return 1 if retraining_required else 0


if __name__ == "__main__":
    sys.exit(main())
