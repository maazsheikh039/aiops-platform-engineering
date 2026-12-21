#!/usr/bin/env bash
# Final validation for the AIOps Bash lab. Runs all checks, does not stop on failure.
set -uo pipefail
cd "$HOME/aiops-lab" || { echo "lab directory missing"; exit 1; }
pass=0
fail=0
check() {
  local desc="$1"
  shift
  if "$@" >/dev/null 2>&1; then
    printf 'PASS %s\n' "$desc"; pass=$((pass + 1))
  else
    printf 'FAIL %s\n' "$desc"; fail=$((fail + 1))
  fi
}

check "T1 tools installed" bash -c 'for c in shellcheck jq bats docker curl logger flock; do command -v "$c" || exit 1; done'
check "T1 scripts pass shellcheck" shellcheck -x -S warning bin/aiops-detect bin/gen-logs lib/common.sh lib/detect.sh lib/collect.sh lib/alert.sh
check "T1 config file is loaded" bash -c 'bin/aiops-detect -p | grep -qx "LATENCY_MS=500"'
check "T1 unknown option exits 64" bash -c 'set +e; bin/aiops-detect -q; rc=$?; set -e; [ "$rc" -eq 64 ]'
check "T2 sample log has 1202 lines" bash -c '[ "$(wc -l < data/app.log)" -eq 1202 ]'
check "T2 sample log has 87 errors" bash -c '[ "$(grep -c level=ERROR data/app.log)" -eq 87 ]'
check "T3 detector flags 3 minutes (exit 2)" bash -c 'set +e; out=$(bin/aiops-detect -s file -f data/app.log -n 2>/dev/null); rc=$?; set -e; [ "$rc" -eq 2 ] && [ "$(jq length <<<"$out")" -eq 3 ]'
check "T3 z-score of 10:30 is 4.36" bash -c 'bin/aiops-detect -s file -f data/app.log -n 2>/dev/null | jq -e ".[0].zscore == 4.36"'
check "T4 journal source works" bash -c 'set +e; bin/aiops-detect -s journal -m 1440 -n; rc=$?; set -e; [ "$rc" -eq 0 ] || [ "$rc" -eq 2 ]'
check "T4 docker source works" bash -c 'set +e; bin/aiops-detect -s docker -c aiops-app -m 2 -n; rc=$?; set -e; [ "$rc" -eq 0 ] || [ "$rc" -eq 2 ]'
check "T5 webhook healthy" curl -fsS http://127.0.0.1:8080/health
check "T5 webhook received >= 3 alerts" bash -c '[ "$(curl -fsS http://127.0.0.1:8080/alerts | jq -s length)" -ge 3 ]'
check "T5 alerts recorded in journal" bash -c 'journalctl -q -t aiops-detect --no-pager | grep -q "reasons="'
check "T6 bats suite passes" bats tests/
check "T7 timer is active" systemctl is-active --quiet aiops-detect.timer
check "T7 last service run succeeded" bash -c '[ "$(systemctl show -p Result --value aiops-detect.service)" = "success" ]'

printf '\n%d passed, %d failed\n' "$pass" "$fail"
((fail == 0))
