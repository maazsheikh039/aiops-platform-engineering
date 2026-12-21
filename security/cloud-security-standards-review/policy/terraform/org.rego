package main

taggable := {"aws_s3_bucket", "aws_db_instance", "aws_ebs_volume", "aws_security_group"}
required_tags := {"owner", "data_classification"}

deny[msg] {
  rc := input.resource_changes[_]
  rc.type == "aws_security_group"
  ing := rc.change.after.ingress[_]
  ing.from_port <= 22
  ing.to_port >= 22
  ing.cidr_blocks[_] == "0.0.0.0/0"
  msg := sprintf("[CCM IVS-03] [NIST SC-7] [CIS AWS 5.2] %s allows SSH from 0.0.0.0/0", [rc.address])
}

deny[msg] {
  rc := input.resource_changes[_]
  rc.type == "aws_db_instance"
  rc.change.after.storage_encrypted == false
  msg := sprintf("[CCM CEK-03] [NIST SC-28] [CIS AWS 2.3.1] %s storage is not encrypted", [rc.address])
}

deny[msg] {
  rc := input.resource_changes[_]
  rc.type == "aws_db_instance"
  rc.change.after.publicly_accessible == true
  msg := sprintf("[CCM IVS-03] [NIST SC-7] [CIS AWS 2.3.3] %s is publicly accessible", [rc.address])
}

deny[msg] {
  rc := input.resource_changes[_]
  taggable[rc.type]
  tag := required_tags[_]
  not rc.change.after.tags[tag]
  msg := sprintf("[CCM DSP-04] [NIST CM-8] %s is missing mandatory tag '%s'", [rc.address, tag])
}

action_is_wildcard(a) {
  a == "*"
}

action_is_wildcard(a) {
  a[_] == "*"
}

deny[msg] {
  rc := input.resource_changes[_]
  rc.type == "aws_iam_policy"
  doc := json.unmarshal(rc.change.after.policy)
  st := doc.Statement[_]
  st.Effect == "Allow"
  action_is_wildcard(st.Action)
  msg := sprintf("[CCM IAM-05] [NIST AC-6] [CIS AWS 1.16] %s grants wildcard action \"*\"", [rc.address])
}
