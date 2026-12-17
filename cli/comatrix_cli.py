"""Unified CoMatrix North Star CLI (ADR-0008)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "packages"))

from comatrix_contracts import (  # noqa: E402
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
)
from comatrix_kernel import AuditLedger, ExperimentDAGStore, ReleaseEvalGate, ShadowDiffEngine  # noqa: E402
from comatrix_mcp import CoMatrixMCPServer  # noqa: E402
from comatrix_physics import FourTierVerificationPyramid  # noqa: E402
from comatrix_portal import run_portal_server  # noqa: E402
from comatrix_silicon import emit_hardware_bundle  # noqa: E402


def cmd_demo() -> int:
    pyramid = FourTierVerificationPyramid()
    shadow = ShadowDiffEngine()
    gate = ReleaseEvalGate()
    ledger = AuditLedger()
    dag = ExperimentDAGStore(":memory:")

    print("=== CoMatrix North Star: Sense-to-Fabric-to-Silicon End-to-End Demo ===")
    print("Evidence Posture: Simulated (eligible_for_measured=False, physical_execution_authorized=False)\n")

    for wl in (
        WorkloadPattern.ALLREDUCE_RING_TREE,
        WorkloadPattern.MOE_ALL_TO_ALL,
        WorkloadPattern.DISAGGREGATED_KV_CACHE,
    ):
        genome = FabricCoordinationGenome(
            genome_id=f"northstar-{wl.value}",
            workload=wl,
            topology=ClusterTopologySpec(racks=8, gpus_per_rack=8),
            physics=PhysicsEnvelopeSpec(),
        )
        res = pyramid.run(genome)
        sh = shadow.evaluate(res["outcome"])
        verdict = gate.certify(
            genome_sha256=genome.genome_sha256(),
            shadow_report=sh,
            critic_passed=res["critic"]["critic_passed"],
            physics_passed=res["physics"]["physics_passed"],
            hitl_approved=False,
        )
        ledger.append("cli.demo", "genome.verified", {"workload": wl.value, "verdict": verdict.verdict})
        dag.record(
            genome_sha256=genome.genome_sha256(),
            genome_id=genome.genome_id,
            workload=wl.value,
            status=verdict.verdict,
            evidence_label=res["outcome"].evidence_label,
            receipt=res["eval_receipt"].to_dict(),
        )
        o = res["outcome"]
        p = res["physics"]
        f = res["finops"]
        print(
            f"[{wl.value:22s}] barrier: {o.baseline_barrier_us:6.1f}us -> {o.comatrix_barrier_us:5.1f}us "
            f"| train: -{o.training_time_reduction_pct:4.1f}% | infer: +{o.inference_tokens_per_sec_gain_pct:4.1f}% "
            f"| maxQ: {o.baseline_max_queue_depth:2d}->{o.comatrix_max_queue_depth:1d} "
            f"| droop: {p['naive_lockstep_droop_pct']:.2f}%->{p['staggered_pdn_droop_pct']:.2f}% "
            f"| critic: {'PASS' if res['critic']['critic_passed'] else 'FAIL'} "
            f"| verdict: {verdict.verdict.upper()} | capex avoided: ${f['equivalent_gpu_capex_avoided_usd']:,.0f}"
        )

    print(f"\nAuditLedger valid: {ledger.verify_chain()} ({len(ledger.entries)} sealed entries)")
    print(f"ExperimentDAG nodes recorded: {len(dag.list_nodes())}")
    dag.close()
    return 0


def cmd_emit_hardware(out_dir: str) -> int:
    genome = FabricCoordinationGenome(
        genome_id="northstar-supernic-v1",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(racks=8, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(),
    )
    res = FourTierVerificationPyramid().run(genome)
    paths = emit_hardware_bundle(genome, res["schedule"], out_dir)
    print(json.dumps({"genome_sha256": genome.genome_sha256(), "files": paths}, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="comatrix", description="CoMatrix North Star CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="Run full 3-workload end-to-end verification & FinOps demo")
    hw = sub.add_parser("emit-hardware", help="Emit C99 NIC firmware, SystemVerilog RTL & SSF venture spec")
    hw.add_argument("--out", default="exports/hw_bundle")
    srv = sub.add_parser("serve", help="Run Two-Room Public/NDA HTTP Portal")
    srv.add_argument("--host", default="127.0.0.1")
    srv.add_argument("--port", type=int, default=8090)
    sub.add_parser("mcp", help="Run JSON-RPC 2.0 MCP server on stdio")

    args = parser.parse_args(argv)
    if args.cmd == "demo":
        return cmd_demo()
    if args.cmd == "emit-hardware":
        return cmd_emit_hardware(args.out)
    if args.cmd == "serve":
        run_portal_server(host=args.host, port=args.port)
        return 0
    if args.cmd == "mcp":
        CoMatrixMCPServer(REPO_ROOT).serve_stdio()
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
