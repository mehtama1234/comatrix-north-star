"""Two-Room Public/NDA HTTP Portal & Signed .zip Proof Dossier (Layer 5)."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from typing import Any
import zipfile

from comatrix_contracts import (
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
    sha256_canonical,
)
from comatrix_kernel import AuditLedger, HitlQueue, ReleaseEvalGate, ShadowDiffEngine
from comatrix_physics import FourTierVerificationPyramid
from comatrix_silicon import emit_c99_nic_pacer, emit_silicon_venture_genome, emit_systemverilog_pacer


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
    """Testable Two-Room Portal core (Public Room 1 + NDA Bearer Room 2)."""

    def __init__(self, nda_token: str | None = None) -> None:
        self.nda_token = nda_token or os.environ.get("COMATRIX_NDA_TOKEN", "nda-demo-token")
        self.ledger = AuditLedger()
        self.hitl = HitlQueue(self.ledger)
        self.shadow = ShadowDiffEngine()
        self.release_gate = ReleaseEvalGate()
        self.pyramid = FourTierVerificationPyramid()

    def default_genome(self, workload: str = "allreduce_ring_tree", racks: int = 8) -> FabricCoordinationGenome:
        return FabricCoordinationGenome(
            genome_id=f"comatrix-{workload}-{racks}r",
            workload=WorkloadPattern(workload),
            topology=ClusterTopologySpec(racks=racks, gpus_per_rack=8),
            physics=PhysicsEnvelopeSpec(),
        )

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
            html = _render_public_html()
            return 200, {"Content-Type": "text/html; charset=utf-8"}, html.encode("utf-8")

        if method == "GET" and path == "/deck":
            html = _render_deck_html()
            return 200, {"Content-Type": "text/html; charset=utf-8"}, html.encode("utf-8")

        if method == "GET" and path == "/api/simulate":
            res = self.run_pipeline(self.default_genome())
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


def _render_public_html() -> str:
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CoMatrix North Star — Deterministic GPU Fabric OS</title>
<style>
  body { margin:0; font-family: system-ui, -apple-system, sans-serif; background:#071114; color:#f1f5f6; }
  header { padding:24px 40px; border-bottom:1px solid #16323a; display:flex; justify-content:space-between; align-items:center; }
  .badge { font-size:12px; letter-spacing:.08em; text-transform:uppercase; padding:4px 10px; border-radius:999px; background:#132a30; color:#34e5b8; }
  main { max-width:1080px; margin:36px auto; padding:0 24px; display:grid; gap:24px; }
  .card { background:#0d1c21; border:1px solid #1a3740; border-radius:14px; padding:24px; }
  h1 { margin:0 0 8px; font-size:34px; font-weight:500; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:16px; }
  .kpi { background:#132a30; border-radius:10px; padding:16px; }
  .kpi b { display:block; font-size:26px; color:#34e5b8; margin-top:6px; }
  .warn { color:#ffae99; font-size:13px; }
  a { color:#7cf7d8; }
</style>
</head>
<body>
<header>
  <div><strong>CoMatrix North Star</strong> · Sense-to-Fabric-to-Silicon OS</div>
  <div><span class="badge">Room 1: Public · Simulated Evidence</span> · <a href="/deck">16:9 Deck</a></div>
</header>
<main>
  <div class="card">
    <h1>The smartest GPU is the one that isn't waiting.</h1>
    <p>Deterministic lockstep fabric coordination + Sense-to-Silicon di/dt PDN &amp; thermal co-pacing + SmartNIC/UCIe RTL handoff.</p>
    <p class="warn">Epistemic Notice: All figures shown in Room 1 are <strong>Simulated</strong> (<code>eligible_for_measured = false</code>). Physical execution is locked off by default.</p>
  </div>
  <div class="grid" id="kpis">
    <div class="kpi">Training Time Reduction<b id="k-train">Loading...</b></div>
    <div class="kpi">Inference Tokens/s Gain<b id="k-infer">Loading...</b></div>
    <div class="kpi">Staggered PDN Droop<b id="k-droop">Loading...</b></div>
    <div class="kpi">7-Attack Critic Gate<b id="k-critic">Loading...</b></div>
  </div>
</main>
<script>
fetch('/api/simulate').then(r=>r.json()).then(d=>{
  document.getElementById('k-train').textContent = '-' + d.outcome.training_time_reduction_pct + '%';
  document.getElementById('k-infer').textContent = '+' + d.outcome.inference_tokens_per_sec_gain_pct + '%';
  document.getElementById('k-droop').textContent = d.physics.staggered_pdn_droop_pct + '% (Safe)';
  document.getElementById('k-critic').textContent = d.critic.critic_passed ? '7/7 PASS' : 'BLOCKED';
});
</script>
</body></html>"""


def _render_deck_html() -> str:
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>CoMatrix North Star — 16:9 Executive Deck</title>
<style>
  body { margin:0; background:#071114; color:#fff; font-family:system-ui,sans-serif; padding:32px; display:grid; gap:24px; }
  section { aspect-ratio:16/9; max-width:960px; width:100%; margin:0 auto; background:linear-gradient(135deg,#132A30,#166977); border-radius:16px; padding:48px; box-sizing:border-box; display:grid; align-content:center; }
  h2 { font-size:36px; margin:0 0 12px; } p { font-size:20px; line-height:1.45; max-width:68ch; }
</style></head><body>
<section><h2>01 · CoMatrix North Star</h2><p>Unifying Deterministic GPU Fabric Coordination, Sense-to-Silicon di/dt PDN/Thermal Co-Pacing, and Silicon Startup Factory SuperNIC Chiplets.</p></section>
<section><h2>02 · The Physics Wall</h2><p>Lockstep traffic eliminates network stragglers, but naive simultaneous GEMM resumption causes rack-level di/dt voltage droop. Micro-staggered rack phases keep PDN droop under 5%.</p></section>
<section><h2>03 · Phased Commercial &amp; Silicon Path</h2><p>Phase 1: Zero-forklift eBPF/NCCL shim · Phase 2: C99/SystemVerilog SmartNIC overlay · Phase 3: UCIe Optical SuperNIC Chiplet via Silicon Startup Factory.</p></section>
</body></html>"""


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
