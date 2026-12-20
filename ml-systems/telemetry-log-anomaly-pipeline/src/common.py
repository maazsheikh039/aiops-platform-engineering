"""Shared helpers for the AIOps advanced ML lab."""
import json
import os
import pathlib
import pandas as pd

BASE = pathlib.Path(os.environ.get("LAB_HOME", pathlib.Path.home() / "aiops-lab")).resolve()
NAB = BASE / "data" / "NAB"
SERIES = "realKnownCause/machine_temperature_system_failure.csv"
ART = BASE / "artifacts"
EXPERIMENT = "aiops-machine-temp"
MODEL_NAME = "machine-temp-anomaly"

INNER_END = pd.Timestamp("2014-01-20")
TRAIN_END = pd.Timestamp("2014-02-01")


def ensure_artifacts_dir() -> pathlib.Path:
    ART.mkdir(parents=True, exist_ok=True)
    return ART


def _to_naive_timestamp(ts) -> pd.Timestamp:
    parsed = pd.Timestamp(ts)
    if parsed.tzinfo is not None:
        parsed = parsed.tz_convert("UTC").tz_localize(None)
    return parsed


def load_series():
    series_path = NAB / "data" / SERIES
    labels_path = NAB / "labels" / "combined_windows.json"
    if not series_path.is_file():
        raise FileNotFoundError(f"NAB series CSV not found: {series_path}")
    if not labels_path.is_file():
        raise FileNotFoundError(f"NAB labels JSON not found: {labels_path}")

    df = pd.read_csv(series_path, parse_dates=["timestamp"])
    df["timestamp"] = df["timestamp"].map(_to_naive_timestamp)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["timestamp", "value"]).set_index("timestamp").sort_index()
    if df.index.has_duplicates:
        df = df.groupby(level=0)["value"].mean().to_frame(name="value")

    with open(labels_path, "r", encoding="utf-8") as fh:
        windows = json.load(fh)[SERIES]

    df["label"] = 0
    for start, end in windows:
        s_ts, e_ts = _to_naive_timestamp(start), _to_naive_timestamp(end)
        if e_ts < s_ts:
            s_ts, e_ts = e_ts, s_ts
        df.loc[(df.index >= s_ts) & (df.index <= e_ts), "label"] = 1

    ensure_artifacts_dir()
    return df, windows


def split_masks(index):
    dt_index = pd.DatetimeIndex(index).map(_to_naive_timestamp)
    return {
        "inner_train": dt_index < INNER_END,
        "inner_valid": (dt_index >= INNER_END) & (dt_index < TRAIN_END),
        "train": dt_index < TRAIN_END,
        "test": dt_index >= TRAIN_END,
    }
