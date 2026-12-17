# ADR-0022: Horizon J (`v11.0`) — GW-Scale Utility Electron-FLOP Co-Dispatch

- **Status:** Accepted | **Date:** 2026-12-17 | **Enforcing CI Check:** `tests/test_horizons_d_to_m.py::test_horizon_j_gw_utility_codispatcher`

## Decision
Implement `GwUtilityCoDispatcher` in Layer 3 (`packages/comatrix_physics/horizons_physics.py`) co-dispatching 1 GW AI campuses with BESS and batch-GPU flexibility in merit order to satisfy `< 500 ms` ISO/RTO frequency-regulation signals with zero training checkpoint loss.
