"""ADR-0005 & ADR-0008 verification: Two-Room Portal, Signed .zip Dossier & JSON-RPC 2.0 MCP Server."""

import io
import json
import zipfile

from comatrix_mcp import CoMatrixMCPServer
from comatrix_portal import TwoRoomPortalApp


def test_two_room_portal_nda_isolation_and_signed_dossier() -> None:
    app = TwoRoomPortalApp(nda_token="secret-nda-key")

    # Room 1: Public endpoints succeed without auth
    st, _, body = app.handle_request("GET", "/health")
    assert st == 200
    assert json.loads(body)["physical_execution_authorized"] is False

    st, _, html = app.handle_request("GET", "/")
    assert st == 200
    assert b"Room 1" in html
    assert b"canvas-wipe" in html
    assert b"canvas-explode" in html
    assert b"btn-jargon" in html
    assert b"btn-fail-pdn" in html
    for role in (b'data-seal="fabric"', b'data-seal="power"', b'data-seal="silicon"', b'data-seal="ops"'):
        assert role in html

    # Law 3 & Law 6 CI Guard: zero green hues, dark mode, print handout, 390px mobile bar
    st, _, css = app.handle_request("GET", "/static/editorial.css")
    assert st == 200
    st, _, js = app.handle_request("GET", "/static/app.js")
    assert st == 200
    st, _, deck = app.handle_request("GET", "/deck")
    assert st == 200

    combined_ui = (html + css + js + deck).decode("utf-8").lower()
    for forbidden in ("#34e5b8", "#22c55e", "#00ff00", "#10b981"):
        assert forbidden not in combined_ui, f"Forbidden green hue {forbidden} found in Signal Desk UI"
    assert '[data-theme="dark"]' in css.decode("utf-8")
    assert "@media print" in css.decode("utf-8")
    assert ".mobile-bar" in css.decode("utf-8")

    # Live Interactive Eval API: safe envelope vs Test-a-Failure power dip conflict
    st, _, safe_body = app.handle_request(
        "POST",
        "/api/interactive-eval",
        body=json.dumps({"workload": "allreduce_ring_tree", "racks": 8, "phase_stagger_groups": 4}).encode("utf-8"),
    )
    assert st == 200
    assert json.loads(safe_body)["critic"]["critic_passed"] is True

    st, _, fail_body = app.handle_request(
        "POST",
        "/api/interactive-eval",
        body=json.dumps({"phase_stagger_groups": 1, "phase_stagger_step_us": 0, "pdn_inductance_nh": 42.0}).encode("utf-8"),
    )
    assert st == 200
    assert "A4_pdn_di_dt_droop_guard" in json.loads(fail_body)["critic"]["failed_attacks"]

    # Room 2: NDA endpoints reject missing/wrong Bearer token with noindex
    st, hdrs, _ = app.handle_request("GET", "/api/nda/dossier.zip")
    assert st == 401
    assert hdrs["X-Robots-Tag"] == "noindex, nofollow"

    # Room 2: Authorized NDA replay + signed .zip dossier
    st, hdrs, body = app.handle_request(
        "POST",
        "/api/nda/replay",
        headers={"Authorization": "Bearer secret-nda-key"},
        body=json.dumps({"workload": "moe_all_to_all", "racks": 4}).encode("utf-8"),
    )
    assert st == 200
    assert hdrs["X-Robots-Tag"] == "noindex, nofollow"
    data = json.loads(body)
    assert data["critic"]["critic_passed"] is True

    st, hdrs, zbytes = app.handle_request(
        "GET",
        "/api/nda/dossier.zip",
        headers={"Authorization": "Bearer secret-nda-key"},
    )
    assert st == 200
    assert hdrs["Content-Type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(zbytes), "r") as zf:
        names = set(zf.namelist())
        assert "MANIFEST.json" in names
        assert "eval_receipt.json" in names
        assert "silicon/comatrix_slot_pacer.sv" in names
        assert "silicon/venture_spec.json" in names


def test_mcp_jsonrpc_tools_and_resources() -> None:
    mcp = CoMatrixMCPServer()

    tools_resp = mcp.handle_jsonrpc({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert len(tools_resp["result"]["tools"]) == 8

    res_resp = mcp.handle_jsonrpc(
        {"jsonrpc": "2.0", "id": 2, "method": "resources/read", "params": {"uri": "comatrix://vision"}}
    )
    assert "CoMatrix North Star" in res_resp["result"]["text"]

    sim_resp = mcp.handle_jsonrpc(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "verify_genome", "arguments": {"workload": "disaggregated_kv_cache"}},
        }
    )
    assert sim_resp["result"]["channel_2_safety_and_physics"]["overall_passed"] is True
