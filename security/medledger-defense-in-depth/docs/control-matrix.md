# MedLedger Control Traceability Matrix

| # | Threat (STRIDE) | Affected element | Control (defense layer) | Implemented in | Evidence command |
|---|---|---|---|---|---|
| 1 | Information disclosure: sniffing on client flow (I) | HTTPS records request | TLS 1.2/1.3 with internal PKI | Task 2-3 | `openssl s_client -connect 127.0.0.1:8443 -tls1_3` |
| 2 | Spoofing of admin identity (S) | mTLS admin request | Mutual TLS client certificates | Task 3 | `curl --cert tls/ops-admin.crt --key tls/ops-admin.key https://proxy.lab.local:8443/admin/` |
| 3 | Lateral movement DMZ -> DB (E) | PostgreSQL | Network segmentation, internal networks | Task 3 | `docker run --rm --network container:$(docker compose ps -q proxy) busybox:1.36 nc -z -w 3 172.30.30.10 5432` |
| 4 | Data exfiltration from DMZ (I) | Reverse Proxy nginx | Egress filtering (`nftables` table `medledger`) | Task 3 | `sudo nft list chain inet medledger fwd` |
| 5 | Credential stuffing / brute force (S) | Keycloak IdP | Password policy, brute-force lockout | Task 4 | `kcadm.sh get realms/medledger --fields bruteForceProtected` |
| 6 | Elevation of privilege via role abuse (E) | Records API | OPA RBAC with verified JWT | Task 5 | `./authz_matrix.sh` |
| 7 | Tampering with deployment config (T) | All containers | Conftest guardrails, `cap_drop`, `no-new-privileges` | Task 6 | `conftest test --namespace compose -p policy docker-compose.yml` |
| 8 | Known vulnerable components (E) | Container images | Trivy gate, `docker-bench-security`, Lynis | Task 7 | `trivy image --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 medledger/records-api:1.0` |
