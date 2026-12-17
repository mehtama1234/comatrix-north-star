#!/usr/bin/env python3
"""Build the complete CoMatrix North Star Launch Kit in exports/launch_kit/.

Generates:
  1. comatrix_executive_deck_10slides.pdf  (10-slide 16:9 landscape PDF via Chromium)
  2. comatrix_technical_whitepaper_v27.pdf (8-section archival monograph PDF)
  3. comatrix_v4_data_room.zip             (17-file HMAC-signed executive data room)
  4. customer_pilot_trace_report.json      (Live Room 2 Kineto/Chakra trace replay)
  5. customer_pilot_trace_dossier.zip      (SHA-256-indexed NDA customer proof dossier)
"""
from __future__ import annotations

import json
import shutil
import sys
import threading
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "exports" / "launch_kit"
sys.path.insert(0, str(REPO_ROOT / "packages"))

from comatrix_portal.server import TwoRoomPortalApp, create_http_server
from comatrix_silicon.data_room import export_executive_data_room
from playwright.sync_api import sync_playwright

SAMPLE_KINETO_TRACE = {
    "schemaVersion": "1.0",
    "workload_name": "frontier_moe_64gpu_pilot",
    "racks": 8,
    "gpus_per_rack": 8,
    "traceEvents": [
        {"name": "ncclKernel_AllToAll_RING", "cat": "kernel", "ts": 1000, "dur": 4820, "args": {"bytes": 134217728}},
        {"name": "ncclKernel_AllReduce_TREE", "cat": "kernel", "ts": 6200, "dur": 3410, "args": {"bytes": 268435456}},
        {"name": "nixl_kv_transfer_prefill_decode", "cat": "comm", "ts": 10200, "dur": 2150, "args": {"bytes": 67108864}},
    ],
}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nda_token = "comatrix-launch-kit-pilot-token-2026"
    app = TwoRoomPortalApp(nda_token=nda_token)
    srv = create_http_server(app, host="127.0.0.1", port=0, structured_logs=False)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    try:
        # 1 & 2. Export Deck (16:9 landscape) and Whitepaper (Letter) to PDF
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 900})

            page.goto(f"{base}/deck", wait_until="networkidle")
            page.wait_for_timeout(200)
            deck_pdf = OUT_DIR / "comatrix_executive_deck_10slides.pdf"
            page.pdf(
                path=str(deck_pdf),
                width="13.333in",
                height="7.5in",
                print_background=True,
                margin={"top": "0in", "bottom": "0in", "left": "0in", "right": "0in"},
            )

            page.goto(f"{base}/whitepaper", wait_until="networkidle")
            page.wait_for_timeout(200)
            wp_pdf = OUT_DIR / "comatrix_technical_whitepaper_v27.pdf"
            page.pdf(
                path=str(wp_pdf),
                format="Letter",
                print_background=True,
                margin={"top": "0.45in", "bottom": "0.45in", "left": "0.45in", "right": "0.45in"},
            )
            browser.close()

        # 3. Signed 17-file Executive Data Room ZIP
        dr_path = OUT_DIR / "comatrix_v4_data_room.zip"
        dr_meta = export_executive_data_room(app.default_genome(), out_zip=dr_path)

        # 4 & 5. Live Room 2 Customer Kineto Trace Replay + Signed Dossier ZIP
        st_tr, _, body_tr = app.handle_request(
            "POST",
            "/api/nda/trace-replay",
            headers={"Authorization": f"Bearer {nda_token}", "Content-Type": "application/json"},
            body=json.dumps(SAMPLE_KINETO_TRACE).encode("utf-8"),
        )
        assert st_tr == 200, f"trace-replay failed: {st_tr}"
        trace_report_path = OUT_DIR / "customer_pilot_trace_report.json"
        trace_report_path.write_bytes(body_tr)

        st_dz, _, body_dz = app.handle_request(
            "GET",
            "/api/nda/dossier.zip",
            headers={"Authorization": f"Bearer {nda_token}"},
        )
        assert st_dz == 200 and body_dz[:2] == b"PK", f"dossier.zip failed: {st_dz}"
        dossier_path = OUT_DIR / "customer_pilot_trace_dossier.zip"
        dossier_path.write_bytes(body_dz)

        summary = {
            "status": "OK",
            "out_dir": str(OUT_DIR),
            "artifacts": {
                "deck_pdf": {"path": str(deck_pdf), "bytes": deck_pdf.stat().st_size},
                "whitepaper_pdf": {"path": str(wp_pdf), "bytes": wp_pdf.stat().st_size},
                "data_room_zip": {"path": str(dr_path), "bytes": dr_path.stat().st_size, "hmac": dr_meta["manifest_hmac_sha256"]},
                "pilot_trace_report": {"path": str(trace_report_path), "bytes": trace_report_path.stat().st_size},
                "pilot_dossier_zip": {"path": str(dossier_path), "bytes": dossier_path.stat().st_size},
            },
        }
        print(json.dumps(summary, indent=2))
        return 0
    finally:
        srv.shutdown()
        srv.server_close()
        app.close()


if __name__ == "__main__":
    raise SystemExit(main())
