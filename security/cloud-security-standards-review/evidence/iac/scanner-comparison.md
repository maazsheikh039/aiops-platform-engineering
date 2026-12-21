# IaC scanner coverage comparison (insecure baseline)
| Issue | Checkov ID | Trivy ID | KICS query | CIS AWS | NIST 800-53 | CCM v4 |
|---|---|---|---|---|---|---|
| SSH open to 0.0.0.0/0 | CKV_AWS_24 | AVD-AWS-0107 | Security Group With Unrestricted Access To SSH | 5.2 | SC-7 | IVS-03 |
| RDS unencrypted | CKV_AWS_16 | AVD-AWS-0080 | DB Instance Storage Not Encrypted | 2.3.1 | SC-28 | CEK-03 |
| RDS public | CKV_AWS_17 | AVD-AWS-0082 | RDS DB Instance Publicly Accessible | 2.3.3 | SC-7 | IVS-03 |
| EBS unencrypted | CKV_AWS_3 | AVD-AWS-0026 | EBS Volume Encryption Disabled | 2.2.1 | SC-28 | CEK-03 |
| IAM "*" policy | CKV_AWS_62, CKV_AWS_63 | AVD-AWS-0057 | IAM Policies With Full Privileges | 1.16 | AC-6 | IAM-05 |
| Hard-coded DB password | N/A (terraform framework) | N/A (config scan) | Passwords And Secrets Generic Password | n/a | IA-5 | IAM-14 |

Observations:
- Checkov and Trivy catch AWS configuration misconfigurations strongly, while KICS also flags the default password literal in config scans.
- Static scanner IDs and severity counts shift across releases; match controls by behavior as well as rule ID.
