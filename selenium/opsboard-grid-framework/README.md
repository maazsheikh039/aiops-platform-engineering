# OpsBoard Selenium Grid 4 Automation & Synthetic Monitoring Framework

Containerized UI regression suite and synthetic browser monitor for the Flask **OpsBoard** dashboard, built on Selenium Grid 4 (Chrome and Firefox nodes), Docker Compose, Python/Pytest, Page Object Model, `pytest-xdist`, JUnit reporting, and a Prometheus textfile exporter.

## Objectives
- Run a containerized OpsBoard target with deliberate AJAX delays, JS dialogs, iframes, multi-window flows, hover tooltips, DOM re-rendering, file uploads, and latency/reset fault injection.
- Drive remote Chrome and Firefox sessions through a centralized `webdriver.Remote` factory with `LocalFileDetector` and `se:name` capabilities.
- Replace implicit sleeps with explicit waits, custom expected conditions, Page Objects, cookie-injected login fixtures, API cross-checks, and automatic failure screenshots/DOM dumps.
- Execute parallel cross-browser matrices with JUnit summaries, synthetic SLO monitoring (JSONL + Prometheus metrics), rolling z-score anomaly detection, and a containerized 30-second monitor daemon on `:9105`.

## Tools Used
- Docker Engine & Compose v2 (`selenium/hub:4.21.0`, `selenium/node-chrome:4.21.0`, `selenium/node-firefox:4.21.0`, `python:3.12-slim`)
- Python 3.12, Flask 3.0.3, `requests` 2.32.3
- Selenium 4.21.0, `pytest` 8.2.2, `pytest-xdist` 3.6.1
- `jq`, `curl`, `file`

## Key Skills Demonstrated
- **Grid Networking & Driver Engineering:** Host-vs-container DNS isolation (`BASE_URL=http://opsboard:5000` vs `API_URL=http://localhost:5000`), `shm_size: 1gb`, and remote file uploads.
- **Resilient UI Architecture:** Truthy custom `WebDriverWait` conditions, `StaleElementReferenceException` recovery via `EC.staleness_of` + `data-id`, POM encapsulation, and failure hook artefacts.
- **AIOps Synthetic Monitoring:** Step timings, Navigation/Resource Timing, SLO breach exit codes (`0`/`1`/`2`), JUnit gates, and rolling z-score anomaly alerting (`std == 0` safe).

## Troubleshooting Log
- **Grid DNS & `ERR_CONNECTION_REFUSED`:** Browser containers cannot reach the app via `localhost`; point `BASE_URL` at the Compose service name `opsboard`.
- **Falsy `0.0` wait timeouts:** Return stripped numeric strings from `element_text_is_number` so `WebDriverWait.until()` does not treat `0.0` as falsy.
- **Stale elements & zero-variance drift:** Wait for `EC.staleness_of` and compare `data-id` after refresh; guard `std == 0.0` in `zscore_anomalies` to avoid division by zero.
