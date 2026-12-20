# Dynamic Fleet Automation & Event-Driven Remediation with Ansible

Production-style Ansible automation pipeline featuring label-driven Docker dynamic inventory, a tested Nginx role, Vault indirection, `ansible-lint` production gating, Molecule container testing, and Alertmanager-triggered self-healing via `ansible-rulebook`.

## Objectives
- Discover SSH-enabled containerized nodes dynamically using Docker labels and `keyed_groups`.
- Build a reusable `webapp` role with token assertions, `no_log` protection, `0640` permissions, and SysV-compatible handlers.
- Separate non-secret group variables from AES-256 Vault secrets and inline `!vault` strings.
- Enforce `ansible-lint` production rules, validate role idempotence in Molecule, and automate incident recovery from Alertmanager webhooks.

## Tools Used
- Ansible (`ansible-core`, `community.docker`, `ansible.eda`, `ansible-vault`, `ansible-lint`)
- Molecule (`molecule`, `molecule-plugins[docker]`)
- Event-Driven Ansible (`ansible-rulebook`, Java 17)
- Docker & Compose (`prom/alertmanager:v0.27.0`, Ubuntu 24.04 SSH nodes)
- CLI & Utilities (`git`, `curl`, `jq`, `openssl`, `ss`)

## Key Skills Demonstrated
- Zero-static-inventory fleet discovery with strict label filtering to isolate test and monitoring containers.
- Secret hygiene via `vars`/`vault` indirection, Vault password files outside Git, and `no_log` task guards.
- Automated remediation workflows wired to Prometheus Alertmanager firing and resolved events.

## Troubleshooting Log
- Fixed malformed Docker/Compose/SSH syntax, YAML list markers, Nginx template quoting, and broken `probe.sh` / `validate.sh` snippets from the source lab.
- Exported `ANSIBLE_CONFIG` before launching `ansible-rulebook` so `ansible-runner` temporary directories resolve Vault and inventory configs.
- Used `ansible.builtin.service` instead of `systemd` units for container compatibility and verified `ansible-lint` exclusions for encrypted Vault files.
