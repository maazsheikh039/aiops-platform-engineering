#!/usr/bin/env bash
set -euo pipefail
kubectl create namespace ops-debug --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata: {name: reports, namespace: ops-debug}
spec:
  replicas: 2
  selector: {matchLabels: {app: reports}}
  template: {metadata: {labels: {app: reports}}, spec: {containers: [{name: web, image: nginx:1.27-alpne, ports: [{containerPort: 80}]}]}}
---
apiVersion: v1
kind: Service
metadata: {name: reports, namespace: ops-debug}
spec: {selector: {app: report}, ports: [{port: 80, targetPort: 80}]}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: worker, namespace: ops-debug}
spec:
  replicas: 1
  selector: {matchLabels: {app: worker}}
  template: {metadata: {labels: {app: worker}}, spec: {containers: [{name: w, image: busybox:1.36, command: ["sh", "-c", "while true; do sleep 3600; done"], resources: {requests: {memory: 64Gi, cpu: 50m}}}]}}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: crashy, namespace: ops-debug}
spec:
  replicas: 1
  selector: {matchLabels: {app: crashy}}
  template: {metadata: {labels: {app: crashy}}, spec: {containers: [{name: app, image: busybox:1.36, command: ["sh", "-c", "echo booting reports worker...; test -n \"$APP_MODE\" || { echo FATAL: APP_MODE not set; exit 1; }; while true; do sleep 3600; done"]}]}}
YAML
docker exec ops-worker2 sh -c 'mv /var/lib/kubelet/config.yaml /var/lib/kubelet/config.yaml.bak && systemctl restart kubelet'
