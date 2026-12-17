"""Layer 4: Hardware Pacer RTL/C99 Emitters, Bit-Exact Co-Verification & HIL Airlock Bridge."""

from .data_room import export_executive_data_room
from .emitters import (
    emit_c99_nic_pacer,
    emit_c99_test_harness,
    emit_hardware_bundle,
    emit_silicon_venture_genome,
    emit_systemverilog_pacer,
    emit_systemverilog_testbench,
    verify_hardware_bit_exact_parity,
)
from .hil_bridge import ingest_hil_capture
from .horizons_evolution import ComatrixBenchConformanceSuite, RecursiveSiliconEvolver
from .horizons_n_to_z_civilization import (
    AutonomousComputeClearinghouse,
    CircularSiliconCarbonLedger,
    PlanetaryDeterministicComputeOS,
    SelfHealingSiliconFleet,
)
from .supernic_tapeout import (
    build_csr_map,
    build_silicon_floorplan,
    emit_openlane2_ihp_pack,
    emit_supernic_tapeout_pack,
    emit_supernic_top_sv,
    emit_supernic_top_tb_sv,
)

__all__ = [
    "AutonomousComputeClearinghouse",
    "CircularSiliconCarbonLedger",
    "ComatrixBenchConformanceSuite",
    "PlanetaryDeterministicComputeOS",
    "RecursiveSiliconEvolver",
    "SelfHealingSiliconFleet",
    "build_csr_map",
    "build_silicon_floorplan",
    "emit_c99_nic_pacer",
    "emit_c99_test_harness",
    "emit_hardware_bundle",
    "emit_openlane2_ihp_pack",
    "emit_silicon_venture_genome",
    "emit_supernic_tapeout_pack",
    "emit_supernic_top_sv",
    "emit_supernic_top_tb_sv",
    "emit_systemverilog_pacer",
    "emit_systemverilog_testbench",
    "export_executive_data_room",
    "ingest_hil_capture",
    "verify_hardware_bit_exact_parity",
]
