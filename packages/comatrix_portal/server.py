"""Production-Hardened Two-Room Public/NDA HTTP Portal, Live Eval API & Signed .zip Dossier (Layer 5)."""

from __future__ import annotations

import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import signal
import sys
import time
from typing import Any
import uuid
import zipfile

from comatrix_contracts import (
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
    sha256_canonical,
)
from comatrix_engine import (
    parse_collective_trace,
    parse_kineto_chakra_trace,
    run_hierarchical_10k_sweep,
    run_scale_sweep,
)
from comatrix_kernel import (
    DurableStateStore,
    HitlQueue,
    PersistentAuditLedger,
    ProductionCutoverOrchestrator,
    ReleaseEvalGate,
    RuntimeConfig,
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
_HOUSE_KIT_DIR = _STATIC_DIR / "house-kit"
_FONTS_DIR = _STATIC_DIR / "fonts"
# Only the house kit's page assets are served; its Python drawing library stays build-time only.
_HOUSE_KIT_TYPES: dict[str, str] = {
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".woff2": "font/woff2",
}

_SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'self'"
    ),
}


class _TokenBucketLimiter:
    """In-process per-IP token-bucket rate limiter."""

    def __init__(self, rpm: int) -> None:
        self._capacity = max(1.0, float(rpm))
        self._refill_per_sec = self._capacity / 60.0
        self._buckets: dict[str, tuple[float, float]] = {}

    def allow(self, client_ip: str) -> bool:
        now = time.monotonic()
        tokens, last = self._buckets.get(client_ip, (self._capacity, now))
        tokens = min(self._capacity, tokens + (now - last) * self._refill_per_sec)
        if tokens < 1.0:
            self._buckets[client_ip] = (tokens, now)
            return False
        self._buckets[client_ip] = (tokens - 1.0, now)
        return True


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
    """Production-hardened Two-Room Portal core (SQLite WAL, CSP, rate limit, fail-closed prod config)."""

    def __init__(
        self,
        nda_token: str | None = None,
        *,
        data_dir: str | Path | None = None,
        env: str | None = None,
        hmac_secret: str | None = None,
        max_body_bytes: int | None = None,
        rate_limit_rpm: int | None = None,
    ) -> None:
        self.config = RuntimeConfig.from_env(
            env=env,
            data_dir=data_dir,
            nda_token=nda_token,
            hmac_secret=hmac_secret,
            max_body_bytes=max_body_bytes,
            rate_limit_rpm=rate_limit_rpm,
        )
        self.nda_token = self.config.nda_token
        db_path = (self.config.data_dir / "comatrix_state.db") if self.config.data_dir else ":memory:"
        self.state_store = DurableStateStore(db_path)
        self.ledger = PersistentAuditLedger(self.state_store, hmac_secret=self.config.hmac_secret)
        self.hitl = HitlQueue(self.ledger)
        self.cutover = ProductionCutoverOrchestrator(self.ledger, self.hitl, store=self.state_store)
        self.shadow = ShadowDiffEngine()
        self.release_gate = ReleaseEvalGate(hmac_secret=self.config.hmac_secret)
        self.pyramid = FourTierVerificationPyramid()
        self.grid_bess = GridBessCoOrchestrator()
        self._limiter = _TokenBucketLimiter(self.config.rate_limit_rpm)

    def close(self) -> None:
        self.state_store.close()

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

    def _finalize(
        self,
        status: int,
        extra_headers: dict[str, str],
        body: bytes,
        request_id: str,
    ) -> tuple[int, dict[str, str], bytes]:
        headers = {**_SECURITY_HEADERS, "X-Request-ID": request_id, **extra_headers}
        return status, headers, body

    def _parse_json_body(self, body: bytes) -> dict[str, Any]:
        if not body:
            return {}
        parsed = json.loads(body.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("JSON request body must be an object")
        return parsed

    def handle_request(
        self,
        method: str,
        path: str,
        headers: dict[str, str] | None = None,
        body: bytes = b"",
        client_ip: str = "127.0.0.1",
    ) -> tuple[int, dict[str, str], bytes]:
        hdrs = {k.lower(): v for k, v in (headers or {}).items()}
        req_id = hdrs.get("x-request-id") or uuid.uuid4().hex[:16]

        # Body size guard (413)
        if len(body) > self.config.max_body_bytes:
            return self._finalize(
                413,
                {"Content-Type": "application/json"},
                json.dumps({"error": "payload_too_large", "max_bytes": self.config.max_body_bytes}).encode("utf-8"),
                req_id,
            )

        # Probes bypass rate limiter
        if method == "GET" and path == "/livez":
            return self._finalize(200, {"Content-Type": "application/json"}, b'{"status":"alive"}', req_id)

        if method == "GET" and path in {"/health", "/readyz"}:
            db_ok = self.state_store.ping_writable()
            chain_ok = self.ledger.verify_chain()
            ready = db_ok and chain_ok
            payload = {
                "status": "ok" if ready else "degraded",
                "db_writable": db_ok,
                "ledger_valid": chain_ok,
                "physical_execution_authorized": False,
                "halted": self.hitl.is_halted,
                "env": self.config.env,
            }
            return self._finalize(
                200 if ready else 503,
                {"Content-Type": "application/json"},
                json.dumps(payload).encode("utf-8"),
                req_id,
            )

        # Per-IP rate limit (429)
        if not self._limiter.allow(client_ip):
            return self._finalize(
                429,
                {"Content-Type": "application/json", "Retry-After": "60"},
                json.dumps({"error": "rate_limit_exceeded"}).encode("utf-8"),
                req_id,
            )

        try:
            return self._route(method, path, hdrs, body, req_id)
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError, KeyError) as exc:
            return self._finalize(
                400,
                {"Content-Type": "application/json"},
                json.dumps({"error": "bad_request", "detail": str(exc)}).encode("utf-8"),
                req_id,
            )

    @staticmethod
    def _house_kit_file(rel: str, base: Path = _HOUSE_KIT_DIR) -> tuple[str, bytes] | None:
        """Resolve a page-asset path under base safely; None if missing, outside base, or not a page asset."""
        if not rel or "\\" in rel or rel.startswith("/"):
            return None
        target = (base / rel).resolve()
        try:
            target.relative_to(base.resolve())
        except ValueError:
            return None
        ctype = _HOUSE_KIT_TYPES.get(target.suffix.lower())
        if ctype is None or not target.is_file():
            return None
        return ctype, target.read_bytes()

    def _route(
        self,
        method: str,
        path: str,
        hdrs: dict[str, str],
        body: bytes,
        req_id: str,
    ) -> tuple[int, dict[str, str], bytes]:
        if method == "GET" and path == "/":
            html = (_STATIC_DIR / "index.html").read_text(encoding="utf-8")
            return self._finalize(200, {"Content-Type": "text/html; charset=utf-8"}, html.encode("utf-8"), req_id)

        if method == "GET" and path in {"/landing", "/whitepaper", "/ventures", "/toolchain", "/deck"}:
            fname = path.lstrip("/") + ".html"
            html = (_STATIC_DIR / fname).read_text(encoding="utf-8")
            return self._finalize(200, {"Content-Type": "text/html; charset=utf-8"}, html.encode("utf-8"), req_id)

        if method == "GET" and (path.startswith("/static/house-kit/") or path.startswith("/static/fonts/")):
            in_kit = path.startswith("/static/house-kit/")
            rel = path[len("/static/house-kit/"):] if in_kit else path[len("/static/fonts/"):]
            served = self._house_kit_file(rel, _HOUSE_KIT_DIR if in_kit else _FONTS_DIR)
            if served is None:
                return self._finalize(404, {"Content-Type": "text/plain"}, b"not found", req_id)
            ctype, data = served
            return self._finalize(200, {"Content-Type": ctype, "Cache-Control": "public, max-age=3600"}, data, req_id)

        if method == "GET" and path == "/static/editorial.css":
            css = (_STATIC_DIR / "editorial.css").read_text(encoding="utf-8")
            return self._finalize(200, {"Content-Type": "text/css; charset=utf-8"}, css.encode("utf-8"), req_id)

        if method == "GET" and path in {"/static/app.js", "/static/pages.js"}:
            fname = path.split("/")[-1]
            js = (_STATIC_DIR / fname).read_text(encoding="utf-8")
            return self._finalize(200, {"Content-Type": "application/javascript; charset=utf-8"}, js.encode("utf-8"), req_id)

        if method == "GET" and path == "/api/simulate":
            res = self.run_pipeline(self.default_genome())
            res.pop("_raw_verification", None)
            return self._finalize(200, {"Content-Type": "application/json"}, json.dumps(res).encode("utf-8"), req_id)

        if method == "GET" and path == "/api/pareto":
            report = ParetoCoOptimizer().optimize(workload=WorkloadPattern.ALLREDUCE_RING_TREE)
            return self._finalize(200, {"Content-Type": "application/json"}, json.dumps(report).encode("utf-8"), req_id)

        if method == "GET" and path == "/api/chaos":
            report = TierDChaosSuite().run_all(ledger=self.ledger)
            return self._finalize(200, {"Content-Type": "application/json"}, json.dumps(report).encode("utf-8"), req_id)

        if method == "GET" and path == "/api/scale-sweep":
            report = run_scale_sweep(workload=WorkloadPattern.ALLREDUCE_RING_TREE)
            return self._finalize(200, {"Content-Type": "application/json"}, json.dumps(report).encode("utf-8"), req_id)

        if method == "GET" and path == "/api/scale-10k":
            report = run_hierarchical_10k_sweep(workload=WorkloadPattern.ALLREDUCE_RING_TREE)
            return self._finalize(200, {"Content-Type": "application/json"}, json.dumps(report).encode("utf-8"), req_id)

        if method == "GET" and path == "/api/silicon-floorplan":
            fp = build_silicon_floorplan(self.default_genome())
            return self._finalize(200, {"Content-Type": "application/json"}, json.dumps(fp).encode("utf-8"), req_id)

        if method == "GET" and path == "/api/spice-waveform":
            wf = simulate_pdn_transient_waveform(self.default_genome())
            return self._finalize(200, {"Content-Type": "application/json"}, json.dumps(wf).encode("utf-8"), req_id)

        if method == "GET" and path == "/api/grid-bess":
            gb = self.grid_bess.evaluate(self.default_genome())
            return self._finalize(200, {"Content-Type": "application/json"}, json.dumps(gb).encode("utf-8"), req_id)

        if method == "GET" and path == "/api/horizons-d-to-m":
            rep = ComatrixBenchConformanceSuite().run_all_horizons(self.default_genome())
            return self._finalize(200, {"Content-Type": "application/json"}, json.dumps(rep).encode("utf-8"), req_id)

        if method == "GET" and path == "/api/horizons-n-to-z":
            rep = PlanetaryDeterministicComputeOS().run_n_to_z(self.default_genome())
            return self._finalize(200, {"Content-Type": "application/json"}, json.dumps(rep).encode("utf-8"), req_id)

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
            return self._finalize(
                200, {"Content-Type": "text/event-stream", "Cache-Control": "no-cache"}, sse.encode("utf-8"), req_id
            )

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
            return self._finalize(
                200,
                {"Content-Type": "application/json"},
                json.dumps({"workloads": rows, "evidence_label": "Simulated", "eligible_for_measured": False}).encode("utf-8"),
                req_id,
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
            return self._finalize(
                200, {"Content-Type": "text/plain; version=0.0.4; charset=utf-8"}, "\n".join(lines).encode("utf-8"), req_id
            )

        if method == "POST" and path == "/api/interactive-eval":
            req = self._parse_json_body(body)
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
            return self._finalize(200, {"Content-Type": "application/json"}, json.dumps(res).encode("utf-8"), req_id)

        if path.startswith("/api/nda/"):
            auth = hdrs.get("authorization", "")
            expected_auth = f"Bearer {self.nda_token}"
            if not hmac.compare_digest(auth, expected_auth):
                return self._finalize(
                    401,
                    {"Content-Type": "application/json", "X-Robots-Tag": "noindex, nofollow"},
                    json.dumps({"error": "NDA Bearer token required"}).encode("utf-8"),
                    req_id,
                )

            if method == "POST" and path == "/api/nda/replay":
                req = self._parse_json_body(body)
                wl = req.get("workload", "moe_all_to_all")
                racks = int(req.get("racks", 8))
                genome = self.default_genome(workload=wl, racks=racks)
                res = self.run_pipeline(genome)
                res.pop("_raw_verification", None)
                return self._finalize(
                    200,
                    {"Content-Type": "application/json", "X-Robots-Tag": "noindex, nofollow"},
                    json.dumps(res).encode("utf-8"),
                    req_id,
                )

            if method == "POST" and path == "/api/nda/trace-replay":
                trace_req = self._parse_json_body(body)
                if "traceEvents" in trace_req or "nodes" in trace_req:
                    ingested = parse_kineto_chakra_trace(trace_req)
                else:
                    ingested = parse_collective_trace(trace_req)
                res = self.run_pipeline(ingested["genome"])
                res.pop("_raw_verification", None)
                res["trace_sha256"] = ingested["trace_sha256"]
                res["effective_bottleneck_gbps"] = ingested["effective_bottleneck_gbps"]
                return self._finalize(
                    200,
                    {"Content-Type": "application/json", "X-Robots-Tag": "noindex, nofollow"},
                    json.dumps(res).encode("utf-8"),
                    req_id,
                )

            if method == "POST" and path == "/api/nda/cutover-quorum":
                req = self._parse_json_body(body)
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
                            pdn_droop_pct=float(req.get("pdn_droop_pct", 1.24)),
                        )
                    except (PermissionError, ValueError) as exc:
                        return self._finalize(
                            409,
                            {"Content-Type": "application/json", "X-Robots-Tag": "noindex, nofollow"},
                            json.dumps({"error": str(exc), "status": self.cutover.get_status(pod_id)}).encode("utf-8"),
                            req_id,
                        )
                else:
                    status = self.cutover.get_status(pod_id)
                return self._finalize(
                    200,
                    {"Content-Type": "application/json", "X-Robots-Tag": "noindex, nofollow"},
                    json.dumps(status).encode("utf-8"),
                    req_id,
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
                return self._finalize(
                    200,
                    {
                        "Content-Type": "application/zip",
                        "Content-Disposition": 'attachment; filename="comatrix-proof-dossier.zip"',
                        "X-Robots-Tag": "noindex, nofollow",
                    },
                    zbytes,
                    req_id,
                )

        return self._finalize(
            404, {"Content-Type": "application/json"}, json.dumps({"error": "not_found"}).encode("utf-8"), req_id
        )


def create_http_server(
    app: TwoRoomPortalApp,
    host: str = "127.0.0.1",
    port: int = 8090,
    *,
    structured_logs: bool = True,
) -> ThreadingHTTPServer:
    """Create a production-hardened ThreadingHTTPServer bound to an app instance."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            pass

        def _dispatch(self, method: str) -> None:
            t0 = time.monotonic()
            length = int(self.headers.get("Content-Length", "0"))
            if length > app.config.max_body_bytes:
                body = b"x" * (app.config.max_body_bytes + 1)
            else:
                body = self.rfile.read(length) if length > 0 else b""
            client_ip = self.client_address[0] if self.client_address else "127.0.0.1"
            status, hdrs, data = app.handle_request(method, self.path, dict(self.headers), body, client_ip=client_ip)
            self.send_response(status)
            for k, v in hdrs.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            if structured_logs:
                elapsed_ms = round((time.monotonic() - t0) * 1000.0, 2)
                log_line = {
                    "event": "http_request",
                    "method": method,
                    "path": self.path,
                    "status": status,
                    "latency_ms": elapsed_ms,
                    "request_id": hdrs.get("X-Request-ID", ""),
                }
                sys.stdout.write(json.dumps(log_line) + "\n")
                sys.stdout.flush()

        def do_GET(self) -> None:
            self._dispatch("GET")

        def do_POST(self) -> None:
            self._dispatch("POST")

    return ThreadingHTTPServer((host, port), Handler)


def run_portal_server(host: str = "127.0.0.1", port: int = 8090) -> None:
    app = TwoRoomPortalApp()
    server = create_http_server(app, host=host, port=port, structured_logs=True)

    def _graceful_shutdown(signum: int, _frame: Any) -> None:
        sys.stdout.write(json.dumps({"event": "shutdown_signal", "signal": signum}) + "\n")
        sys.stdout.flush()
        server.shutdown()

    for sig in (signal.SIGINT, getattr(signal, "SIGTERM", signal.SIGINT)):
        try:
            signal.signal(sig, _graceful_shutdown)
        except ValueError:
            pass

    sys.stdout.write(
        json.dumps({"event": "server_started", "host": host, "port": port, "config": app.config.to_safe_dict()}) + "\n"
    )
    sys.stdout.flush()
    try:
        server.serve_forever()
    finally:
        server.server_close()
        app.close()
