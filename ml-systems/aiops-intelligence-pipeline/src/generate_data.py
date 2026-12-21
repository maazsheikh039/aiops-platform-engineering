#!/usr/bin/env python3
"""Generate deterministic synthetic AIOps datasets (seed 42)."""
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"

WEEK1_ANOMALIES = [
    (1200, 20, "cpu_spike"), (2500, 15, "latency_spike"), (3300, 30, "error_burst"),
    (4100, 60, "memory_leak"), (5200, 10, "cpu_spike"), (6000, 25, "latency_spike"),
    (6900, 20, "error_burst"), (7600, 45, "memory_leak"), (8400, 15, "cpu_spike"),
    (9300, 20, "latency_spike"),
]
WEEK2_ANOMALIES = [(500, 20, "cpu_spike"), (1500, 30, "error_burst"), (2300, 25, "latency_spike")]


def make_metrics(rng, start, minutes, anomalies, load_factor=1.0, latency_offset=0.0):
    t = np.arange(minutes)
    hour = (t % 1440) / 60.0
    daily = np.sin(2 * np.pi * (hour - 6) / 24)
    req = 400 * load_factor * (1 + 0.5 * daily) + rng.normal(0, 15, minutes)
    cpu = 20 + 0.08 * req + rng.normal(0, 3, minutes)
    mem = 55 + rng.normal(0, 1.5, minutes)
    lat = 80 + latency_offset + 0.05 * req + rng.normal(0, 6, minutes)
    err = np.clip(0.3 + rng.normal(0, 0.1, minutes), 0, None)
    label = np.zeros(minutes, dtype=int)
    kind_col = np.full(minutes, "none", dtype=object)
    for s, d, kind in anomalies:
        sl = slice(s, s + d)
        label[sl] = 1
        kind_col[sl] = kind
        if kind == "cpu_spike":
            cpu[sl] += rng.uniform(35, 50, d)
        elif kind == "latency_spike":
            lat[sl] *= rng.uniform(3, 5, d)
        elif kind == "error_burst":
            err[sl] += rng.uniform(5, 12, d)
            lat[sl] += 60
        elif kind == "memory_leak":
            mem[sl] += np.linspace(5, 35, d)
            lat[sl] += np.linspace(0, 80, d)
    return pd.DataFrame({
        "timestamp": pd.date_range(start, periods=minutes, freq="min"),
        "cpu": np.clip(cpu, 0, 100).round(2),
        "mem": np.clip(mem, 0, 100).round(2),
        "latency_ms": lat.round(1),
        "error_rate": err.round(3),
        "req_rate": req.round(1),
        "is_anomaly": label,
        "anomaly_type": kind_col,
    })


NORMAL = [
    lambda r: ("INFO", f"GET /api/orders/{r.integers(1000, 99999)} status=200 latency={r.integers(20, 120)}ms"),
    lambda r: ("INFO", f"User u{r.integers(1, 500)} logged in from 10.{r.integers(0, 255)}.{r.integers(0, 255)}.{r.integers(1, 255)}"),
    lambda r: ("DEBUG", f"Cache hit for key product:{r.integers(1, 5000)}"),
    lambda r: ("INFO", f"POST /api/checkout status=201 latency={r.integers(60, 250)}ms"),
    lambda r: ("INFO", f"Scheduled job {r.choice(['cleanup', 'report', 'sync'])} completed in {r.integers(100, 900)} ms"),
]
ANOMALOUS = {
    "cpu_spike": lambda r: ("WARN", f"Thread pool saturated active={r.integers(190, 200)} queued={r.integers(50, 400)}"),
    "latency_spike": lambda r: ("WARN", f"Slow query detected duration={r.integers(800, 3000)}ms table=orders"),
    "error_burst": lambda r: ("ERROR", f"Connection to db 10.0.3.{r.integers(10, 20)}:5432 failed: timeout after 3000ms"),
    "memory_leak": lambda r: ("WARN", f"GC pause {r.integers(200, 1500)}ms heap_used={r.integers(85, 99)}%"),
}


def make_logs(rng, df, path):
    lines, kinds = [], list(ANOMALOUS)
    for ts, kind in zip(df["timestamp"], df["anomaly_type"]):
        evts = [NORMAL[rng.integers(0, len(NORMAL))](rng) for _ in range(4)]
        if kind != "none":
            if rng.random() < 0.7:
                for _ in range(rng.integers(1, 4)):
                    evts.append(ANOMALOUS[kind](rng))
        elif rng.random() < 0.01:
            evts.append(ANOMALOUS[kinds[rng.integers(0, len(kinds))]](rng))
        secs = np.sort(rng.integers(0, 60, len(evts)))
        for sec, (level, msg) in zip(secs, evts):
            stamp = (ts + pd.Timedelta(seconds=int(sec))).strftime("%Y-%m-%dT%H:%M:%SZ")
            lines.append(f"{stamp} web-01 {level} {msg}")
    path.write_text("\n".join(lines) + "\n")
    return len(lines)


CATEGORIES = {
    "database": ["database", "postgres", "replication lag", "deadlock", "connection pool", "slow query", "missing index", "long transaction", "db failover", "query plan"],
    "network": ["dns resolution", "packet loss", "load balancer", "firewall rule", "vpn tunnel", "bgp session", "switch port", "tls handshake", "high jitter", "routing loop"],
    "application": ["500 error", "null pointer exception", "stack trace", "failed deployment", "new release", "api returns", "regression bug", "crash loop", "memory leak in service", "unhandled exception"],
    "infrastructure": ["disk full", "cpu saturation", "node not ready", "kubelet", "oom killed", "filesystem read only", "autoscaling", "hypervisor", "storage volume", "inode exhaustion"],
    "security": ["unauthorized access", "brute force", "suspicious login", "certificate expired", "malware", "privilege escalation", "port scan", "leaked credentials", "mfa bypass", "waf blocked"],
}
PREFIXES = ["Users report", "Alert:", "Customer complains about", "Monitoring shows", "Urgent:", "Intermittent"]
SERVICES = ["checkout", "payments", "search", "auth", "inventory"]
SUFFIXES = ["since 10:00", "after last change", "please investigate", "affecting EU region", "", "for 15 minutes"]


def make_tickets(rng, n_per_class=200, noise=0.05):
    rows, cats = [], list(CATEGORIES)
    for cat in cats:
        for _ in range(n_per_class):
            t1, t2 = rng.choice(CATEGORIES[cat], 2, replace=False)
            parts = [rng.choice(PREFIXES), t1, rng.choice(["and", "with", "plus", "causing"]), t2, "on", rng.choice(SERVICES)]
            if rng.random() < 0.3:
                other = cats[rng.integers(0, len(cats))]
                parts.append("also seeing " + str(rng.choice(CATEGORIES[other])))
            parts.append(rng.choice(SUFFIXES))
            text = " ".join(str(p) for p in parts if str(p)).strip()
            label = cat if rng.random() >= noise else cats[rng.integers(0, len(cats))]
            rows.append((text, label))
    order = rng.permutation(len(rows))
    df = pd.DataFrame([rows[i] for i in order], columns=["text", "category"])
    df.insert(0, "ticket_id", [f"INC{100000 + i}" for i in range(len(df))])
    return df


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)
    m1 = make_metrics(rng, "2024-05-01 00:00", 7 * 1440, WEEK1_ANOMALIES)
    m1.to_csv(DATA / "metrics.csv", index=False)
    n_lines = make_logs(rng, m1, DATA / "app.log")
    m2 = make_metrics(rng, "2024-05-08 00:00", 2 * 1440, WEEK2_ANOMALIES, load_factor=1.4, latency_offset=25.0)
    m2.to_csv(DATA / "metrics_week2.csv", index=False)
    tickets = make_tickets(rng)
    tickets.to_csv(DATA / "tickets.csv", index=False)
    print(f"metrics.csv rows={len(m1)} anomalies={int(m1.is_anomaly.sum())}")
    print(f"app.log lines={n_lines}")
    print(f"metrics_week2.csv rows={len(m2)} anomalies={int(m2.is_anomaly.sum())}")
    print(f"tickets.csv rows={len(tickets)} classes={tickets.category.nunique()}")


if __name__ == "__main__":
    main()
