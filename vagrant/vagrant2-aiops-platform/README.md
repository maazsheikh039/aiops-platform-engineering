# Vagrant II: Multi-Machine Provisioning, Triggers & AIOps Anomaly Lab

Reproducible three-node (and dynamically scalable `WEB_COUNT=1..5`) Vagrant + Docker provider lab for an AIOps platform (`web1`, `web2`, `lb` on `172.30.50.0/24`), combining a custom Ubuntu 24.04 Vagrant base box contract, YAML-driven topology, named shell provisioners, Ansible orchestration with idempotency checks, lifecycle triggers, five fault-injection drills, and JSON-log anomaly detection.

## Objectives
- Build `aiops/vagrant-base:24.04` with UID/GID mapping to the host user, passwordless `sudo`, SSH key auth, and `sshd` so `/vagrant` ownership stays sane on hosts without nested virtualization.
- Drive multi-machine Docker containers from `nodes.yml` with private networking, memory limits, forwarded ports, and runtime `WEB_COUNT` scaling.
- Automate provisioning with named shell provisioners (`bootstrap`, `ensure-services`, `facts`, `diag`) and Ansible playbooks (`group_vars`, `host_vars`, `extra_vars`, handlers, idempotency).
- Attach config-level, host-side `run`, and guest-side `run_remote` triggers (smoke testing and pre-destroy log archival).
- Diagnose five layered faults and close the AIOps loop (inject HTTP 503 via `host_vars`, collect JSONL logs, correlate via `lb_rid`/upstream, detect with `detect.py`, remediate as code).

## Tools Used
- Ubuntu 24.04, Docker Engine & Compose v2
- Vagrant 2.4.x (built-in Docker provider)
- Python 3, `ansible-core` 2.17.x (in `~/vagrant2-lab/.venv`)
- Nginx (JSON access logs, `split_clients` fault injection, upstream load balancing), `jq`, `curl`, `ssh`

## Key Skills Demonstrated
- **Base Box Contract & Container Lifecycle:** UID/GID parity, `ssh-keygen -A` host keys, `remains_running`, and explicit `destroy` + `up` reproducibility (no snapshots on Docker).
- **Data-Driven IaC & Idempotency:** Single-source `nodes.yml` + `WEB_COUNT` expansion, `extra_vars` backend wiring, `changed=0` verification, and `ensure-services` recovery without `systemd`.
- **Layered Fault Diagnosis & AIOps:** Isolating YAML/Psych, SSH key, port collision, Jinja2 undefined-var, and latent `nginx -t` handler faults; correlating edge/backend logs.

## Troubleshooting Log
- **Latent `nginx -t` handler failure:** A bad template edit fails the reload handler while keeping the old config in memory; validate with `nginx -t` before any reload/restart.
- **Port collisions on `127.0.0.1:8080`:** Keep `auto_correct` off on service ports so load-balancer port conflicts fail loudly instead of silently shifting.
- **Request-ID correlation across tiers:** Log `$http_x_request_id` as `lb_rid` in `web-site.conf.j2` to join `lb.jsonl` (`rid`) to `web*.jsonl` (`lb_rid`).
