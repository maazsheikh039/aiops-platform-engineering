# Self-Healing AIOps Remediation Bot

Automated health-checking, Prometheus telemetry analysis, anomaly detection, and guard-railed container remediation service built as an installable Python package (`aiops-bot`) with both scheduled `systemd` execution and an Alertmanager v4 webhook receiver.

## Objectives
- Validate YAML runtime configurations strictly before touching infrastructure.
- Run concurrent HTTP health checks with transport/5xx retries and exponential backoff.
- Query Prometheus instant and range APIs, reshape metrics with `pandas`, and detect scrape-down, 5xx ratio, and rolling median/MAD latency anomalies.
- Enforce dry-run defaults, label allowlists (`aiops.managed=true`), cooldowns, hourly restart budgets, atomic state persistence, and post-restart verification.
- Provide offline unit/integration tests, structured JSON logs to `stderr`, JSON run reports, `systemd` timer scheduling, and webhook-driven remediation.

## Tools Used
- Python 3.12, `venv`, `setuptools`, `pyproject.toml`, Typer, Click
- `httpx`, `tenacity`, `pydantic` v2, `PyYAML`, `docker` SDK
- `pandas`, `numpy`
- `pytest`, `pytest-asyncio`, `respx`
- Docker, Docker Compose v2, Flask, `prometheus-client`, Prometheus, Alertmanager
- Linux `systemd` (`service` + `timer`), `journald`, `jq`, `curl`

## Key Skills Demonstrated
- **Platform & AIOps Engineering:** End-to-end observe -> detect -> decide -> act -> verify -> report control loop with graceful degradation when Prometheus is unavailable.
- **Reliability & Blast-Radius Control:** Restart-storm guardrails, atomic JSON state writes, `stderr`/`stdout` stream separation, and event-driven Alertmanager webhook handling.
- **Testability:** Injectable clocks and fake Docker clients paired with `respx` HTTP mocking and fixture-driven payload tests.

## Troubleshooting Log
- **Dependency pinning:** Kept `click` constrained to `8.1.x` for `typer` `0.12.x` CLI compatibility.
- **Retry classification:** Restricted retries in `health.py` to `httpx.TransportError` and HTTP 5xx (`TransientHTTPError`) so 4xx/config errors fail immediately.
- **False-positive tuning:** Paired leakage-free rolling median/MAD z-scores (`shift(1)`, `1.4826` scale, `min_std` floor) with an absolute latency floor and 5xx ratio threshold; aligned HTTP timeouts above slow-path latency.
- **Alertmanager routing:** Normalized `instance` (`host:port`) labels via `instance_to_service` before mapping to target containers and applying `Remediator` guardrails.
