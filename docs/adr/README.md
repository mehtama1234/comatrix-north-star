# Engineering Design Records (27 Decisions)

This folder records the **27 key engineering decisions** behind the CoMatrix platform. Every record explains what problem we faced, what we decided, why we chose it over alternatives, and which automated test verifies that the rule still holds.

## Complete Index

| Record | Plain-English Summary | Status | Automated Test Check |
| --- | --- | --- | --- |
| [ADR-0001](ADR-0001-strict-six-layer-dag-and-zero-dep-contracts.md) | Six one-way software layers and zero third-party runtime packages | Accepted | `scripts/check_layer_boundaries.py` |
| [ADR-0002](ADR-0002-deterministic-lockstep-coordination-engine.md) | Non-overlapping microsecond packet scheduler | Accepted | `tests/test_coordination_engine.py` |
| [ADR-0003](ADR-0003-sense-to-silicon-di-dt-thermal-power-co-pacing.md) | 20-microsecond rack power staggering to stop voltage dips | Accepted | `tests/test_physics_and_verification.py` |
| [ADR-0004](ADR-0004-four-tier-verification-and-adversarial-critic.md) | Four-stage verification and automated fault testing | Accepted | `tests/test_physics_and_verification.py` |
| [ADR-0005](ADR-0005-epistemic-airlock-and-two-room-nda-portal.md) | Strict `Simulated` vs. `Measured` separation and private customer room | Accepted | `tests/test_contracts_and_airlock.py` |
| [ADR-0006](ADR-0006-hardware-offload-rtl-and-chip-factory-handoff.md) | Automatic C firmware, chip circuit files, and chip specification export | Accepted | `tests/test_silicon_emitters.py` |
| [ADR-0007](ADR-0007-shadow-diff-hitl-and-tamper-evident-ledger.md) | Read-only comparison, emergency stop (`409`), and tamper-evident log | Accepted | `tests/test_kernel_and_shadow_diff.py` |
| [ADR-0008](ADR-0008-agentic-surfaces-cli-mcp-and-eval-receipts.md) | Command-line tools, automated agent API, and structured receipts | Accepted | `tests/test_portal_and_mcp.py` |
| [ADR-0009](ADR-0009-pareto-co-optimization-chaos-and-hil-airlock.md) | Speed-vs-power trade-off solver, fault injection, and hardware bridge | Accepted | `tests/test_milestone2_pareto_chaos_hil.py` |
| [ADR-0010](ADR-0010-cluster-scale-out-openapi-and-container-deployment.md) | 64-to-1,024 chip scaling tests, API schema, and container packaging | Accepted | `scripts/export_openapi.py --check` |
| [ADR-0011](ADR-0011-observability-prometheus-metrics-and-release-v1.md) | Live monitoring metrics and three-workload comparison matrix | Accepted | `tests/test_milestone2_pareto_chaos_hil.py` |
| [ADR-0012](ADR-0012-horizon-a-ebpf-10k-fattree-formal-sva-and-12-attack-critic.md) | Stage A: Linux kernel timing, 10,240-chip model, and 12 safety checks | Accepted | `tests/test_horizon_a_v2.py` |
| [ADR-0013](ADR-0013-supernic-axistream-openlane2-ihp-sg13g2.md) | Stage B: 800G network chip top-level design and open foundry files | Accepted | `tests/test_horizon_b_v3.py` |
| [ADR-0014](ADR-0014-coupled-spice-pdn-transient-and-linux-hil-collector.md) | Stage B: 48V/800V electrical circuit simulation (`ngspice`) & Linux collector | Accepted | `tests/test_horizon_b_v3.py` |
| [ADR-0015](ADR-0015-horizon-c-production-cutover-grid-bess-and-dataroom.md) | Stage C: 4-person rollout approvals, 800V battery model & signed ZIP | Accepted | `tests/test_horizon_c_v4.py` |
| [ADR-0016](ADR-0016-horizon-d-metro-optical-rdma.md) | Stage D: 50 km city-wide fiber links | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0017](ADR-0017-horizon-e-constrained-safe-rl-scheduler.md) | Stage E: Adaptive scheduler with zero safety violations | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0018](ADR-0018-horizon-f-cpo-ocs-coscheduling.md) | Stage F: Optical switch and light-link co-timing | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0019](ADR-0019-horizon-g-cxl-pooled-kv-fabric.md) | Stage G: Shared memory pools to lower memory chip cost | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0020](ADR-0020-horizon-h-3dic-thermal-reliability.md) | Stage H: Spreading heat across stacked 3D chips | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0021](ADR-0021-horizon-i-sovereign-isolation.md) | Stage I: Zero timing leakage between separate customers | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0022](ADR-0022-horizon-j-gw-utility-codispatch.md) | Stage J: Sub-second power response for 1 GW electric grids | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0023](ADR-0023-horizon-k-recursive-silicon-evolution.md) | Stage K: Automated next-generation chip updates from field data | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0024](ADR-0024-horizon-l-gpu-spv-financialization.md) | Stage L: Financing and loan coverage model for GPU clusters | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0025](ADR-0025-horizon-m-comatrixbench-open-standard.md) | Stage M: Open 9-part verification standard | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0026](ADR-0026-horizons-n-to-z-planetary-deterministic-compute-os.md) | Stages N–Z: Next-decade light links, storage, robots, proofs & carbon | Accepted | `tests/test_horizons_n_to_z.py` |
| [ADR-0027](ADR-0027-production-hardening-sqlite-wal-security-and-live-e2e.md) | Production hardening: persistent database, strict secrets & browser tests | Accepted | `tests/test_production_e2e.py` |
