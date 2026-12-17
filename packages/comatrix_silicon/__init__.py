"""Layer 4: Hardware Pacer RTL/C99 Emitters & Silicon Startup Factory Handoff (ADR-0006)."""

from .emitters import (
    emit_c99_nic_pacer,
    emit_hardware_bundle,
    emit_silicon_venture_genome,
    emit_systemverilog_pacer,
)

__all__ = [
    "emit_c99_nic_pacer",
    "emit_hardware_bundle",
    "emit_silicon_venture_genome",
    "emit_systemverilog_pacer",
]
