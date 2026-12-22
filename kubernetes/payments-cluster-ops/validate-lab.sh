#!/usr/bin/env bash
NS=payments
pass=0; fail=0
check() {
  local desc="$1"; shift
  if "$@" >/dev/null 2>&1; then
    echo "[PASS] $desc"; pass=$((pass+1))
  else
    echo "[FAIL] $desc"; fail=$((fail+1))
  fi
}

t1_nodes() { [ "$(kubectl get nodes --no-headers | awk '$2=="Ready"' | wc -l)" -eq 3 ]; }
t1_static() { ! kubectl get pods -A --no-headers | grep -q static-web; }
t2_dana_deploy() { kubectl --context dana@ops auth can-i create deployments -n "$NS"; }
t2_dana_nodel() { ! kubectl --context dana@ops auth can-i delete pods -n "$NS"; }
t2_dana_nodes() { kubectl --context dana@ops get nodes; }
t2_cibot_pods() { kubectl auth can-i list pods -n "$NS" --as="system:serviceaccount:${NS}:ci-bot"; }
t2_cibot_sec() { ! kubectl auth can-i list secrets -n "$NS" --as="system:serviceaccount:${NS}:ci-bot"; }
t3_gov() { kubectl get resourcequota payments-quota -n "$NS" && kubectl get limitrange payments-defaults -n "$NS"; }
t3_taint() { kubectl get node ops-worker2 -o jsonpath='{range .spec.taints[*]}{.key}={.value}:{.effect}{"\n"}{end}' | grep -qx 'dedicated=data:NoSchedule'; }
t3_cache() { [ "$(kubectl get pods -n "$NS" -l app=cache --field-selector status.phase=Running -o jsonpath='{.items[0].spec.nodeName}')" = "ops-worker2" ]; }
t3_api() { [ "$(kubectl get deploy api -n "$NS" -o jsonpath='{.status.readyReplicas}')" = "3" ]; }
t4_sc() { [ "$(kubectl get sc retain-local -o jsonpath='{.reclaimPolicy}')" = "Retain" ]; }
t4_pvc() { [ "$(kubectl get pvc -n "$NS" --no-headers | grep 'data-ledger-' | grep -c Bound)" -eq 2 ]; }
t4_journal() { [ "$(kubectl exec -n "$NS" ledger-0 -- sh -c 'grep -c started /data/journal.log')" -ge 3 ]; }
t5_np() { [ "$(kubectl get networkpolicy -n "$NS" --no-headers | wc -l)" -ge 6 ]; }
t5_front() { kubectl exec -n "$NS" deploy/frontend -- wget -qO- -T 3 http://api | grep -q 'Welcome to nginx'; }
t5_intruder() { kubectl get deploy intruder -n "$NS" && ! timeout 10 kubectl exec -n "$NS" deploy/intruder -- wget -qO- -T 3 http://api; }
t5_cache() { timeout 10 kubectl exec -n "$NS" deploy/probe -- sh -c 'printf "PING\r\n" | nc -w 3 cache 6379' | grep -q PONG; }
t5_cache_block() { ! timeout 10 kubectl exec -n "$NS" deploy/frontend -- sh -c 'printf "PING\r\n" | nc -w 3 cache 6379' | grep -q PONG; }
t6_pdb() { [ "$(kubectl get pdb api-pdb -n "$NS" -o jsonpath='{.spec.minAvailable}')" = "2" ]; }
t6_sched() { [ -z "$(kubectl get node ops-worker -o jsonpath='{.spec.unschedulable}')" ]; }
t7_restore() { kubectl get cm release-info -n "$NS" && ! kubectl get cm post-backup -n "$NS"; }
t7_manifest() { docker exec ops-control-plane grep -q 'path: /var/lib/etcd-restore' /etc/kubernetes/manifests/etcd.yaml; }
t7_snapshot() { [ -s "$HOME/k8s-admin2/backup/etcd-snap.db" ]; }
t8_deploys() {
  for d in reports worker crashy; do
    [ "$(kubectl get deploy "$d" -n ops-debug -o jsonpath='{.status.availableReplicas}')" = "$(kubectl get deploy "$d" -n ops-debug -o jsonpath='{.spec.replicas}')" ] || return 1
  done
}
t8_endpoints() { [ -n "$(kubectl get endpoints reports -n ops-debug -o jsonpath='{.subsets[*].addresses[*].ip}')" ]; }
t8_kubelet() { docker exec ops-worker2 test -f /var/lib/kubelet/config.yaml; }
t8_top() { kubectl top nodes; }

check "T1 three nodes Ready and schedulable" t1_nodes
check "T1 static pod removed" t1_static
check "T2 dana can create deployments in payments" t2_dana_deploy
check "T2 dana cannot delete pods" t2_dana_nodel
check "T2 dana can list nodes via group ops-team" t2_dana_nodes
check "T2 ci-bot can list pods" t2_cibot_pods
check "T2 ci-bot cannot list secrets" t2_cibot_sec
check "T3 LimitRange and ResourceQuota present" t3_gov
check "T3 ops-worker2 tainted dedicated=data:NoSchedule" t3_taint
check "T3 cache running on ops-worker2" t3_cache
check "T3 api has 3 ready replicas" t3_api
check "T4 StorageClass retain-local uses Retain" t4_sc
check "T4 two ledger PVCs Bound" t4_pvc
check "T4 ledger journal persisted across restarts" t4_journal
check "T5 at least six NetworkPolicies" t5_np
check "T5 frontend can reach api" t5_front
check "T5 intruder blocked from api" t5_intruder
check "T5 probe can reach cache" t5_cache
check "T5 frontend blocked from cache" t5_cache_block
check "T6 PDB api-pdb minAvailable=2" t6_pdb
check "T6 ops-worker uncordoned" t6_sched
check "T7 point-in-time restore confirmed" t7_restore
check "T7 etcd manifest uses restored data dir" t7_manifest
check "T7 off-node snapshot copy exists" t7_snapshot
check "T8 ops-debug deployments fully available" t8_deploys
check "T8 reports Service has endpoints" t8_endpoints
check "T8 kubelet config restored on ops-worker2" t8_kubelet
check "T8 metrics API serving (kubectl top)" t8_top

echo ""
echo "PASSED: $pass FAILED: $fail"
[ "$fail" -eq 0 ]
