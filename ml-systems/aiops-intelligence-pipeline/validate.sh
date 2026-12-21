#!/usr/bin/env bash
cd "$HOME/aiops-lab" || exit 1
source .venv/bin/activate
PASS=0; FAIL=0
check() {
  local name="$1"; shift
  if "$@" >/dev/null 2>&1; then echo "PASS $name"; PASS=$((PASS+1)); else echo "FAIL $name"; FAIL=$((FAIL+1)); fi
}
API=http://127.0.0.1:8000
MLF=http://127.0.0.1:5000

check "T1 datasets generated with expected shape" python -c 'import pandas as pd; m=pd.read_csv("data/metrics.csv"); t=pd.read_csv("data/tickets.csv"); w=pd.read_csv("data/metrics_week2.csv"); assert len(m)==10080 and m.is_anomaly.sum()==260 and len(t)==1000 and len(w)==2880'
check "T1 log file has ~40k lines" bash -c '[ $(wc -l < data/app.log) -gt 40000 ]'
check "T2 features: 22 columns, no NaN" python -c 'import sys; sys.path.insert(0,"src"); import pandas as pd; from features import build_features; f=build_features(pd.read_csv("data/metrics.csv", parse_dates=["timestamp"])); assert f.shape==(10080,22) and int(f.isna().sum().sum())==0'
check "T2 iforest saved and detects >=2/3 events" python -c 'import json,os; r=json.load(open("reports/iforest_metrics.json")); assert os.path.exists("models/iforest.joblib") and r["events_detected"]>=2 and r["f1"]>=0.3'
check "T3 autoencoder trained and detects >=2/3 events" python -c 'import json,os; r=json.load(open("reports/ae_metrics.json")); assert os.path.exists("models/autoencoder.pt") and r["events_detected"]>=2 and r["losses"][-1]<r["losses"][0]'
check "T4 Drain3 templates and fusion results" python -c 'import json; r=json.load(open("reports/log_metrics.json")); assert 7<=r["n_clusters"]<=14 and 3<=len(r["rare_clusters"])<=6 and r["or"]["recall"]>=r["metric_only"]["recall"] and r["and"]["precision"]>=r["metric_only"]["precision"]'
check "T5 ticket classifier macro-F1 >=0.80" python -c 'import json; assert json.load(open("reports/ticket_metrics.json"))["f1_macro"]>=0.80'
check "T6 MLflow server healthy" bash -c "curl -sf $MLF/health | grep -q OK"
check "T6 incident-classifier@champion exists" bash -c "curl -sf '$MLF/api/2.0/mlflow/registered-models/alias?name=incident-classifier&alias=champion' | jq -e '.model_version.version'"
check "T7 API reachable from host" bash -c "curl -sf $API/health | jq -e '.status==\"ok\"'"
check "T7 classify endpoint routes database ticket" bash -c "curl -sf -X POST $API/v1/classify -H 'Content-Type: application/json' -d '{\"text\":\"deadlock and replication lag on postgres\"}' | jq -e '.category==\"database\"'"
check "T7 anomaly endpoint flags anomaly payload" bash -c "curl -sf -X POST $API/v1/anomaly -H 'Content-Type: application/json' -d @reports/payload_anomaly.json | jq -e '.is_anomaly==true'"
check "T7 input validation returns 422" bash -c '[ $(curl -s -o /dev/null -w "%{http_code}" -X POST $API/v1/anomaly -H "Content-Type: application/json" -d "{\"points\":[]}") -eq 422 ]'
check "T8 drift detected and alert storm reduced" python -c 'import json; r=json.load(open("reports/drift_report.json")); assert "req_rate" in r["drifted_features"] and "latency_ms" in r["drifted_features"] and r["new_alert_rate"]<r["old_alert_rate"]'
check "T8 metric-anomaly-detector@champion exists" bash -c "curl -sf '$MLF/api/2.0/mlflow/registered-models/alias?name=metric-anomaly-detector&alias=champion' | jq -e '.model_version.version'"
check "T8 v2 serving: week-2 normal minute not alerted" bash -c "curl -sf -X POST $API/v1/anomaly -H 'Content-Type: application/json' -d @reports/payload_week2.json | jq -e '.is_anomaly==false'"
echo
echo "Passed: $PASS Failed: $FAIL"
[ "$FAIL" -eq 0 ]
