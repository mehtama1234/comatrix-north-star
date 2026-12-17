"""Layer 4: Hardware Pacer RTL/C99 Emitters, Bit-Exact Co-Verification & HIL Airlock Bridge."""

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

__all__ = [
    "emit_c99_nic_pacer",
    "emit_c99_test_harness",
    "emit_hardware_bundle",
    "emit_silicon_venture_genome",
    "emit_systemverilog_pacer",
    "emit_systemverilog_testbench",
    "ingest_hil_capture",
    "verify_hardware_bit_exact_parity",
]
