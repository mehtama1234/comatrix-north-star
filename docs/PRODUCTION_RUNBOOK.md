# CoMatrix — Production Operations Guide (Plain-English Edition)

This guide explains how to run the CoMatrix platform safely in production, how it stores data, how to monitor it, how to back it up, and how automatic safety stops work if anything goes wrong on a server rack.

---

## 1. How the Production Platform Runs

The platform runs as a self-contained web and control server (using only standard Python libraries—zero third-party runtime packages to patch). It stores every schedule, approval signature, and safety check in a single persistent SQLite database file on disk so nothing is lost if the server restarts.

Before the server will start in production mode (`COMATRIX_ENV=production`), it checks that real security keys are set. If any required key is missing, left at a default value, or shorter than 16 characters, the server refuses to start.

| Setting | Required in Production | Plain-English Purpose |
| --- | --- | --- |
| `COMATRIX_ENV` | Yes (`production`) | Turns on strict startup checks so test defaults cannot run in production. |
| `COMATRIX_DATA_DIR` | Yes (e.g. `/data`) | Folder where the persistent database (`comatrix_state.db`) is stored. |
| `COMATRIX_NDA_TOKEN` | Yes (16+ characters) | Secret access key for private customer uploads and signed report downloads. |
| `COMATRIX_HMAC_SECRET` | Yes (16+ characters) | Cryptographic key used to sign audit records so tampering is immediately detected. |
| `COMATRIX_RATE_LIMIT_RPM` | Optional (default `120`) | Maximum requests per minute allowed from one IP address before returning `429`. |
| `COMATRIX_MAX_BODY_BYTES` | Optional (default `1 MB`) | Maximum upload size allowed per request before returning `413`. |

Check your settings before starting the server:
```bash
python cli/comatrix_cli.py config-check
```

---

## 2. Automated Health & Monitoring Endpoints

Cloud platforms (Docker, Kubernetes, Render) and monitoring tools check three built-in addresses:

- **`GET /livez` (Is the process running?):** Always returns `200 OK` if the web server is alive.
- **`GET /readyz` (Is the database healthy and untampered?):** Confirms the database file is writable and verifies the full cryptographic chain of the audit log. Returns `503` if anything is wrong so load balancers stop sending traffic.
- **`GET /metrics` (Live operational numbers):** Exposes standard monitoring gauges including audit log validity, emergency stop status, simulated rack voltage dip, and whether live cluster control is locked off (`0`).

---

## 3. Safe Live Database Backups

Take a consistent snapshot of the live database without stopping the server, along with a SHA-256 verification file:

```bash
python cli/comatrix_cli.py backup --db /data/comatrix_state.db --out /backups/comatrix_$(date +%F).db
sha256sum -c /backups/comatrix_$(date +%F).db.sha256
```

---

## 4. Automatic Rollback & Emergency Stop Procedure

The platform is designed so a timing error or electrical issue can never damage a live cluster:

1. **Automatic safety trigger:** If server clock synchronization drifts past **250 nanoseconds** or 48-volt/800-volt rack voltage dips past **5.0%**, the rollout controller immediately drops the pod back to **read-only observation mode** and triggers an emergency stop (`409` status).
2. **Human investigation required:** Clearing an emergency stop requires an authorized operations or network engineer to verify the root cause and explicitly release the hold.
3. **Clean shutdown:** When a container or server receives a stop signal (`SIGTERM` or `SIGINT`), it finishes active requests and flushes all pending database writes cleanly to disk before exiting.
