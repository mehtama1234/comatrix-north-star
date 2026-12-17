# ADR-0009: Autonomous Pareto Co-Optimization, Tier-D Chaos & HIL Airlock Bridge

**In short.** Close the `DEFINE -> EVALUATE -> CERTIFY -> MONITOR -> IMPROVE` loop with bit-exact Python↔C99↔SystemVerilog co-verification, collective trace ingestion, an autonomous MAP-Elites Pareto co-optimizer, a 4-fault Tier-D chaos suite (including 800V DC 600 kW racks), and a fail-closed HIL telemetry airlock bridge.

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Fabric Architecture, Sense-to-Silicon Physics & Verification
- **Enforcing CI Check:** `tests/test_milestone2_pareto_chaos_hil.py`

## Context
Milestone 1 established single-genome deterministic coordination, physics checking, and RTL/C99 emission. To operate as a production-grade autonomous fabric OS for Frontier Labs and Hyperscalers, the platform must also:
1. Prove 0-ns bit-exact parity between Python schedules, C99 SmartNIC firmware, and SystemVerilog hardware pacers.
2. Ingest external PyTorch/NCCL/NIXL collective traces across heterogeneous 400G/800G links.
3. Autonomously discover the Pareto frontier of Throughput × `di/dt` Droop × Energy/Token while logging both accepted and critic-rejected candidates into the immutable SQLite WAL DAG.
4. Prove fail-closed resilience under real cluster faults (link degradation, thermal excursion, PTP sync drift > 250 ns triggering 409 HITL halt, and 800V DC 600 kW rack surges).
5. Ingest physical switch/SmartNIC RDMA counter dumps (`ECN`/`CNP`/`PFC` + `ptp4l` offsets) through the 6-mark `Measured` airlock.

## Decision
1. **Bit-Exact Hardware Co-Verification (`packages/comatrix_silicon/emitters.py`):** Emit `test_comatrix_pacer.c` and `comatrix_slot_pacer_tb.sv` alongside firmware/RTL and expose `verify_hardware_bit_exact_parity()` (0-ns drift check + opportunistic `gcc`/`iverilog` execution with honest `Not installed` labeling).
2. **Trace Ingestion (`packages/comatrix_engine/trace_ingest.py`):** Normalize PyTorch/NCCL/NIXL JSON collective traces into replayable `FabricCoordinationGenome` runs with SHA-256 provenance.
3. **Autonomous Pareto Co-Optimizer (`packages/comatrix_physics/optimizer.py`):** Evaluate bounded `(slot_duration_us, phase_stagger_groups, phase_stagger_step_us)` grids, auto-reject unsafe unstaggered bursts via the 7-Attack Critic, and return the non-dominated Pareto frontier.
4. **Tier-D Chaos Suite (`packages/comatrix_physics/chaos.py`):** Execute 4 fault scenarios (`link_flap_degraded_250g`, `thermal_straggler_coolant_46c`, `ptp_clock_drift_410ns` triggering automatic 409 HITL halt, and `vera_rubin_800v_600kw_surge`).
5. **HIL Airlock Bridge (`packages/comatrix_silicon/hil_bridge.py`):** Parse SmartNIC/switch counter captures via `ingest_hil_capture()` and enforce the 6-mark fail-closed `promote_measured()` gate.

## Consequences
- Every autonomous optimization trial and chaos fault test is auditable, reproducible, and directly visualizable in Step 3 & Step 4 of the Signal Desk Editorial workbench.

## Verification
- `tests/test_milestone2_pareto_chaos_hil.py`
- `python cli/comatrix_cli.py optimize`
- `python cli/comatrix_cli.py chaos`
