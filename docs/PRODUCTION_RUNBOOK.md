# CoMatrix North Star — Production Operations Runbook

## 1. Required Production Environment Variables (`COMATRIX_ENV=production`)

Startup **fails closed** if any required secret is missing, default, or `< 16` characters:

| Variable | Required in Prod | Description |
|---|---|---|
| `COMATRIX_ENV` | Yes (`production`) | Enables fail-closed secret validation. |
| `COMATRIX_DATA_DIR` | Yes (`/data`) | Durable SQLite WAL directory (`comatrix_state.db`). |
| `COMATRIX_NDA_TOKEN` | Yes (`>= 16` chars) | Room 2 NDA enclave Bearer token (constant-time compared). |
| `COMATRIX_HMAC_SECRET` | Yes (`>= 16` chars) | HMAC-SHA256 signing key for `AuditLedger` & `ReleaseEvalGate`. |
| `COMATRIX_RATE_LIMIT_RPM` | Optional (`120`) | Per-IP token-bucket requests per minute (`429` on excess). |
| `COMATRIX_MAX_BODY_BYTES` | Optional (`1048576`) | Max HTTP request body (`413` on excess). |

Validate configuration before boot:
```bash
python cli/comatrix_cli.py config-check
```

## 2. Health & Readiness Probes
- **Liveness (`/livez`):** `200 {"status":"alive"}` (bypasses rate limiter).
- **Readiness (`/readyz` & `/health`):** Verifies SQLite WAL writability (`db_writable: true`) and `AuditLedger.verify_chain() == true`. Returns `503` if degraded.
- **Prometheus (`/metrics`):** Scrape `comatrix_audit_ledger_valid`, `comatrix_hitl_halted`, `comatrix_pdn_droop_pct`, and `comatrix_physical_execution_authorized`.

## 3. Atomic Online Backup & Verification
```bash
python cli/comatrix_cli.py backup --db /data/comatrix_state.db --out /backups/comatrix_$(date +%F).db
# Verify SHA-256 sidecar
sha256sum -c /backups/comatrix_$(date +%F).db.sha256
```

## 4. Incident Response: Emergency 409 Halt & Rollback
1. If live PTP offset exceeds `250 ns` or 48V/800V PDN droop exceeds `5.0%`, `ProductionCutoverOrchestrator` automatically rolls the pod back to `SHADOW_ONLY` and triggers a `HitlQueue` `409` halt.
2. Clearing a halt requires an `infra_admin` or `fabric_approver` role after root-cause verification.
3. Container stops drain cleanly on `SIGTERM` / `SIGINT` and flush SQLite WAL state to `COMATRIX_DATA_DIR`.
