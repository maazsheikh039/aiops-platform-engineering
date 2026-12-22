#!/usr/bin/env bash
set -euo pipefail
MLFLOW=${MLFLOW_TRACKING_URI:-http://127.0.0.1:5000}
NAME=aiops-window-ae
best_version=""; best_f1=-1
for v in $(curl -s -G "$MLFLOW/api/2.0/mlflow/model-versions/search" \
  --data-urlencode "filter=name='$NAME'" | jq -r '.model_versions[].version' | sort -n); do
  run_id=$(curl -s -G "$MLFLOW/api/2.0/mlflow/model-versions/get" \
    --data-urlencode "name=$NAME" --data-urlencode "version=$v" | jq -r '.model_version.run_id')
  f1=$(curl -s -G "$MLFLOW/api/2.0/mlflow/runs/get" --data-urlencode "run_id=$run_id" \
    | jq -r '.run.data.metrics[] | select(.key=="f1") | .value')
  echo "version=$v run_id=$run_id f1=$f1"
  if awk -v a="$f1" -v b="$best_f1" 'BEGIN{exit !(a>b)}'; then
    best_version=$v; best_f1=$f1
  fi
done
curl -sf -X POST "$MLFLOW/api/2.0/mlflow/registered-models/alias" \
  -H 'Content-Type: application/json' \
  -d "{\"name\":\"$NAME\",\"alias\":\"champion\",\"version\":\"$best_version\"}" > /dev/null
echo "champion -> version $best_version (f1=$best_f1)"
