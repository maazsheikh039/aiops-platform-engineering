#!/usr/bin/env bash
set -uo pipefail
LAB="$HOME/cloudsec-review"
cd "$LAB" || exit 1
P=0; F=0
check() {
  if eval "$2" >/dev/null 2>&1; then
    echo "PASS $1"; P=$((P+1))
  else
    echo "FAIL $1"; F=$((F+1))
  fi
}

echo "== Task 1: Host =="
check "oscap before/after results exist" "test -s evidence/host/oscap-before.xml -a -s evidence/host/oscap-after.xml"
check "sshd PermitRootLogin no" "sudo sshd -T | grep -qx 'permitrootlogin no'"
check "sysctl send_redirects=0" "test \$(sysctl -n net.ipv4.conf.all.send_redirects) -eq 0"
check "oscap failures reduced" "test \$(grep -c 'result>fail<' evidence/host/oscap-after.xml) -lt \$(grep -c 'result>fail<' evidence/host/oscap-before.xml)"
check "lynis index not lower after" "test \$(grep -oP '^hardening_index=\K\d+' evidence/host/lynis-after.dat) -ge \$(grep -oP '^hardening_index=\K\d+' evidence/host/lynis-before.dat)"

echo "== Task 2: Docker =="
check "daemon.json icc=false live-restore=true" "jq -e '.icc==false and .\"live-restore\"==true' /etc/docker/daemon.json"
check "docker-bench before/after JSON" "jq -e .tests evidence/docker/bench-before.log.json && jq -e .tests evidence/docker/bench-after.log.json"
check "app-hardened read-only, non-privileged" "test \"\$(docker inspect app-hardened --format '{{.HostConfig.ReadonlyRootfs}} {{.HostConfig.Privileged}}')\" = 'true false'"
check "app-hardened responds 200" "test \$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8081/) = 200"
check "legacy-app removed" "! docker ps -a --format '{{.Names}}' | grep -qx legacy-app"

echo "== Task 3/4: Kubernetes =="
check "kind cluster cloudsec exists" "kind get clusters | grep -qx cloudsec"
check "kube-bench totals present" "jq -e '.Totals.total_pass>0' evidence/k8s/kube-bench.json"
check "kubescape cluster report" "jq -e '.summaryDetails.complianceScore' evidence/k8s/kubescape-cluster-nsa.json"
check "payments enforces restricted PSS" "test \"\$(kubectl get ns payments -o jsonpath='{.metadata.labels.pod-security\.kubernetes\.io/enforce}')\" = restricted"
check "payments-web 2 ready replicas" "test \"\$(kubectl -n payments get deploy payments-web -o jsonpath='{.status.readyReplicas}')\" = 2"
check "PSA denial captured" "grep -q 'violates PodSecurity' evidence/k8s/psa-denied.txt"

echo "== Task 5/6/7: IaC and policy =="
check "terraform validate" "TF_DATA_DIR=$LAB/.tfdata terraform -chdir=iac/terraform validate"
check "conftest unit tests pass" "conftest verify --policy policy/terraform"
check "baseline plan violates org policy" "! conftest test evidence/iac/tfplan-before.json -p policy/terraform"
check "remediated plan satisfies org policy" "conftest test evidence/iac/tfplan-after.json -p policy/terraform"
for id in CKV_AWS_24 CKV_AWS_16 CKV_AWS_17 CKV_AWS_3 CKV_AWS_62 CKV2_AWS_6; do
  check "checkov $id remediated" "! jq -r '.results.failed_checks[].check_id' evidence/iac/checkov-after.json | grep -qx $id"
done
check "checkov suppressions justified" "test \$(jq '[.results.skipped_checks[]|select(.suppress_comment|test(\"RISK-\"))]|length' evidence/iac/checkov-after.json) -ge 2"
check "kics after has no HIGH" "test \$(jq '.severity_counters.HIGH' evidence/iac/kics-after.json) -eq 0"
check "risk register present" "grep -q 'RISK-001' evidence/iac/risk-register.md"

echo "== Task 8: Report =="
check "report TODOs implemented" "! grep -q NotImplementedError scripts/build_report.py"
check "secrets-management theme added" "jq -e '.themes[0].id==\"secrets-management\"' scripts/mapping.json"
check "control matrix generated" "grep -q 'CSA CCM v4' evidence/report/control-matrix.md"
check "summary has >=8 sources" "jq -e '.evidence_sources>=8' evidence/report/summary.json"
check "evidence committed to git" "git -C $LAB log --oneline | grep -q ."

echo; echo "Result: $P passed, $F failed"
[ "$F" -eq 0 ]
