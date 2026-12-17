# ADR-0018: Horizon F (`v7.0`) — Co-Packaged Optics (CPO) & Optical Circuit Switch (OCS) Co-Scheduling

- **Status:** Accepted | **Date:** 2026-12-17 | **Enforcing CI Check:** `tests/test_horizons_d_to_m.py::test_horizon_f_cpo_ocs_coscheduler`

## Decision
Implement `CpoOcsCoScheduler` in Layer 2 (`packages/comatrix_engine/horizons_fabric.py`) jointly scheduling microsecond OCS wavelength reconfigurations and deterministic packet release slots, cutting switch hops by `50%` and optical transceiver energy (`pJ/bit`) by `>= 35%`.
