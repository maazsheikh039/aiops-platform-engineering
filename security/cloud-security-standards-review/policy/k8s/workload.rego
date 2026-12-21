package main

workload_kinds := {"Deployment", "StatefulSet", "DaemonSet"}

deny[msg] {
  workload_kinds[input.kind]
  c := input.spec.template.spec.containers[_]
  c.securityContext.privileged == true
  msg := sprintf("[CIS K8s 5.2.2] [NIST AC-6] [CCM IVS-04] %s/%s container %s is privileged", [input.kind, input.metadata.name, c.name])
}

deny[msg] {
  workload_kinds[input.kind]
  c := input.spec.template.spec.containers[_]
  not c.resources.limits.memory
  msg := sprintf("[NIST SC-6] [CCM IVS-04] %s/%s container %s has no memory limit", [input.kind, input.metadata.name, c.name])
}

deny[msg] {
  workload_kinds[input.kind]
  v := input.spec.template.spec.volumes[_]
  v.hostPath
  msg := sprintf("[CIS K8s 5.2.12] [NIST AC-6] [CCM IVS-04] %s/%s mounts hostPath %s", [input.kind, input.metadata.name, v.hostPath.path])
}

deny[msg] {
  workload_kinds[input.kind]
  c := input.spec.template.spec.containers[_]
  e := c.env[_]
  regex.match("(?i)(password|secret|token)", e.name)
  e.value
  msg := sprintf("[CIS K8s 5.4.1] [NIST IA-5] [CCM IAM-14] %s/%s has literal secret in env %s", [input.kind, input.metadata.name, e.name])
}

deny[msg] {
  input.kind == "ClusterRoleBinding"
  input.roleRef.name == "cluster-admin"
  s := input.subjects[_]
  s.kind == "ServiceAccount"
  msg := sprintf("[CIS K8s 5.1.1] [NIST AC-6] [CCM IAM-05] cluster-admin bound to ServiceAccount %s/%s", [s.namespace, s.name])
}
