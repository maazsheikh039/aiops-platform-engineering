| ID | Check | Resource | Justification | Compensating control | Owner | Review date |
|---|---|---|---|---|---|---|
| RISK-001 | Docker 2.18 (no-new-privileges daemon-wide) | Docker daemon | Daemon-wide setting breaks kind systemd node containers | Enforce `--security-opt no-new-privileges:true` per app container | Platform Security | 2027-03-01 |
| RISK-002 | CIS 3.2.2 (ip_forward disabled) | Host sysctl | Container/Kubernetes routing requires IPv4 forwarding | Restrict ingress with firewall/NetworkPolicy and monitor sockets | Infrastructure Lead | 2027-03-01 |
| RISK-004 | CKV_AWS_144 | aws_s3_bucket.logs | Cross-region replication not needed for lab logs | Versioning enabled + centralized log export | CISO | 2027-03-01 |
| RISK-005 | CKV2_AWS_62 | aws_s3_bucket.logs | Event notifications not required in lab environment | CloudWatch/audit log retention on DB and host | CISO | 2027-03-01 |
| RISK-006 | CKV2_AWS_5 | aws_security_group.web | False positive: SG is attached via `vpc_security_group_ids` | Verified in `terraform plan` and RDS attributes | Cloud Security | 2027-03-01 |
