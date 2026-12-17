# ADR-0020: Horizon H (`v9.0`) — 3D-IC Thermal & Reliability-Aware Traffic Shaping

- **Status:** Accepted | **Date:** 2026-12-17 | **Enforcing CI Check:** `tests/test_horizons_d_to_m.py::test_horizon_h_thermal_reliability_shaper`

## Decision
Implement `ThermalReliabilityShaper` in Layer 3 (`packages/comatrix_physics/horizons_physics.py`) using Arrhenius acceleration modeling (`Ea = 0.7 eV`) to shape collective traffic away from 3D-IC HBM hotspots before throttling, raising fleet MTBF by `>= 25%`.
