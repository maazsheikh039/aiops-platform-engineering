# Multi-Standard Review Analysis
1. Highest-failure theme: Inspect `summary.json` for the largest `fail` count and `findings.csv` for its leading `layer` (typically `secure-configuration` or `logging-monitoring`).
2. Unmapped sampling: Run `grep ',unmapped$' evidence/report/findings.csv | shuf -n 10`, add one regex pattern to `scripts/mapping.json`, re-run `python3 scripts/build_report.py`, and record the delta.
3. Auditability: Mixed pass/fail results stay `Partial` so gaps are not hidden; auditors require per-control evidence rather than a single composite score.
