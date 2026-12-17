# ADR-0024: Horizon L (`v13.0`) — SLA-Backed GPU-SPV Financialization & Compute Derivatives

- **Status:** Accepted | **Date:** 2026-12-17 | **Enforcing CI Check:** `tests/test_horizons_d_to_m.py::test_horizon_l_gpu_spv_financialization`

## Decision
Implement `GpuSpvFinancializationEngine` in Layer 3 (`packages/comatrix_physics/horizons_physics.py`) translating deterministic MFU/throughput gains into senior debt DSCR uplift (`>= 1.50×`), credit spread compression (bps), and annual interest savings.
