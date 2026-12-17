# ADR-0006: Hardware Pacer RTL/C99 Emitters & Silicon Startup Factory Handoff

**In short.** From the exact same `FabricCoordinationGenome v1` and deterministic slot schedule, Layer 4 emits bit-exact C99 zero-malloc SmartNIC firmware, synthesizable SystemVerilog hardware pacer RTL, and a drop-in `ChipVentureGenome v1` manifest for `silicon-startup-factory`.

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Silicon Architecture & Hardware-Software Co-Design
- **Enforcing CI Check:** `tests/test_silicon_emitters.py`

## Context
While Phase 1 deploys CoMatrix as a zero-forklift software/eBPF/NCCL shim, host OS scheduling jitter (2–15 µs) eventually caps deterministic precision at 800G/1.6T link speeds. Bridging seamlessly to SmartNIC/FPGA offload (Phase 2) and a dedicated UCIe CoMatrix Coordination Chiplet / Optical SuperNIC (Phase 3) requires Day-0 hardware-software parity—the core principle of `silicon-startup-factory` and `ai-hardware-analysis` ADR-004.

## Decision
Implement `packages/comatrix_silicon/` with three deterministic emitters:
1. **`emit_c99_nic_pacer()`:** Emits zero-`malloc`, MISRA-friendly C99 headers and source (`comatrix_pacer.h`, `comatrix_pacer.c`) containing the static slot schedule table, O(1) PTP-timestamped release comparator, and `di/dt` rack-phase offset register.
2. **`emit_systemverilog_pacer()`:** Emits synthesizable SystemVerilog (`comatrix_slot_pacer.sv`) implementing a PTP-synchronized hardware release timer, credit-paced TX arbiter, and `phase_stagger_cycles` counter suitable for FPGA/SmartNIC synthesis (Verilator / Yosys / OpenLane 2).
3. **`emit_silicon_venture_genome()`:** Exports a schema-compliant `ChipVentureGenome v1` (`ventures/comatrix-coord-nic/venture_spec.json`) targeting `silicon-startup-factory` (coupling `cxl-pool-fabric` and `opti-link-cpp` optical SuperNIC packaging with the CoMatrix Coordination Engine).

## Alternatives Considered
- **Separate hand-written RTL disconnected from the software scheduler:** Rejected; guarantees schedule/RTL divergence and re-spin risk.

## Consequences
- One genome drives software simulation, SmartNIC C99 firmware, FPGA/ASIC SystemVerilog RTL, and semiconductor venture unit economics.

## Verification
- `tests/test_silicon_emitters.py`
