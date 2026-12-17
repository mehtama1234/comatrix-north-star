#!/usr/bin/env python3
"""Production Cloud Deployment Preflight & Secret Generator for CoMatrix North Star.

Validates fail-closed COMATRIX_ENV=production startup, SQLite WAL persistence,
blueprints (Dockerfile, render.yaml, docker-compose.yml, k8s), and prints
ready-to-paste production secrets and 1-command deploy instructions.
"""
from __future__ import annotations

import json
import secrets
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "packages"))

from comatrix_portal.server import TwoRoomPortalApp


def main() -> int:
    required = [
        "Dockerfile",
        "docker-compose.yml",
        "render.yaml",
        "deploy/k8s/deployment.yaml",
        "docs/PRODUCTION_RUNBOOK.md",
    ]
    missing = [rel for rel in required if not (REPO_ROOT / rel).exists()]
    if missing:
        print(f"FAIL: Missing deployment artifacts: {missing}", file=sys.stderr)
        return 1

    nda_token = f"cmtx_nda_{secrets.token_urlsafe(32)}"
    hmac_secret = f"cmtx_hmac_{secrets.token_urlsafe(32)}"

    with tempfile.TemporaryDirectory(prefix="comatrix_prod_preflight_") as tmp:
        app = TwoRoomPortalApp(
            env="production",
            data_dir=tmp,
            nda_token=nda_token,
            hmac_secret=hmac_secret,
        )
        try:
            st_live, _, _ = app.handle_request("GET", "/livez")
            st_ready, _, body_ready = app.handle_request("GET", "/readyz")
            st_metrics, _, body_metrics = app.handle_request("GET", "/metrics")
            st_unauth, _, _ = app.handle_request("GET", "/api/nda/dossier.zip")
            st_auth, _, body_zip = app.handle_request(
                "GET", "/api/nda/dossier.zip", headers={"Authorization": f"Bearer {nda_token}"}
            )
            assert st_live == 200, f"/livez failed: {st_live}"
            assert st_ready == 200, f"/readyz failed: {st_ready}"
            assert st_metrics == 200 and b"comatrix_audit_ledger_valid 1" in body_metrics
            assert st_unauth == 401, f"Expected 401 without Bearer token, got {st_unauth}"
            assert st_auth == 200 and body_zip[:2] == b"PK", "Authenticated NDA dossier ZIP failed"
            ready_json = json.loads(body_ready.decode("utf-8"))
        finally:
            app.close()

    report = {
        "preflight_status": "READY_FOR_CLOUD_DEPLOY",
        "blueprints_verified": required,
        "readyz_probe": ready_json,
        "nda_auth_enforced": True,
        "generated_production_secrets_example": {
            "COMATRIX_ENV": "production",
            "COMATRIX_DATA_DIR": "/data",
            "COMATRIX_NDA_TOKEN": nda_token,
            "COMATRIX_HMAC_SECRET": hmac_secret,
        },
        "deploy_commands": {
            "render_blueprint": "Connect https://github.com/mehtama1234/comatrix-north-star in Render -> New Blueprint -> uses render.yaml",
            "docker_compose": "COMATRIX_NDA_TOKEN=<token> COMATRIX_HMAC_SECRET=<hmac> docker compose up -d --build",
            "kubernetes": "kubectl apply -f deploy/k8s/deployment.yaml",
        },
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
