"""Exploratory data analysis and STL decomposition for NAB machine temperature."""
import json
import math
import pathlib
import sys
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import adfuller

SRC_DIR = pathlib.Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common import ART, TRAIN_END, ensure_artifacts_dir, load_series, split_masks


def _safe_mean_abs(series: pd.Series):
    if series.empty:
        return None
    val = float(series.abs().mean())
    return None if math.isnan(val) or math.isinf(val) else val


def main() -> None:
    artifacts_dir = ensure_artifacts_dir()
    df, windows = load_series()

    if len(df) < 10:
        raise RuntimeError(f"Series too short for EDA: {len(df)} rows")

    print(f"Rows: {len(df)}  Range: {df.index.min()} -> {df.index.max()}")
    diffs = df.index.to_series().diff().dropna()
    median_dt = diffs.median() if not diffs.empty else pd.Timedelta(0)
    print(f"Median sampling interval: {median_dt}")

    print("Anomaly windows:")
    for s, e in windows:
        print(f"  {str(s)[:16]} -> {str(e)[:16]}")

    pos_count = int(df["label"].sum())
    print(f"Labelled points: {pos_count} ({df['label'].mean():.1%})")

    masks = split_masks(df.index)
    for k, mask in masks.items():
        mask_arr = np.asarray(mask, dtype=bool)
        if len(mask_arr) != len(df):
            raise ValueError(f"Mask '{k}' length {len(mask_arr)} != df length {len(df)}")
        sub = df.loc[mask_arr]
        sub_pos = int(sub["label"].sum()) if not sub.empty else 0
        sub_rate = float(sub["label"].mean()) if not sub.empty else 0.0
        print(f"{k:12s} rows={len(sub):6d} positives={sub_pos:5d} rate={sub_rate:.3f}")

    print("\nValue summary:\n", df["value"].describe().round(2).to_string())

    # STL with daily seasonality: 288 samples x 5 min = 24 h (guard for short series)
    period = 288
    if len(df) < period * 2:
        period = max(2, len(df) // 2)
        print(f"[WARN] Short series; adjusting STL period to {period}")

    series_for_stl = df["value"].interpolate(method="time").bfill().ffill()
    stl = STL(series_for_stl, period=period, robust=True).fit()
    resid = stl.resid

    resid_in = _safe_mean_abs(resid[df["label"] == 1])
    resid_out = _safe_mean_abs(resid[df["label"] == 0])

    print(f"\nSTL residual std: {float(resid.std()):.2f}")
    print(f"Mean |residual| inside windows:  {resid_in if resid_in is not None else 'N/A'}")
    print(f"Mean |residual| outside windows: {resid_out if resid_out is not None else 'N/A'}")

    adf_stat = None
    pval = None
    subsample = df["value"].dropna().to_numpy(dtype=float)[::6]
    if len(subsample) >= 12 and np.std(subsample) > 0:
        try:
            adf_stat, pval, *_ = adfuller(subsample, autolag="AIC")
            print(f"ADF statistic={adf_stat:.3f} p-value={pval:.4f}")
        except Exception as exc:
            print(f"[WARN] ADF test skipped due to error: {exc}")
    else:
        print("[WARN] ADF test skipped (insufficient variance or length)")

    fig, ax = plt.subplots(4, 1, figsize=(14, 10), sharex=True)
    try:
        for a, series, title in zip(
            ax,
            [df["value"], stl.trend, stl.seasonal, resid],
            ["value", "trend", "seasonal", "residual"],
        ):
            a.plot(series.index, series.to_numpy(), lw=0.6)
            a.set_title(title)
            for s, e in windows:
                a.axvspan(pd.Timestamp(s), pd.Timestamp(e), color="red", alpha=0.15)
        ax[0].axvline(TRAIN_END, color="k", ls="--")
        fig.tight_layout()
        fig.savefig(artifacts_dir / "eda_stl.png", dpi=90)
    finally:
        plt.close(fig)

    summary = {
        "rows": int(len(df)),
        "positives": pos_count,
        "stl_period": int(period),
        "resid_std": float(resid.std()),
        "resid_in": resid_in,
        "resid_out": resid_out,
        "adf_stat": None if adf_stat is None else float(adf_stat),
        "adf_pvalue": None if pval is None else float(pval),
    }
    summary_path = artifacts_dir / "eda_summary.json"
    with open(summary_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    print(f"Saved {artifacts_dir / 'eda_stl.png'} and {summary_path}")


if __name__ == "__main__":
    main()
