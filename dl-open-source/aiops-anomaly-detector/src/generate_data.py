"""Generate 14 days of synthetic service telemetry with labelled incidents."""
import numpy as np
import pandas as pd

DAY = 1440
rng = np.random.default_rng(42)
n = 14 * DAY
t = np.arange(n)
daily = np.sin(2 * np.pi * t / DAY - np.pi / 2)
peak = np.clip(daily, 0, None)

cpu = 35 + 20 * daily + rng.normal(0, 3, n)
mem = 55 + 5 * daily + rng.normal(0, 1.5, n)
lat = 120 + 40 * peak + rng.normal(0, 8, n)
err = 0.5 + 0.2 * peak + np.abs(rng.normal(0, 0.1, n))

is_anomaly = np.zeros(n, dtype=int)
anomaly_type = np.array(["normal"] * n, dtype=object)

EVENTS = [
    (7, 10, 60, "cpu_spike"),
    (7, 20, 120, "latency_degradation"),
    (8, 3, 60, "error_burst"),
    (8, 14, 180, "memory_leak"),
    (9, 9, 90, "cpu_spike"),
    (9, 18, 90, "latency_degradation"),
    (10, 6, 60, "error_burst"),
    (10, 15, 150, "memory_leak"),
    (11, 11, 120, "cpu_spike"),
    (12, 2, 150, "latency_degradation"),
    (12, 13, 90, "error_burst"),
    (13, 8, 180, "memory_leak"),
]
for day, hour, dur, kind in EVENTS:
    s = day * DAY + hour * 60
    sl = slice(s, s + dur)
    if kind == "cpu_spike":
        cpu[sl] += 40
    elif kind == "latency_degradation":
        lat[sl] *= 3
    elif kind == "error_burst":
        err[sl] += 8
    elif kind == "memory_leak":
        mem[sl] += np.linspace(0, 35, dur)
    is_anomaly[sl] = 1
    anomaly_type[sl] = kind

df = pd.DataFrame({
    "timestamp": pd.date_range("2024-03-01", periods=n, freq="min"),
    "cpu_pct": np.clip(cpu, 0, 100),
    "mem_pct": np.clip(mem, 0, 100),
    "latency_ms": lat,
    "error_rate_pct": err,
    "is_anomaly": is_anomaly,
    "anomaly_type": anomaly_type,
})
df.to_csv("data/telemetry.csv", index=False, float_format="%.4f")
print(f"rows={len(df)} anomalous_minutes={int(df.is_anomaly.sum())}")
for kind, cnt in sorted(df[df.is_anomaly == 1].anomaly_type.value_counts().items()):
    print(f"  {kind:22s} {cnt}")
