# ADR-0025: Horizon M (`v14.0`) — Open Deterministic Compute Standard (`ComatrixBench`) & Planetary Mesh

- **Status:** Accepted | **Date:** 2026-12-17 | **Enforcing CI Check:** `tests/test_horizons_d_to_m.py::test_horizon_m_comatrixbench_conformance_suite`

## Decision
Implement `ComatrixBenchConformanceSuite` in Layer 4 (`packages/comatrix_silicon/horizons_evolution.py`) defining 9 open RFC conformance checks (`RFC-COMATRIX-01` through `09`) spanning UEC, IEEE-1588 PTP, CXL 3.1, 3D-IC thermals, sovereign isolation, GW grid dispatch, and recursive silicon evolution.
