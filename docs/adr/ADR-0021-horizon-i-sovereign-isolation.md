# ADR-0021: Horizon I (`v10.0`) — Sovereign Multi-Tenant & Timing-Side-Channel-Free Fabric

- **Status:** Accepted | **Date:** 2026-12-17 | **Enforcing CI Check:** `tests/test_horizons_d_to_m.py::test_horizon_i_sovereign_isolation_guard`

## Decision
Implement `SovereignIsolationGuard` in Layer 3 (`packages/comatrix_physics/horizons_physics.py`) enforcing disjoint hardware slot partitions per tenant, constant-time padding (`0.0 ns` cross-tenant timing leakage), and SHA3-512 post-quantum-hardened control-plane envelopes.
