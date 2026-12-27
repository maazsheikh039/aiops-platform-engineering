#!/usr/bin/env bash
# collect.sh [--reset] — fetch (or truncate) JSON access logs from all configured nodes into ./data
set -euo pipefail

cd "$(dirname "$0")/.."
vagrant ssh-config > .ssh_config 2>/dev/null
mkdir -p data

nodes=$(awk '/^Host / {print $2}' .ssh_config)
for n in $nodes; do
  if [ "$n" = "lb" ]; then
    log=/var/log/nginx/lb.json
  else
    log=/var/log/nginx/access.json
  fi
  if [ "${1:-}" = "--reset" ]; then
    ssh -F .ssh_config "$n" "sudo truncate -s 0 $log"
    rm -f "data/$n.jsonl"
  else
    ssh -F .ssh_config "$n" "sudo cat $log" > "data/$n.jsonl"
    echo "collected $(wc -l < "data/$n.jsonl") lines from $n"
  fi
done
