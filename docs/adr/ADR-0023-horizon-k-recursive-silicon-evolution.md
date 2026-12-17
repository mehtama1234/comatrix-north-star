# ADR-0023: Horizon K (`v12.0`) — Self-Driving Fab-to-Rack Recursive Silicon Evolution (`Gen N → N+1`)

- **Status:** Accepted | **Date:** 2026-12-17 | **Enforcing CI Check:** `tests/test_horizons_d_to_m.py::test_horizon_k_recursive_silicon_evolver`

## Decision
Implement `RecursiveSiliconEvolver` in Layer 4 (`packages/comatrix_silicon/horizons_evolution.py`) recalibrating Tier-A/B/C/D surrogates within `< 2%` delta and automatically emitting the `comatrix-coord-nic-gen2` 1.6T Optical SuperNIC `ChipVentureGenome v1` for `silicon-startup-factory`.
