"""Leakage-safe lag, rolling, and calendar features for time-series anomaly detection."""
import numpy as np
import pandas as pd


def make_features(df: pd.DataFrame):
    """Build feature matrix X and aligned integer target y from df."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected pandas DataFrame, got {type(df).__name__}")
    if "value" not in df.columns:
        raise ValueError("DataFrame must contain a 'value' column.")
    if "label" not in df.columns:
        raise ValueError("DataFrame must contain a 'label' column.")
    if not isinstance(df.index, pd.DatetimeIndex):
        raise TypeError("DataFrame index must be a pd.DatetimeIndex.")

    work_df = df.sort_index()
    if work_df.index.has_duplicates:
        work_df = work_df.groupby(level=0).agg({"value": "mean", "label": "max"})

    v = pd.to_numeric(work_df["value"], errors="coerce").astype("float64")
    f = pd.DataFrame(index=work_df.index)
    f["value"] = v

    for lag in (1, 3, 6, 12):
        f[f"lag_{lag}"] = v.shift(lag)

    f["diff_1"] = v.diff(1)
    f["diff_12"] = v.diff(12)

    for win in (12, 36, 288):
        min_p = min(win, 2) if len(work_df) >= 2 else 1
        f[f"roll_mean_{win}"] = v.rolling(win, min_periods=min_p).mean()
        f[f"roll_std_{win}"] = v.rolling(win, min_periods=min_p).std()

    denom = f["roll_std_288"].replace(0.0, np.nan)
    f["zscore_288"] = ((v - f["roll_mean_288"]) / denom).fillna(0.0)
    f["dev_from_mean_36"] = v - f["roll_mean_36"]
    f["hour"] = work_df.index.hour.astype("float64")
    f["dayofweek"] = work_df.index.dayofweek.astype("float64")

    f = f.replace([np.inf, -np.inf], np.nan).dropna().astype("float64")
    y = pd.to_numeric(work_df.loc[f.index, "label"], errors="coerce").fillna(0).astype(int)

    if len(f) != len(y):
        raise RuntimeError(f"Feature/target length mismatch: {len(f)} vs {len(y)}")
    return f, y
