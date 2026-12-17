"""ADR-0006 verification: C99 zero-malloc firmware, SystemVerilog RTL & SSF ChipVentureGenome emitters."""

import json
from pathlib import Path

from comatrix_contracts import (
    ClusterTopologySpec,
    FabricCoordinationGenome,
    PhysicsEnvelopeSpec,
    WorkloadPattern,
)
from comatrix_engine import DeterministicCoordinator
from comatrix_silicon import emit_hardware_bundle


def test_hardware_bundle_emission_and_ssf_venture_compatibility(tmp_path: Path) -> None:
    genome = FabricCoordinationGenome(
        genome_id="hw-emit-test",
        workload=WorkloadPattern.DISAGGREGATED_KV_CACHE,
        topology=ClusterTopologySpec(racks=4, gpus_per_rack=8),
        physics=PhysicsEnvelopeSpec(),
    )
    schedule = DeterministicCoordinator().compile_schedule(genome)
    paths = emit_hardware_bundle(genome, schedule, tmp_path)

    assert set(paths.keys()) == {
        "comatrix_pacer.h",
        "comatrix_pacer.c",
        "test_comatrix_pacer.c",
        "comatrix_slot_pacer.sv",
        "comatrix_slot_pacer_tb.sv",
        "comatrix_slot_pacer_sva.sv",
        "test_comatrix_pacer_cocotb.py",
        "venture_spec.json",
    }

    c_src = Path(paths["comatrix_pacer.c"]).read_text(encoding="utf-8")
    assert "malloc(" not in c_src
    assert "comatrix_compute_release_ptp_ns" in c_src

    sv_src = Path(paths["comatrix_slot_pacer.sv"]).read_text(encoding="utf-8")
    assert "module comatrix_slot_pacer" in sv_src
    assert "rack_phase_offset_ns" in sv_src

    venture = json.loads(Path(paths["venture_spec.json"]).read_text(encoding="utf-8"))
    assert venture["schema_version"] == "chip-venture-genome.v1"
    assert venture["venture_slug"] == "comatrix-coord-nic"
    assert venture["epistemic"]["eligible_for_measured"] is False
