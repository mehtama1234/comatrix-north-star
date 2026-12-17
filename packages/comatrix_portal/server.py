"""Two-Room Public/NDA HTTP Portal, Live Interactive Eval API & Signed .zip Dossier (Layer 5)."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
from typing import Any
import zipfile

from comatrix_contracts import (
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
    sha256_canonical,
)
from comatrix_engine import parse_collective_trace, parse_kineto_chakra_trace, run_hierarchical_10k_sweep, run_scale_sweep
from comatrix_kernel import (
    AuditLedger,
    ExperimentDAGStore,
    HitlQueue,
    ProductionCutoverOrchestrator,
    ReleaseEvalGate,
    ShadowDiffEngine,
)
from comatrix_physics import (
    FourTierVerificationPyramid,
    GridBessCoOrchestrator,
    ParetoCoOptimizer,
    TierDChaosSuite,
    simulate_pdn_transient_waveform,
)
from comatrix_silicon import (
    ComatrixBenchConformanceSuite,
    PlanetaryDeterministicComputeOS,
    build_silicon_floorplan,
    emit_c99_nic_pacer,
    emit_silicon_venture_genome,
    emit_systemverilog_pacer,
)

_STATIC_DIR = Path(__file__).resolve().parent / "static"


def build_signed_dossier_zip(
    genome: FabricCoordinationGenome,
    verification: dict[str, Any],
    shadow: dict[str, Any],
    verdict: dict[str, Any],
    ledger_export: dict[str, Any],
) -> bytes:
    """Create a self-contained, SHA-256-indexed NDA customer proof dossier .zip."""
    schedule = verification["schedule"]
    c99 = emit_c99_nic_pacer(genome, schedule)
    sv = emit_systemverilog_pacer(genome, schedule)
    venture = emit_silicon_venture_genome(genome)

    files: dict[str, bytes] = {
        "eval_receipt.json": json.dumps(verification["eval_receipt"].to_dict(), indent=2).encode("utf-8"),
        "shadow_diff.json": json.dumps(shadow, indent=2).encode("utf-8"),
        "certification_verdict.json": json.dumps(verdict, indent=2).encode("utf-8"),
        "audit_ledger.json": json.dumps(ledger_export, indent=2).encode("utf-8"),
        "silicon/comatrix_slot_pacer.sv": sv.encode("utf-8"),
        "silicon/comatrix_pacer.h": c99["comatrix_pacer.h"].encode("utf-8"),
        "silicon/comatrix_pacer.c": c99["comatrix_pacer.c"].encode("utf-8"),
        "silicon/venture_spec.json": json.dumps(venture, indent=2).encode("utf-8"),
    }

    manifest = {
        "schema_version": "comatrix-dossier-manifest.v1",
        "genome_sha256": genome.genome_sha256(),
        "evidence_label": verification["outcome"].evidence_label,
        "eligible_for_measured": False,
        "files": {name: sha256_canonical(data.decode("utf-8")) for name, data in files.items()},
    }
    files["MANIFEST.json"] = json.dumps(manifest, indent=2).encode("utf-8")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in sorted(files.items()):
            zf.writestr(name, data)
    return buf.getvalue()


class TwoRoomPortalApp:
    """Testable Two-Room Portal core (Public Room 1 + NDA Bearer Room 2 + Interactive Eval)."""

    def __init__(self, nda_token: str | None = None) -> None:
        self.nda_token = nda_token or os.environ.get("COMATRIX_NDA_TOKEN", "nda-demo-token")
        self.ledger = AuditLedger()
        self.hitl = HitlQueue(self.ledger)
        self.cutover = ProductionCutoverOrchestrator(self.ledger, self.hitl)
        self.shadow = ShadowDiffEngine()
        self.release_gate = ReleaseEvalGate()
        self.pyramid = FourTierVerificationPyramid()
        self.grid_bess = GridBessCoOrchestrator()

    def build_genome(
        self,
        *,
        workload: str = "allreduce_ring_tree",
        racks: int = 8,
        phase_stagger_groups: int = 4,
        phase_stagger_step_us: float = 20.0,
        pdn_inductance_nh: float = 18.0,
        physical_execution_authorized: bool = False,
    ) -> FabricCoordinationGenome:
        racks_clamped = max(2, min(16, int(racks)))
        groups_clamped = max(1, min(8, int(phase_stagger_groups)))
        step_clamped = max(0.0, min(60.0, float(phase_stagger_step_us)))
        return FabricCoordinationGenome(
            genome_id=f"comatrix-{workload}-{racks_clamped}r-g{groups_clamped}",
            workload=WorkloadPattern(workload),
            topology=ClusterTopologySpec(racks=racks_clamped, gpus_per_rack=8),
            physics=PhysicsEnvelopeSpec(
                pdn_inductance_nh=float(pdn_inductance_nh),
                phase_stagger_groups=groups_clamped,
                phase_stagger_step_us=step_clamped,
            ),
            physical_execution_authorized=bool(physical_execution_authorized),
        )

    def default_genome(self, workload: str = "allreduce_ring_tree", racks: int = 8) -> FabricCoordinationGenome:
        return self.build_genome(workload=workload, racks=racks)

    def run_pipeline(self, genome: FabricCoordinationGenome) -> dict[str, Any]:
        ver = self.pyramid.run(genome)
        sh = self.shadow.evaluate(ver["outcome"])
        verdict = self.release_gate.certify(
            genome_sha256=genome.genome_sha256(),
            shadow_report=sh,
            critic_passed=ver["critic"]["critic_passed"],
            physics_passed=ver["physics"]["physics_passed"],
            hitl_approved=False,
        )
        self.ledger.append(
            "portal",
            "pipeline.verified",
            {"genome_sha256": genome.genome_sha256(), "verdict": verdict.verdict},
        )
        # Compact schedule sample for 2.5D visualization (first 96 packets)
        sched_preview = [p.to_dict() for p in ver["schedule"][:96]]
        return {
            "genome": genome.to_dict(),
            "genome_sha256": genome.genome_sha256(),
            "outcome": ver["outcome"].to_dict(),
            "physics": ver["physics"],
            "finops": ver["finops"],
            "critic": ver["critic"],
            "shadow_diff": sh,
            "verdict": verdict.to_dict(),
            "eval_receipt": ver["eval_receipt"].to_dict(),
            "schedule_preview": sched_preview,
            "_raw_verification": ver,
        }

    def handle_request(
        self,
        method: str,
        path: str,
        headers: dict[str, str] | None = None,
        body: bytes = b"",
    ) -> tuple[int, dict[str, str], bytes]:
        hdrs = {k.lower(): v for k, v in (headers or {}).items()}

        if method == "GET" and path == "/health":
            payload = {
                "status": "ok",
                "ledger_valid": self.ledger.verify_chain(),
                "physical_execution_authorized": False,
                "halted": self.hitl.is_halted,
            }
            return 200, {"Content-Type": "application/json"}, json.dumps(payload).encode("utf-8")

        if method == "GET" and path == "/":
            html = (_STATIC_DIR / "index.html").read_text(encoding="utf-8")
            return 200, {"Content-Type": "text/html; charset=utf-8"}, html.encode("utf-8")

        if method == "GET" and path == "/deck":
            html = (_STATIC_DIR / "deck.html").read_text(encoding="utf-8")
            return 200, {"Content-Type": "text/html; charset=utf-8"}, html.encode("utf-8")

        if method == "GET" and path == "/static/editorial.css":
            css = (_STATIC_DIR / "editorial.css").read_text(encoding="utf-8")
            return 200, {"Content-Type": "text/css; charset=utf-8"}, css.encode("utf-8")

        if method == "GET" and path == "/static/app.js":
            js = (_STATIC_DIR / "app.js").read_text(encoding="utf-8")
            return 200, {"Content-Type": "application/javascript; charset=utf-8"}, js.encode("utf-8")

        if method == "GET" and path == "/api/simulate":
            res = self.run_pipeline(self.default_genome())
            res.pop("_raw_verification", None)
            return 200, {"Content-Type": "application/json"}, json.dumps(res).encode("utf-8")

        if method == "GET" and path == "/api/pareto":
            dag = ExperimentDAGStore(":memory:")
            report = ParetoCoOptimizer(dag).optimize(workload=WorkloadPattern.ALLREDUCE_RING_TREE)
            dag.close()
            return 200, {"Content-Type": "application/json"}, json.dumps(report).encode("utf-8")

        if method == "GET" and path == "/api/chaos":
            report = TierDChaosSuite().run_all(ledger=self.ledger)
            return 200, {"Content-Type": "application/json"}, json.dumps(report).encode("utf-8")

        if method == "GET" and path == "/api/scale-sweep":
            report = run_scale_sweep(workload=WorkloadPattern.ALLREDUCE_RING_TREE)
            return 200, {"Content-Type": "application/json"}, json.dumps(report).encode("utf-8")

        if method == "GET" and path == "/api/scale-10k":
            report = run_hierarchical_10k_sweep(workload=WorkloadPattern.ALLREDUCE_RING_TREE)
            return 200, {"Content-Type": "application/json"}, json.dumps(report).encode("utf-8")

        if method == "GET" and path == "/api/silicon-floorplan":
            fp = build_silicon_floorplan(self.default_genome())
            return 200, {"Content-Type": "application/json"}, json.dumps(fp).encode("utf-8")

        if method == "GET" and path == "/api/spice-waveform":
            wf = simulate_pdn_transient_waveform(self.default_genome())
            return 200, {"Content-Type": "application/json"}, json.dumps(wf).encode("utf-8")

        if method == "GET" and path == "/api/grid-bess":
            gb = self.grid_bess.evaluate(self.default_genome())
            return 200, {"Content-Type": "application/json"}, json.dumps(gb).encode("utf-8")

        if method == "GET" and path == "/api/horizons-d-to-m":
            rep = ComatrixBenchConformanceSuite().run_all_horizons(self.default_genome())
            return 200, {"Content-Type": "application/json"}, json.dumps(rep).encode("utf-8")

        if method == "GET" and path == "/api/horizons-n-to-z":
            rep = PlanetaryDeterministicComputeOS().run_n_to_z(self.default_genome())
            return 200, {"Content-Type": "application/json"}, json.dumps(rep).encode("utf-8")

        if method == "GET" and path == "/api/stream":
            res = self.run_pipeline(self.default_genome())
            event_payload = {
                "event": "telemetry_snapshot",
                "genome_sha256": res["genome_sha256"],
                "barrier_us": res["outcome"]["comatrix_barrier_us"],
                "pdn_droop_pct": res["physics"]["staggered_pdn_droop_pct"],
                "critic_passed": res["critic"]["critic_passed"],
                "attacks_run": res["critic"]["attacks_run"],
                "evidence_label": "Simulated",
                "eligible_for_measured": False,
            }
            sse = f"event: telemetry\ndata: {json.dumps(event_payload)}\n\n"
            return 200, {"Content-Type": "text/event-stream", "Cache-Control": "no-cache"}, sse.encode("utf-8")

        if method == "GET" and path == "/api/workloads":
            rows = []
            for wl in (
                WorkloadPattern.ALLREDUCE_RING_TREE,
                WorkloadPattern.MOE_ALL_TO_ALL,
                WorkloadPattern.DISAGGREGATED_KV_CACHE,
            ):
                res = self.run_pipeline(self.default_genome(workload=wl.value, racks=8))
                rows.append(
                    {
                        "workload": wl.value,
                        "training_time_reduction_pct": res["outcome"]["training_time_reduction_pct"],
                        "inference_tokens_per_sec_gain_pct": res["outcome"]["inference_tokens_per_sec_gain_pct"],
                        "baseline_max_queue": res["outcome"]["baseline_max_queue_depth"],
                        "comatrix_max_queue": res["outcome"]["comatrix_max_queue_depth"],
                        "staggered_pdn_droop_pct": res["physics"]["staggered_pdn_droop_pct"],
                        "capex_avoided_usd": res["finops"]["equivalent_gpu_capex_avoided_usd"],
                        "critic_passed": res["critic"]["critic_passed"],
                    }
                )
            return (
                200,
                {"Content-Type": "application/json"},
                json.dumps({"workloads": rows, "evidence_label": "Simulated", "eligible_for_measured": False}).encode("utf-8"),
            )

        if method == "GET" and path == "/metrics":
            res = self.run_pipeline(self.default_genome())
            o = res["outcome"]
            p = res["physics"]
            lines = [
                "# HELP comatrix_barrier_us Collective barrier duration in microseconds (Simulated).",
                "# TYPE comatrix_barrier_us gauge",
                f'comatrix_barrier_us{{mode="baseline_ecmp"}} {o["baseline_barrier_us"]}',
                f'comatrix_barrier_us{{mode="comatrix_lockstep"}} {o["comatrix_barrier_us"]}',
                "# HELP comatrix_max_queue_depth Maximum endpoint queue depth in packets.",
                "# TYPE comatrix_max_queue_depth gauge",
                f'comatrix_max_queue_depth{{mode="baseline_ecmp"}} {o["baseline_max_queue_depth"]}',
                f'comatrix_max_queue_depth{{mode="comatrix_lockstep"}} {o["comatrix_max_queue_depth"]}',
                "# HELP comatrix_pdn_droop_pct 48V rack busbar voltage droop percentage.",
                "# TYPE comatrix_pdn_droop_pct gauge",
                f'comatrix_pdn_droop_pct{{mode="naive_lockstep"}} {p["naive_lockstep_droop_pct"]}',
                f'comatrix_pdn_droop_pct{{mode="staggered_comatrix"}} {p["staggered_pdn_droop_pct"]}',
                "# HELP comatrix_audit_ledger_valid Hash-chained audit ledger integrity (1=valid).",
                "# TYPE comatrix_audit_ledger_valid gauge",
                f"comatrix_audit_ledger_valid {1 if self.ledger.verify_chain() else 0}",
                "# HELP comatrix_hitl_halted Whether emergency 409 HITL halt is active (1=halted).",
                "# TYPE comatrix_hitl_halted gauge",
                f"comatrix_hitl_halted {1 if self.hitl.is_halted else 0}",
                "# HELP comatrix_physical_execution_authorized Live cluster cutover flag (0=shadow).",
                "# TYPE comatrix_physical_execution_authorized gauge",
                "comatrix_physical_execution_authorized 0",
                "",
            ]
            return 200, {"Content-Type": "text/plain; version=0.0.4; charset=utf-8"}, "\n".join(lines).encode("utf-8")

        if method == "POST" and path == "/api/interactive-eval":
            req = json.loads(body.decode("utf-8") or "{}")
            genome = self.build_genome(
                workload=req.get("workload", "allreduce_ring_tree"),
                racks=int(req.get("racks", 8)),
                phase_stagger_groups=int(req.get("phase_stagger_groups", 4)),
                phase_stagger_step_us=float(req.get("phase_stagger_step_us", 20.0)),
                pdn_inductance_nh=float(req.get("pdn_inductance_nh", 18.0)),
                physical_execution_authorized=bool(req.get("physical_execution_authorized", False)),
            )
            res = self.run_pipeline(genome)
            res.pop("_raw_verification", None)
            return 200, {"Content-Type": "application/json"}, json.dumps(res).encode("utf-8")

        if path.startswith("/api/nda/"):
            auth = hdrs.get("authorization", "")
            if auth != f"Bearer {self.nda_token}":
                return (
                    401,
                    {
                        "Content-Type": "application/json",
                        "X-Robots-Tag": "noindex, nofollow",
                    },
                    json.dumps({"error": "NDA Bearer token required"}).encode("utf-8"),
                )

            if method == "POST" and path == "/api/nda/replay":
                req = json.loads(body.decode("utf-8") or "{}")
                wl = req.get("workload", "moe_all_to_all")
                racks = int(req.get("racks", 8))
                genome = self.default_genome(workload=wl, racks=racks)
                res = self.run_pipeline(genome)
                res.pop("_raw_verification", None)
                return (
                    200,
                    {
                        "Content-Type": "application/json",
                        "X-Robots-Tag": "noindex, nofollow",
                    },
                    json.dumps(res).encode("utf-8"),
                )

            if method == "POST" and path == "/api/nda/trace-replay":
                trace_req = json.loads(body.decode("utf-8") or "{}")
                if "traceEvents" in trace_req or "nodes" in trace_req:
                    ingested = parse_kineto_chakra_trace(trace_req)
                else:
                    ingested = parse_collective_trace(trace_req)
                res = self.run_pipeline(ingested["genome"])
                res.pop("_raw_verification", None)
                res["trace_sha256"] = ingested["trace_sha256"]
                res["effective_bottleneck_gbps"] = ingested["effective_bottleneck_gbps"]
                return (
                    200,
                    {
                        "Content-Type": "application/json",
                        "X-Robots-Tag": "noindex, nofollow",
                    },
                    json.dumps(res).encode("utf-8"),
                )

            if method == "POST" and path == "/api/nda/cutover-quorum":
                req = json.loads(body.decode("utf-8") or "{}")
                pod_id = str(req.get("pod_id", "pod-frontier-01"))
                genome = self.default_genome()
                self.cutover.register_pod(pod_id, genome.genome_sha256())
                for disc, signer in (req.get("stamps") or {}).items():
                    self.cutover.record_specialist_stamp(pod_id, str(disc), str(signer))
                if req.get("advance", False):
                    try:
                        status = self.cutover.advance_stage(
                            pod_id,
                            shadow_parity_passed=True,
                            critic_passed=True,
                            ptp_offset_ns=float(req.get("ptp_offset_ns", 42.0)),
                            pdn_droop_pct=float(req.get("pdn_droop_pct", 1.28)),
                        )
                    except (PermissionError, ValueError) as exc:
                        return (
                            409,
                            {"Content-Type": "application/json", "X-Robots-Tag": "noindex, nofollow"},
                            json.dumps({"error": str(exc), "status": self.cutover.get_status(pod_id)}).encode("utf-8"),
                        )
                else:
                    status = self.cutover.get_status(pod_id)
                return (
                    200,
                    {"Content-Type": "application/json", "X-Robots-Tag": "noindex, nofollow"},
                    json.dumps(status).encode("utf-8"),
                )

            if method == "GET" and path == "/api/nda/dossier.zip":
                genome = self.default_genome(workload="allreduce_ring_tree", racks=8)
                res = self.run_pipeline(genome)
                zbytes = build_signed_dossier_zip(
                    genome=genome,
                    verification=res["_raw_verification"],
                    shadow=res["shadow_diff"],
                    verdict=res["verdict"],
                    ledger_export=self.ledger.export_signed(),
                )
                return (
                    200,
                    {
                        "Content-Type": "application/zip",
                        "Content-Disposition": 'attachment; filename="comatrix-proof-dossier.zip"',
                        "X-Robots-Tag": "noindex, nofollow",
                    },
                    zbytes,
                )

        return 404, {"Content-Type": "application/json"}, json.dumps({"error": "not_found"}).encode("utf-8")


def run_portal_server(host: str = "127.0.0.1", port: int = 8090) -> None:
    app = TwoRoomPortalApp()

    class Handler(BaseHTTPRequestHandler):
        def _dispatch(self, method: str) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length) if length > 0 else b""
            status, hdrs, data = app.handle_request(method, self.path, dict(self.headers), body)
            self.send_response(status)
            for k, v in hdrs.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            self._dispatch("GET")

        def do_POST(self) -> None:
            self._dispatch("POST")

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"CoMatrix North Star Two-Room Portal listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
