"""Zero-dependency JSON-RPC 2.0 MCP Server (Layer 5, ADR-0008)."""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

from comatrix_contracts import (
    ClusterTopologySpec,
    FabricCoordinationGenome,
    MeasuredAirlockReceipt,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
    promote_measured,
)
from comatrix_kernel import AuditLedger, HitlQueue, ShadowDiffEngine
from comatrix_physics import FourTierVerificationPyramid
from comatrix_silicon import emit_hardware_bundle


class CoMatrixMCPServer:
    """In-process and stdio JSON-RPC 2.0 MCP server exposing 8 tools and 3 resources."""

    def __init__(self, repo_root: Path | None = None) -> None:
        self.repo_root = repo_root or Path(__file__).resolve().parents[2]
        self.ledger = AuditLedger()
        self.hitl = HitlQueue(self.ledger)
        self.shadow = ShadowDiffEngine()
        self.pyramid = FourTierVerificationPyramid()

    def list_tools(self) -> list[dict[str, str]]:
        return [
            {"name": "simulate_cluster", "description": "Run Baseline ECMP vs CoMatrix cluster simulation."},
            {"name": "verify_genome", "description": "Run 4-Tier Verification Pyramid + 7-Attack Critic."},
            {"name": "check_physics_guard", "description": "Evaluate Sense-to-Silicon di/dt PDN droop & thermal guard."},
            {"name": "emit_hardware_bundle", "description": "Emit C99 NIC firmware, SystemVerilog RTL, and SSF venture spec."},
            {"name": "run_shadow_diff", "description": "Evaluate zero-regression shadow parity against baseline ECMP."},
            {"name": "request_hitl_cutover", "description": "Submit a physical cluster cutover request to HitlQueue."},
            {"name": "verify_audit_ledger", "description": "Verify SHA-256 hash chain integrity of AuditLedger."},
            {"name": "promote_measured_airlock", "description": "Run fail-closed 6-mark Measured promotion gate."},
        ]

    def list_resources(self) -> list[dict[str, str]]:
        return [
            {"uri": "comatrix://vision", "name": "NORTH_STAR_VISION.md"},
            {"uri": "comatrix://adrs", "name": "docs/adr/README.md"},
            {"uri": "comatrix://venture-spec", "name": "ventures/comatrix-coord-nic/venture_spec.json"},
        ]

    def _build_genome(self, args: dict[str, Any]) -> FabricCoordinationGenome:
        return FabricCoordinationGenome(
            genome_id=str(args.get("genome_id", "mcp-genome")),
            workload=WorkloadPattern(args.get("workload", "allreduce_ring_tree")),
            topology=ClusterTopologySpec(
                racks=int(args.get("racks", 8)),
                gpus_per_rack=int(args.get("gpus_per_rack", 8)),
            ),
            physics=PhysicsEnvelopeSpec(
                phase_stagger_groups=int(args.get("phase_stagger_groups", 4)),
                phase_stagger_step_us=float(args.get("phase_stagger_step_us", 20.0)),
            ),
        )

    def handle_jsonrpc(self, request: dict[str, Any]) -> dict[str, Any]:
        req_id = request.get("id")
        method = request.get("method", "")
        params = request.get("params") or {}

        try:
            if method == "tools/list":
                return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": self.list_tools()}}
            if method == "resources/list":
                return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": self.list_resources()}}
            if method == "resources/read":
                uri = params.get("uri", "")
                mapping = {
                    "comatrix://vision": self.repo_root / "NORTH_STAR_VISION.md",
                    "comatrix://adrs": self.repo_root / "docs" / "adr" / "README.md",
                    "comatrix://venture-spec": self.repo_root / "ventures" / "comatrix-coord-nic" / "venture_spec.json",
                }
                if uri not in mapping or not mapping[uri].exists():
                    raise ValueError(f"Unknown resource URI: {uri}")
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"uri": uri, "text": mapping[uri].read_text(encoding="utf-8")},
                }
            if method == "tools/call":
                name = params.get("name", "")
                args = params.get("arguments") or {}
                result = self._call_tool(name, args)
                return {"jsonrpc": "2.0", "id": req_id, "result": result}
            raise ValueError(f"Unknown JSON-RPC method: {method}")
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32000, "message": str(exc)}}

    def _call_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name in {"simulate_cluster", "verify_genome", "check_physics_guard", "run_shadow_diff"}:
            genome = self._build_genome(args)
            res = self.pyramid.run(genome)
            self.ledger.append("mcp", f"tool.{name}", {"genome_sha256": genome.genome_sha256()})
            if name == "simulate_cluster":
                return res["outcome"].to_dict()
            if name == "check_physics_guard":
                return res["physics"]
            if name == "run_shadow_diff":
                return self.shadow.evaluate(res["outcome"])
            return res["eval_receipt"].to_dict()

        if name == "emit_hardware_bundle":
            genome = self._build_genome(args)
            res = self.pyramid.run(genome)
            out_dir = Path(args.get("out_dir", str(self.repo_root / "exports" / "mcp_hw")))
            paths = emit_hardware_bundle(genome, res["schedule"], out_dir)
            self.ledger.append("mcp", "tool.emit_hardware_bundle", {"paths": list(paths.keys())})
            return {"genome_sha256": genome.genome_sha256(), "files": paths}

        if name == "request_hitl_cutover":
            return self.hitl.submit_cutover(
                request_id=str(args["request_id"]),
                genome_sha256=str(args["genome_sha256"]),
                cluster_id=str(args["cluster_id"]),
            )

        if name == "verify_audit_ledger":
            return self.ledger.export_signed()

        if name == "promote_measured_airlock":
            receipt = MeasuredAirlockReceipt(
                cluster_id=str(args["cluster_id"]),
                nic_serials=tuple(args["nic_serials"]),
                switch_telemetry_sha256=str(args["switch_telemetry_sha256"]),
                ptp_sync_offset_ns=float(args["ptp_sync_offset_ns"]),
                workload_trace_sha256=str(args["workload_trace_sha256"]),
                operator_id=str(args["operator_id"]),
                operator_signature_hmac=str(args["operator_signature_hmac"]),
                genome_sha256=str(args["genome_sha256"]),
            )
            return promote_measured(receipt, hmac_secret=str(args["hmac_secret"]))

        raise ValueError(f"Unknown MCP tool: {name}")

    def serve_stdio(self) -> None:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            resp = self.handle_jsonrpc(json.loads(line))
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
