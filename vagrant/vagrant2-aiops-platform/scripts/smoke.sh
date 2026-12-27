#!/usr/bin/env bash
# smoke.sh [url] [expected_backends] — runs on the HOST; passes when lb serves >= expected_backends.
set -uo pipefail

URL="${1:-http://127.0.0.1:8080/}"
EXPECTED="${2:-2}"
for attempt in $(seq 1 60); do
  seen=$(for i in $(seq 1 $((EXPECTED * 4))); do curl -s --max-time 3 "$URL"; done | grep -o 'node=web[0-9]\+' | sort -u | tr '\n' ' ')
  count=$(echo "$seen" | wc -w)
  if [ "$count" -ge "$EXPECTED" ]; then
    echo "SMOKE PASS: backends seen: ${seen} (expected >=${EXPECTED}, attempt ${attempt})"
    exit 0
  fi
  sleep 3
done
echo "SMOKE FAIL: fewer than ${EXPECTED} backends answered via ${URL} (seen: ${seen:-none})"
exit 1
