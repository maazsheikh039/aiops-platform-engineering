# Zero-Agent Log Anomaly Detection & Alerting CLI (Bash)

Production-grade Bash anomaly detection pipeline using strict mode, ShellCheck gating, `awk`/`jq` analytics, multi-source log collection (`file`, `journalctl`, `docker`), retry/backoff/spool/lock alerting, `bats-core` tests, and `systemd` timer scheduling[cite: 79, 80, 113, 115].

## Objectives
- Enforce strict Bash contracts (`set -Eeuo pipefail`, traps, `getopts`, exit codes `0/1/2/3/64`, `stdout`/`stderr` separation)[cite: 79, 83, 84, 88, 115].
- Compute per-minute error z-scores and latency thresholds with `awk` and render structured JSON/TSV with `jq`[cite: 79, 92, 93, 115].
- Deliver deduplicated webhook alerts with exponential backoff, `flock -n`, `logger`, and durable spooling[cite: 79, 102, 104, 115].
- Validate with ShellCheck, `bats-core`, and a `systemd` timer (`SuccessExitStatus=2`)[cite: 79, 106, 109, 115].

## Tools Used
- Bash 5.2, `awk`, `sed`, `grep`, `jq`, `curl`, `flock`, `logger`[cite: 79, 80, 113]
- ShellCheck (`0.9.0`) & `bats-core` (`v1.11.0`)[cite: 79, 80]
- Docker Engine (`alpine:3.19`, `python:3.12-slim`) & `systemd` timers[cite: 79, 80, 81, 109]

## Key Skills Demonstrated
- Avoiding `set -e` / `pipefail` traps (`((i++))`, `grep` no-match, subshell errors) and early source validation[cite: 79, 82, 99, 115].
- Multi-source log normalization and at-least-once webhook recovery during simulated outages[cite: 79, 96, 104, 115].
- Host-level scheduling with dependency ordering, catch-up persistence, and journal auditing[cite: 79, 109, 110, 115].

## Troubleshooting Log
- Repaired PDF OCR/quoting defects in `common.sh`, `aiops-detect`, `gen-logs`, `detect.sh`, `collect.sh`, `alert.sh`, `detect.bats`, systemd units, and `validate.sh`[cite: 83, 84, 90, 93, 96, 102, 106, 109, 113].
- Avoided `((attempt++))` under `set -e` by using explicit arithmetic assignment (`attempt=$((attempt + 1))`)[cite: 82, 104, 112].
- Configured `SuccessExitStatus=2` and `SupplementaryGroups=docker systemd-journal` on `aiops-detect.service`[cite: 109, 115].
