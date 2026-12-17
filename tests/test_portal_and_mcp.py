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
    assert b"Room 1: Public" in html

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
