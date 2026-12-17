# ADR-0017: Horizon E (`v6.0`) — Constrained Safe Continual-RL Fabric Scheduler

- **Status:** Accepted | **Date:** 2026-12-17 | **Enforcing CI Check:** `tests/test_horizons_d_to_m.py::test_horizon_e_constrained_safe_rl`

## Decision
Implement `ConstrainedSafeRLScheduler` in Layer 2 (`packages/comatrix_engine/horizons_fabric.py`) using a UCB-Lagrange contextual bandit wrapped in a hard safety shield (`phase_groups >= 4`, `slot_us >= 1.4`) to adapt live to shifting MoE expert skew with `0` safety violations.
