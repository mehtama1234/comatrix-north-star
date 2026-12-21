"""ADR-0027 Production Hardening E2E Suite: Fail-Closed Config, SQLite WAL Restart, Live TCP HTTP & Browser E2E."""

from __future__ import annotations

import json
from pathlib import Path
import threading
import urllib.error
import urllib.request

import pytest

from comatrix_kernel import DurableStateStore, PersistentAuditLedger, REQUIRED_SPECIALISTS, RuntimeConfig
from comatrix_portal import TwoRoomPortalApp, create_http_server

REPO_ROOT = Path(__file__).resolve().parent.parent
STRONG_TOKEN = "prod-nda-token-9f8e7d6c5b4a3210"
STRONG_HMAC = "prod-hmac-secret-0123456789abcdef"


def _http_req(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    data: bytes | None = None,
) -> tuple[int, dict[str, str], bytes]:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with opener.open(req, timeout=5) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, {k.lower(): v for k, v in err.headers.items()}, err.read()


def test_fail_closed_production_config_rejects_weak_secrets() -> None:
    with pytest.raises(RuntimeError, match="Fail-closed production config error"):
        RuntimeConfig.from_env(env="production", nda_token="nda-demo-token", hmac_secret="short")

    cfg = RuntimeConfig.from_env(env="production", nda_token=STRONG_TOKEN, hmac_secret=STRONG_HMAC)
    assert cfg.env == "production"
    assert cfg.to_safe_dict()["nda_token_configured"] is True


def test_durable_sqlite_wal_restart_persistence_and_atomic_backup(tmp_path: Path) -> None:
    db = tmp_path / "comatrix_state.db"
    s1 = DurableStateStore(db)
    l1 = PersistentAuditLedger(s1, hmac_secret=STRONG_HMAC)
    l1.append("sre", "deploy.v27", {"sha": "abc"})
    l1.append("sre", "cutover.init", {"pod": "pod-1"})
    assert l1.verify_chain() is True

    backup_info = s1.backup_atomic(tmp_path / "backup.db")
    assert Path(backup_info["backup_path"]).exists()
    assert Path(backup_info["sidecar"]).exists()
    s1.close()

    # Reopen in a fresh instance -> hash chain must survive intact
    s2 = DurableStateStore(db)
    l2 = PersistentAuditLedger(s2, hmac_secret=STRONG_HMAC)
    assert len(l2.entries) == 2
    assert l2.verify_chain() is True
    s2.close()


def test_live_tcp_server_probes_security_headers_and_400_401_413_429(tmp_path: Path) -> None:
    app = TwoRoomPortalApp(
        env="production",
        data_dir=tmp_path,
        nda_token=STRONG_TOKEN,
        hmac_secret=STRONG_HMAC,
        max_body_bytes=256,
        rate_limit_rpm=4,
    )
    server = create_http_server(app, host="127.0.0.1", port=0, structured_logs=False)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"
    try:
        # 1. /livez & /readyz bypass rate limit and return strict security headers
        st, hdrs, body = _http_req(f"{base}/livez")
        assert st == 200
        assert hdrs["x-content-type-options"] == "nosniff"
        assert hdrs["x-frame-options"] == "DENY"
        assert "default-src 'self'" in hdrs["content-security-policy"]
        assert "x-request-id" in hdrs

        st, _, body = _http_req(f"{base}/readyz")
        assert st == 200
        assert json.loads(body)["db_writable"] is True
        assert json.loads(body)["ledger_valid"] is True

        # 2. Malformed JSON -> 400 Bad Request (no 500)
        st, _, _ = _http_req(
            f"{base}/api/interactive-eval",
            method="POST",
            headers={"Content-Type": "application/json"},
            data=b"{not-valid-json",
        )
        assert st == 400

        # 3. Wrong Bearer -> 401 Unauthorized
        st, hdrs, _ = _http_req(f"{base}/api/nda/dossier.zip", headers={"Authorization": "Bearer wrong"})
        assert st == 401
        assert hdrs["x-robots-tag"] == "noindex, nofollow"

        # 4. Oversized payload (> 256 bytes) -> 413 Payload Too Large
        st, _, _ = _http_req(
            f"{base}/api/interactive-eval",
            method="POST",
            headers={"Content-Type": "application/json"},
            data=b"{" + b"a" * 300 + b"}",
        )
        assert st == 413

        # 5. Exceed rate limit (rpm=4) -> 429 Too Many Requests
        statuses = [_http_req(f"{base}/api/grid-bess")[0] for _ in range(5)]
        assert 429 in statuses
    finally:
        server.shutdown()
        server.server_close()
        app.close()


def test_live_tcp_server_restart_preserves_cutover_stamps_and_audit_chain(tmp_path: Path) -> None:
    full_stamps = {disc: f"lead-{disc}" for disc in REQUIRED_SPECIALISTS}

    # Instance 1: register pod, record 4 specialist stamps, advance to CANARY_10PCT
    app1 = TwoRoomPortalApp(env="production", data_dir=tmp_path, nda_token=STRONG_TOKEN, hmac_secret=STRONG_HMAC)
    srv1 = create_http_server(app1, host="127.0.0.1", port=0, structured_logs=False)
    p1 = srv1.server_address[1]
    threading.Thread(target=srv1.serve_forever, daemon=True).start()
    try:
        st, _, body = _http_req(
            f"http://127.0.0.1:{p1}/api/nda/cutover-quorum",
            method="POST",
            headers={"Authorization": f"Bearer {STRONG_TOKEN}", "Content-Type": "application/json"},
            data=json.dumps({"pod_id": "pod-persist-01", "stamps": full_stamps, "advance": True}).encode("utf-8"),
        )
        assert st == 200
        assert json.loads(body)["stage"] == "CANARY_10PCT"
    finally:
        srv1.shutdown()
        srv1.server_close()
        app1.close()

    # Instance 2 (cold restart on same data_dir): pod stage & audit chain must persist!
    app2 = TwoRoomPortalApp(env="production", data_dir=tmp_path, nda_token=STRONG_TOKEN, hmac_secret=STRONG_HMAC)
    srv2 = create_http_server(app2, host="127.0.0.1", port=0, structured_logs=False)
    p2 = srv2.server_address[1]
    threading.Thread(target=srv2.serve_forever, daemon=True).start()
    try:
        st, _, body = _http_req(
            f"http://127.0.0.1:{p2}/api/nda/cutover-quorum",
            method="POST",
            headers={"Authorization": f"Bearer {STRONG_TOKEN}", "Content-Type": "application/json"},
            data=json.dumps({"pod_id": "pod-persist-01", "advance": False}).encode("utf-8"),
        )
        assert st == 200
        status = json.loads(body)
        assert status["stage"] == "CANARY_10PCT"
        assert status["stamps_collected"] == 4
        assert app2.ledger.verify_chain() is True
    finally:
        srv2.shutdown()
        srv2.server_close()
        app2.close()


def test_live_playwright_browser_full_4step_journey_zero_console_errors(tmp_path: Path) -> None:
    playwright_sync = pytest.importorskip("playwright.sync_api")
    app = TwoRoomPortalApp(data_dir=tmp_path, nda_token=STRONG_TOKEN, hmac_secret=STRONG_HMAC)
    srv = create_http_server(app, host="127.0.0.1", port=0, structured_logs=False)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    console_errors: list[str] = []
    try:
        with playwright_sync.sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("pageerror", lambda err: console_errors.append(str(err)))
            page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
            assert "CoMatrix" in page.title()

            # Step 2 -> Step 3 (Trigger Test a Failure -> verify CONFLICT) -> Step 4 (Stamp seal)
            page.click('button[data-step="2"]')
            page.click('button[data-step="3"]')
            page.click("#btn-fail-pdn")
            page.wait_for_function(
                "() => document.querySelector('#physics-badge').innerText.includes('CONFLICT')",
                timeout=5000,
            )
            assert "CONFLICT" in page.locator("#physics-badge").inner_text()

            page.click('button[data-step="4"]')
            page.click('button[data-seal="fabric"]')
            assert "1 of 4 specialists stamped" in page.locator("#stamp-summary").inner_text().lower()
            browser.close()
        assert console_errors == []
    finally:
        srv.shutdown()
        srv.server_close()
        app.close()


def test_editorial_suite_routes_csp_and_no_green(tmp_path: Path) -> None:
    app = TwoRoomPortalApp(data_dir=tmp_path, nda_token=STRONG_TOKEN, hmac_secret=STRONG_HMAC)
    forbidden_greens = ("#34e5b8", "#22c55e", "#00ff00", "#10b981")
    try:
        st_js, hdrs_js, body_js = app.handle_request("GET", "/static/pages.js", {})
        assert st_js == 200
        assert "javascript" in hdrs_js["Content-Type"]
        assert b"hydrateVenturesHorizons" in body_js

        for route in ("/", "/landing", "/whitepaper", "/ventures", "/toolchain", "/deck"):
            st, hdrs, body = app.handle_request("GET", route, {})
            assert st == 200, f"{route} returned {st}"
            assert "text/html" in hdrs["Content-Type"]
            assert "script-src 'self'" in hdrs["Content-Security-Policy"]
            text = body.decode("utf-8")
            assert "<script>" not in text, f"Inline <script> found in {route}"
            assert "onclick=" not in text, f"Inline onclick= found in {route}"
            lower = text.lower()
            for hue in forbidden_greens:
                assert hue not in lower, f"Forbidden green hue {hue} found in {route}"
    finally:
        app.close()


def test_live_playwright_editorial_suite_hydrates_zero_errors(tmp_path: Path) -> None:
    playwright_sync = pytest.importorskip("playwright.sync_api")
    app = TwoRoomPortalApp(data_dir=tmp_path, nda_token=STRONG_TOKEN, hmac_secret=STRONG_HMAC)
    srv = create_http_server(app, host="127.0.0.1", port=0, structured_logs=False)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    errors: list[str] = []
    try:
        with playwright_sync.sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
            page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

            # 1. /landing hydrates 3 live workloads
            page.goto(f"http://127.0.0.1:{port}/landing", wait_until="networkidle")
            page.wait_for_selector("#landing-wl-tbody tr")
            assert page.locator("#landing-wl-tbody tr").count() == 3

            # 2. /ventures hydrates all 26 Horizons A-Z
            page.goto(f"http://127.0.0.1:{port}/ventures", wait_until="networkidle")
            page.wait_for_selector("#hz-grid .hz-card")
            assert page.locator("#hz-grid .hz-card").count() == 26
            assert "26 / 26" in page.locator("#az-summary").inner_text()

            # 3. /whitepaper, /toolchain, /deck load cleanly
            for route, selector in (
                ("/whitepaper", "article.article"),
                ("/toolchain", ".tool-grid"),
                ("/deck", "section.slide"),
            ):
                page.goto(f"http://127.0.0.1:{port}{route}", wait_until="networkidle")
                assert page.locator(selector).count() >= 1
            assert page.locator("section.slide").count() == 10
            browser.close()
        assert errors == [], f"Browser errors: {errors}"
    finally:
        srv.shutdown()
        srv.server_close()
        app.close()


def test_deployment_blueprints_and_runbook_exist() -> None:
    for rel in (
        "Dockerfile",
        "docker-compose.yml",
        "render.yaml",
        "deploy/k8s/deployment.yaml",
        "docs/PRODUCTION_RUNBOOK.md",
    ):
        assert (REPO_ROOT / rel).exists(), f"Missing production deployment file: {rel}"
