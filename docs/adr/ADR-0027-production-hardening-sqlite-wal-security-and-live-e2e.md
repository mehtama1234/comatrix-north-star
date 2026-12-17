# ADR-0027: Production Hardening — Durable SQLite WAL, Fail-Closed Security & Live TCP/Browser E2E

- **Status:** Accepted | **Date:** 2026-12-17 | **Enforcing CI Check:** `tests/test_production_e2e.py`

## Decision
1. **Durable SQLite WAL Persistence (`DurableStateStore` + `PersistentAuditLedger`):** Persist hash-chained audit logs, pod cutover specialist stamps, and atomic online backups with SHA-256 sidecars under `COMATRIX_DATA_DIR`.
2. **Fail-Closed Production Config (`RuntimeConfig`):** Refuse startup in `COMATRIX_ENV=production` if `COMATRIX_NDA_TOKEN` or `COMATRIX_HMAC_SECRET` is weak/default/missing (`< 16` chars).
3. **HTTP Hardening:** Constant-time `hmac.compare_digest` Bearer auth, strict CSP + security headers, per-IP token-bucket rate limiter (`429`), max body size guard (`413`), clean malformed-JSON `400`, `/livez` + `/readyz` probes, structured JSON logs with `X-Request-ID`, and graceful `SIGTERM` drain.
4. **Live TCP & Browser E2E Verification (`tests/test_production_e2e.py`):** Test real TCP HTTP sockets, server restart persistence, error paths, and full 4-step Playwright browser flows alongside `docker-compose.yml`, `deploy/k8s/deployment.yaml`, and `docs/PRODUCTION_RUNBOOK.md`.
