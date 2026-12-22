"""Feature pipeline: chronological split, train-only scaling, sliding windows."""
import json
import numpy as np
import pandas as pd

FEATURES = ["cpu_pct", "mem_pct", "latency_ms", "error_rate_pct"]
TYPES = ["normal", "cpu_spike", "error_burst", "latency_degradation", "memory_leak"]
WINDOW = 32
DAY = 1440

def make_windows(arr: np.ndarray, window: int, stride: int) -> np.ndarray:
    if len(arr) < window:
        raise ValueError(f"need at least {window} rows, got {len(arr)}")
    starts = range(0, len(arr) - window + 1, stride)
    return np.stack([arr[s:s + window] for s in starts])

def fit_scaler(train_arr: np.ndarray):
    mean = train_arr.mean(axis=0)
    std = np.maximum(train_arr.std(axis=0), 1e-6)
    return mean, std

def main():
    df = pd.read_csv("data/telemetry.csv", parse_dates=["timestamp"])
    values = df[FEATURES].to_numpy(dtype=np.float64)
    labels = df["is_anomaly"].to_numpy()
    codes = np.array([TYPES.index(t) for t in df["anomaly_type"]])
    train, val, test = values[:5 * DAY], values[5 * DAY:7 * DAY], values[7 * DAY:]
    mean, std = fit_scaler(train)
    with open("data/scaler.json", "w") as f:
        json.dump({"features": FEATURES, "window": WINDOW, "mean": mean.tolist(), "std": std.tolist()}, f, indent=2)

    scale = lambda a: ((a - mean) / std).astype(np.float32)
    X_train = make_windows(scale(train), WINDOW, 2)
    X_val = make_windows(scale(val), WINDOW, 2)
    X_test = make_windows(scale(test), WINDOW, 1)
    y_test = make_windows(labels[7 * DAY:].reshape(-1, 1), WINDOW, 1).max(axis=(1, 2))
    type_test = make_windows(codes[7 * DAY:].reshape(-1, 1), WINDOW, 1).max(axis=(1, 2))
    np.savez_compressed("data/windows.npz", X_train=X_train, X_val=X_val, X_test=X_test, y_test=y_test, type_test=type_test)
    print("X_train", X_train.shape, "X_val", X_val.shape, "X_test", X_test.shape, "anom", int(y_test.sum()))

if __name__ == "__main__":
    main()
