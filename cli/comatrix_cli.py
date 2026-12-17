"""Unified CoMatrix North Star CLI (ADR-0008 & ADR-0009)."""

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
from comatrix_engine import load_collective_trace, run_scale_sweep  # noqa: E402
from comatrix_kernel import (  # noqa: E402
    AuditLedger,
    DurableStateStore,
    ExperimentDAGStore,
    ReleaseEvalGate,
    RuntimeConfig,
    ShadowDiffEngine,
)
from comatrix_mcp import CoMatrixMCPServer  # noqa: E402
from comatrix_physics import (  # noqa: E402
    FourTierVerificationPyramid,
    ParetoCoOptimizer,
    TierDChaosSuite,
    emit_ngspice_pdn_netlist,
)
from comatrix_portal import run_portal_server  # noqa: E402
from comatrix_silicon import (  # noqa: E402
    ComatrixBenchConformanceSuite,
    PlanetaryDeterministicComputeOS,
    emit_hardware_bundle,
    emit_supernic_tapeout_pack,
    export_executive_data_room,
    ingest_hil_capture,
    verify_hardware_bit_exact_parity,
)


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
    parity = verify_hardware_bit_exact_parity(genome, res["schedule"])
    print(json.dumps({"genome_sha256": genome.genome_sha256(), "files": paths, "parity": parity}, indent=2))
    return 0


def cmd_tapeout_pack(out_dir: str) -> int:
    genome = FabricCoordinationGenome(
        genome_id="comatrix-supernic-ihp-v3",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(racks=8, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(),
    )
    res = FourTierVerificationPyramid().run(genome)
    hw_paths = emit_hardware_bundle(genome, res["schedule"], out_dir)
    tp_paths = emit_supernic_tapeout_pack(genome, out_dir)
    spice_path = Path(out_dir) / "spice" / "comatrix_pdn_transient.sp"
    spice_path.parent.mkdir(parents=True, exist_ok=True)
    spice_path.write_text(emit_ngspice_pdn_netlist(genome), encoding="utf-8")
    all_files = {**hw_paths, **tp_paths, "spice/comatrix_pdn_transient.sp": str(spice_path)}
    print(json.dumps({"genome_sha256": genome.genome_sha256(), "file_count": len(all_files), "files": all_files}, indent=2))
    return 0


def cmd_data_room(out_zip: str) -> int:
    genome = FabricCoordinationGenome(
        genome_id="comatrix-frontier-v4",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(racks=8, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(),
    )
    summary = export_executive_data_room(genome, out_zip)
    print(json.dumps(summary, indent=2))
    return 0


def cmd_horizons_d_to_m() -> int:
    genome = FabricCoordinationGenome(
        genome_id="comatrix-planetary-v14",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(racks=8, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(),
    )
    rep = ComatrixBenchConformanceSuite().run_all_horizons(genome)
    print(json.dumps(rep, indent=2))
    return 0 if rep["all_horizons_passed"] else 1


def cmd_horizons_n_to_z() -> int:
    genome = FabricCoordinationGenome(
        genome_id="comatrix-az-v27",
        workload=WorkloadPattern.ALLREDUCE_RING_TREE,
        topology=ClusterTopologySpec(racks=8, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(),
    )
    rep = PlanetaryDeterministicComputeOS().run_n_to_z(genome)
    print(json.dumps(rep, indent=2))
    return 0 if rep["all_horizons_passed"] else 1


def cmd_config_check() -> int:
    cfg = RuntimeConfig.from_env()
    print(json.dumps({"config_valid": True, "config": cfg.to_safe_dict()}, indent=2))
    return 0


def cmd_backup(db_path: str, dest: str) -> int:
    store = DurableStateStore(db_path)
    try:
        res = store.backup_atomic(dest)
    finally:
        store.close()
    print(json.dumps(res, indent=2))
    return 0


def cmd_optimize(workload: str) -> int:
    dag = ExperimentDAGStore(":memory:")
    report = ParetoCoOptimizer(dag).optimize(workload=WorkloadPattern(workload))
    report["dag_nodes_recorded"] = len(dag.list_nodes())
    dag.close()
    print(json.dumps(report, indent=2))
    return 0


def cmd_chaos() -> int:
    report = TierDChaosSuite().run_all()
    print(json.dumps(report, indent=2))
    return 0 if report["all_resilient"] else 1


def cmd_scale(workload: str) -> int:
    report = run_scale_sweep(workload=WorkloadPattern(workload))
    print(json.dumps(report, indent=2))
    return 0


def cmd_trace(trace_path: str) -> int:
    res = load_collective_trace(trace_path)
    print(
        json.dumps(
            {
                "trace_sha256": res["trace_sha256"],
                "effective_bottleneck_gbps": res["effective_bottleneck_gbps"],
                "outcome": res["outcome"].to_dict(),
            },
            indent=2,
        )
    )
    return 0


def cmd_hil_ingest(capture_path: str, secret: str) -> int:
    raw = json.loads(Path(capture_path).read_text(encoding="utf-8"))
    res = ingest_hil_capture(raw, hmac_secret=secret)
    print(json.dumps(res, indent=2))
    return 0 if res["airlock_passed"] else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="comatrix", description="CoMatrix North Star CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="Run full 3-workload end-to-end verification & FinOps demo")
    hw = sub.add_parser("emit-hardware", help="Emit C99, SystemVerilog RTL, testbenches & SSF venture spec")
    hw.add_argument("--out", default="exports/hw_bundle")
    tp = sub.add_parser("tapeout-pack", help="Emit complete Horizon B OpenLane 2 IHP SG13G2 + SPICE + SBY pack")
    tp.add_argument("--out", default="exports/tapeout_pack")
    dr = sub.add_parser("data-room", help="Export HMAC-signed offline Executive & Foundry Data Room (.zip)")
    dr.add_argument("--out", default="exports/comatrix_v4_data_room.zip")
    sub.add_parser("horizons-d-to-m", help="Run full Horizons D->M (v5.0->v14.0) ComatrixBench conformance suite")
    sub.add_parser("horizons-n-to-z", help="Run full Horizons N->Z (v15.0->v27.0) Planetary A-Z conformance suite")
    sub.add_parser("config-check", help="Validate runtime config fail-closed (COMATRIX_ENV=production)")
    bk = sub.add_parser("backup", help="Create atomic online SQLite WAL backup with SHA-256 sidecar")
    bk.add_argument("--db", default="data/comatrix_state.db")
    bk.add_argument("--out", default="exports/comatrix_state_backup.db")
    opt = sub.add_parser("optimize", help="Run autonomous MAP-Elites Pareto co-optimizer")
    opt.add_argument("--workload", default="allreduce_ring_tree")
    sub.add_parser("chaos", help="Run Tier-D 4-fault chaos & 800V DC 600kW surge suite")
    sc = sub.add_parser("scale", help="Run 64-to-1,024 GPU scale-out benchmark sweep")
    sc.add_argument("--workload", default="allreduce_ring_tree")
    tr = sub.add_parser("trace", help="Ingest and replay a PyTorch/NCCL/NIXL JSON collective trace")
    tr.add_argument("path")
    hil = sub.add_parser("hil-ingest", help="Run fail-closed 6-mark HIL Measured airlock on a capture JSON")
    hil.add_argument("path")
    hil.add_argument("--secret", default="demo-cluster-secret")
    srv = sub.add_parser("serve", help="Run Two-Room Public/NDA HTTP Portal")
    srv.add_argument("--host", default="127.0.0.1")
    srv.add_argument("--port", type=int, default=8090)
    sub.add_parser("mcp", help="Run JSON-RPC 2.0 MCP server on stdio")

    args = parser.parse_args(argv)
    if args.cmd == "demo":
        return cmd_demo()
    if args.cmd == "emit-hardware":
        return cmd_emit_hardware(args.out)
    if args.cmd == "tapeout-pack":
        return cmd_tapeout_pack(args.out)
    if args.cmd == "data-room":
        return cmd_data_room(args.out)
    if args.cmd == "horizons-d-to-m":
        return cmd_horizons_d_to_m()
    if args.cmd == "horizons-n-to-z":
        return cmd_horizons_n_to_z()
    if args.cmd == "config-check":
        return cmd_config_check()
    if args.cmd == "backup":
        return cmd_backup(args.db, args.out)
    if args.cmd == "optimize":
        return cmd_optimize(args.workload)
    if args.cmd == "chaos":
        return cmd_chaos()
    if args.cmd == "scale":
        return cmd_scale(args.workload)
    if args.cmd == "trace":
        return cmd_trace(args.path)
    if args.cmd == "hil-ingest":
        return cmd_hil_ingest(args.path, args.secret)
    if args.cmd == "serve":
        run_portal_server(host=args.host, port=args.port)
        return 0
    if args.cmd == "mcp":
        CoMatrixMCPServer(REPO_ROOT).serve_stdio()
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
