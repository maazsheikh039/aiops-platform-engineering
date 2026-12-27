# Flask Inventory REST API

Modular Flask REST API for hardware inventory tracking with an application factory, Blueprints, SQLAlchemy/Alembic migrations, Marshmallow validation, JWT authentication with RBAC/refresh/revocation, isolated `pytest` tests, and a containerized Gunicorn + Nginx + PostgreSQL Compose stack.

## Objectives
- Structure a Flask service cleanly across development, testing, and production configurations with fail-fast production secret checks.
- Version database schemas with Flask-Migrate/Alembic (including reversible upgrade/downgrade drills and live PostgreSQL rollouts).
- Enforce strict request validation, JSON error responses, JWT RBAC (`admin_required`), refresh tokens, and token blocklist revocation.
- Package a non-root Gunicorn container behind an Nginx reverse proxy with health-checked Compose startup ordering and dynamic upstream DNS resolution.

## Tools Used
- Python 3.12, `venv`, Flask 3.0.3, Werkzeug, Gunicorn 22.0.0
- Flask-SQLAlchemy, SQLAlchemy 2.x, Flask-Migrate, Alembic, PostgreSQL 16 (`pgdata` volume)
- Flask-JWT-Extended, Marshmallow 3.21.3, `ProxyFix`
- `pytest`, HTTPie, `jq`, `curl`, `sqlite3`
- Docker, Docker Compose v2, Nginx 1.27 (`resolver 127.0.0.11`)

## Key Skills Demonstrated
- **Backend & API Engineering:** Factory pattern, Blueprints, pagination, `Location` headers, `404`/`409`/`422`/`401`/`403` JSON error handling, and zero-downtime-style schema evolution.
- **Auth & Security:** String-subject JWTs, role claims, CLI admin bootstrapping, refresh token rotation, persistent `jti` blocklist revocation, and non-root container execution.
- **Platform & Operations:** Compose health gating, isolated host port exposure (`8080` only), pre-migration `pg_dump` backups, 502 edge-vs-upstream diagnostics, and `validate_lab.sh` verification.

## Troubleshooting Log
- **Alembic batch mode:** Enabled `render_as_batch=True` so SQLite downgrade/drop-column rehearsals work locally while PostgreSQL receives standard `ALTER TABLE` operations.
- **Reverse-proxy 502s:** Separated `/nginx-health` from `/health` to isolate upstream failures; replaced static upstream IP caching with Docker DNS (`resolver 127.0.0.11 valid=10s`) and variable `proxy_pass` so `api` recreations do not require restarting Nginx.
- **JWT claims & revocation:** Kept `sub` as a string, rebuilt `role` from the database on `/refresh`, and wired `token_in_blocklist_loader` + `revoked_token_callback` to return `401 {"msg": "Token has been revoked"}`.
