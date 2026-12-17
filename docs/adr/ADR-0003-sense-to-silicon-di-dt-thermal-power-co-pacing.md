# ADR-0003: Sense-to-Silicon `di/dt` PDN Droop & Rack Thermal Co-Pacing

**In short.** Synchronized lockstep GPU execution eliminates network stragglers but creates simultaneous rack-level current surges (`di/dt`). We couple deterministic network pacing with a Sense-to-Silicon PDN/thermal physics guard that applies bounded rack-phase micro-staggering to keep voltage droop and junction temperatures inside safe envelopes.

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Sense-to-Silicon Physics, Power Electronics & Cluster Infra
- **Enforcing CI Check:** `tests/test_physics_and_verification.py`

## Context
Unnoticed by pure networking teams, eliminating network stragglers introduces a dangerous physical side effect on modern 120 kW liquid-cooled AI racks (e.g., 72-GPU NVL72 / 8-rack pods):
- In uncoordinated clusters, network jitter accidentally smears out when GPUs exit barriers and resume high-current Tensor Core GEMMs.
- Under *naive* lockstep coordination, all GPUs across all racks resume full-TDP compute on the exact same microsecond.
- Simultaneous idle-to-peak current steps (`ΔI` across 48V/800V busbars) induce severe `L * di/dt` voltage droop (`ΔV = L_eff * dI/dt + R_pdn * ΔI`), risking PSU overcurrent trips, VRM droop-induced clock throttling, and localized HBM/coolant thermal spikes.

Insights from our `thermalrack-ai`, `gridcompute-os`, `energy-compute-sensing-research`, and `silicon-startup-factory/ventures/grid-pulse-ic` repos directly address this boundary.

## Decision
1. Implement `SenseToSiliconPhysicsGuard` in `packages/comatrix_physics/pdn_thermal.py` to model rack-level `di/dt` ramp rate (`A/us`), PDN voltage droop (`mV` and `% of nominal`), steady-state and transient GPU/HBM junction temperature (`°C`), and cluster energy efficiency (`Wh/1M tokens` and `kW` saved).
2. Support **Physics-Aware Micro-Staggering** (`phase_stagger_us` per rack group): staggers rack compute resumption by microseconds (e.g., `25–100 us`, <0.2% of a step time) so aggregate busbar `di/dt` drops by `1 / num_phase_groups` while preserving deterministic, congestion-free collective arrival.
3. Couple the physics model with `GpuSpvFinOpsModel` (adapted from `gpuspv-credit` & `inferlens-bench`) to quantify Neocloud EBITDA uplift, payback compression, and GPU-SPV DSCR improvement from verified MFU and power-efficiency gains.

## Alternatives Considered
- **Ignore power/thermal physics in the network scheduler:** Rejected; risks hardware clock throttling or PSU trips that silently erase network speedup in production 120 kW racks.
- **Over-provision PSU/capacitors by 2×:** Rejected; violates CoMatrix's "no forklift upgrades" deployment thesis.

## Consequences
- CoMatrix North Star becomes a true **Sense-to-Fabric-to-Silicon** system that outperforms pure-software network schedulers on real physical racks.
- Schedules violating `max_pdn_droop_pct` or `max_junction_temp_c` fail closed in Tier-D verification.

## Verification
- `tests/test_physics_and_verification.py`
