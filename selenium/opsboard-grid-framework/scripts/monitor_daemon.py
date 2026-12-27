#!/usr/bin/env python3
"""Run synthetic_monitor.py every 30s (alternating browsers) and serve /metrics."""
import http.server
import json
import os
import pathlib
import socketserver
import subprocess
import sys
import threading
import time

from framework.anomaly import zscore_anomalies

PORT = int(os.environ.get("METRICS_PORT", "9105"))
INTERVAL_S = int(os.environ.get("MONITOR_INTERVAL_S", "30"))
ARTIFACTS = pathlib.Path(os.environ.get("ARTIFACTS_DIR", "/app/artifacts"))
JSONL_PATH = ARTIFACTS / "synthetic.jsonl"
PROM_PATH = ARTIFACTS / "synthetic.prom"
SERVED_PROM = pathlib.Path("/tmp/served_metrics.prom")


class MetricsHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?", 1)[0] != "/metrics":
            self.send_response(404)
            self.end_headers()
            return
        body = SERVED_PROM.read_bytes() if SERVED_PROM.exists() else b""
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


def load_history_by_browser(browser):
    if not JSONL_PATH.exists():
        return []
    vals = []
    for line in JSONL_PATH.read_text().splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("browser") == browser and rec.get("ok"):
            m = rec.get("steps", {}).get("metrics_s")
            if isinstance(m, (int, float)):
                vals.append(float(m))
    return vals


def write_served_metrics(browser):
    base_prom = PROM_PATH.read_text() if PROM_PATH.exists() else ""
    history = load_history_by_browser(browser)
    flagged_indices = set(zscore_anomalies(history, window=10, threshold=3.0))
    anomaly = 1 if (len(history) > 10 and (len(history) - 1) in flagged_indices) else 0

    extra = (
        "# HELP opsboard_synthetic_metrics_anomaly 1 when latest metrics_s is anomalous.\n"
        "# TYPE opsboard_synthetic_metrics_anomaly gauge\n"
        f'opsboard_synthetic_metrics_anomaly{{browser="{browser}"}} {anomaly}\n'
    )
    SERVED_PROM.parent.mkdir(parents=True, exist_ok=True)
    SERVED_PROM.write_text(base_prom + extra)


def monitor_loop():
    browsers = ["chrome", "firefox"]
    idx = 0
    while True:
        browser = browsers[idx % len(browsers)]
        idx += 1
        cmd = [
            sys.executable,
            "/app/scripts/synthetic_monitor.py",
            "--browser",
            browser,
            "--jsonl",
            str(JSONL_PATH),
            "--prom",
            str(PROM_PATH),
        ]
        try:
            subprocess.run(cmd, check=False)
        except Exception as exc:
            print(f"[monitor] run error: {exc}", file=sys.stderr)
        write_served_metrics(browser)
        time.sleep(INTERVAL_S)


def main():
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    write_served_metrics("chrome")
    server = socketserver.ThreadingTCPServer(("0.0.0.0", PORT), MetricsHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"[monitor] serving /metrics on :{PORT}, interval={INTERVAL_S}s", flush=True)
    monitor_loop()


if __name__ == "__main__":
    main()
