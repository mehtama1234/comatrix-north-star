"""Horizon C (v4.0.0): HMAC-SHA256-Signed Offline Executive & Foundry Tapeout Data Room Exporter (Layer 4)."""

from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path
from typing import Any
import zipfile

from comatrix_contracts import EvidenceLabel, FabricCoordinationGenome, canonical_json, sha256_canonical
from comatrix_engine import DeterministicCoordinator, run_hierarchical_10k_sweep
from comatrix_physics import (
    FourTierVerificationPyramid,
    GridBessCoOrchestrator,
    TierDChaosSuite,
    emit_ngspice_pdn_netlist,
)

from .emitters import emit_c99_nic_pacer, emit_silicon_venture_genome, emit_systemverilog_pacer, emit_systemverilog_sva
from .supernic_tapeout import build_csr_map, build_silicon_floorplan, emit_openlane2_ihp_pack, emit_supernic_top_sv


def export_executive_data_room(
    genome: FabricCoordinationGenome,
    out_zip: str | Path,
    *,
    hmac_secret: str = "comatrix-dataroom-v4-secret",
) -> dict[str, Any]:
    """Compile a self-contained, HMAC-SHA256-signed Executive & Foundry Data Room (.zip)."""
    out_path = Path(out_zip)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    schedule = DeterministicCoordinator().compile_schedule(genome)
    ver = FourTierVerificationPyramid().run(genome)
    scale10k = run_hierarchical_10k_sweep(workload=genome.workload)
    chaos = TierDChaosSuite().run_all()
    grid_bess = GridBessCoOrchestrator().evaluate(genome)
    c99 = emit_c99_nic_pacer(genome, schedule)
    ol_pack = emit_openlane2_ihp_pack(genome)

    files: dict[str, str] = {
        "executive/eval_receipt.json": json.dumps(ver["eval_receipt"].to_dict(), indent=2),
        "executive/scale_10240_gpu_fattree.json": json.dumps(scale10k, indent=2),
        "executive/tier_d_chaos_report.json": json.dumps(chaos, indent=2),
        "executive/grid_bess_800v_finops.json": json.dumps(grid_bess, indent=2),
        "silicon/comatrix_slot_pacer.sv": emit_systemverilog_pacer(genome, schedule),
        "silicon/comatrix_slot_pacer_sva.sv": emit_systemverilog_sva(genome),
        "silicon/comatrix_supernic_top.sv": emit_supernic_top_sv(genome),
        "silicon/comatrix_pacer.h": c99["comatrix_pacer.h"],
        "silicon/comatrix_pacer.c": c99["comatrix_pacer.c"],
        "silicon/csr_map.json": json.dumps(build_csr_map(genome), indent=2),
        "silicon/floorplan.json": json.dumps(build_silicon_floorplan(genome), indent=2),
        "silicon/venture_spec.json": json.dumps(emit_silicon_venture_genome(genome), indent=2),
        "spice/comatrix_pdn_transient.sp": emit_ngspice_pdn_netlist(genome),
    }
    for rel, content in ol_pack.items():
        files[f"foundry/{rel}"] = content

    file_hashes = {k: sha256_canonical(v) for k, v in sorted(files.items())}
    manifest_body = {
        "schema_version": "comatrix-executive-dataroom.v4",
        "genome_sha256": genome.genome_sha256(),
        "evidence_label": EvidenceLabel.SIMULATED.value,
        "eligible_for_measured": False,
        "file_count": len(file_hashes),
        "files": file_hashes,
    }
    manifest_hmac = hmac.new(
        hmac_secret.encode("utf-8"),
        canonical_json(manifest_body).encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    manifest = {**manifest_body, "manifest_hmac_sha256": manifest_hmac}
    files["MANIFEST.json"] = json.dumps(manifest, indent=2)

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, content in sorted(files.items()):
            zf.writestr(name, content.encode("utf-8"))

    return {
        "zip_path": str(out_path),
        "file_count": len(files),
        "genome_sha256": genome.genome_sha256(),
        "manifest_hmac_sha256": manifest_hmac,
        "evidence_label": EvidenceLabel.SIMULATED.value,
        "eligible_for_measured": False,
    }
