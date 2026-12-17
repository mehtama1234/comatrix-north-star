# Canonical Architecture Decision Records (ADRs)

This directory contains the **8 canonical active MADR Architecture Decision Records** governing the **CoMatrix North Star** end-to-end platform.

## MADR Standard

Every ADR declares:
- **Status** (`Accepted` / `Superseded` / `Deprecated`)
- **Date** (`YYYY-MM-DD`)
- **Deciders**
- **Enforcing CI Check** (exact script or pytest test)
- **Context**, **Decision**, **Alternatives Considered**, **Consequences**, and **Verification**

## Active ADR Index

| ADR | Title | Status | Enforcing CI Check |
| --- | --- | --- | --- |
| [ADR-0001](ADR-0001-strict-six-layer-dag-and-zero-dep-contracts.md) | Strict 6-Layer Package DAG & Zero-Dependency `comatrix_contracts` | Accepted | `scripts/check_layer_boundaries.py` |
| [ADR-0002](ADR-0002-deterministic-lockstep-coordination-engine.md) | Deterministic Lockstep GPU Fabric Coordination Engine | Accepted | `tests/test_coordination_engine.py` |
| [ADR-0003](ADR-0003-sense-to-silicon-di-dt-thermal-power-co-pacing.md) | Sense-to-Silicon `di/dt` PDN Droop & Rack Thermal Co-Pacing | Accepted | `tests/test_physics_and_verification.py` |
| [ADR-0004](ADR-0004-four-tier-verification-and-adversarial-critic.md) | Four-Tier Verification Pyramid & 7-Attack Adversarial Critic Gate | Accepted | `tests/test_physics_and_verification.py` |
| [ADR-0005](ADR-0005-epistemic-airlock-and-two-room-nda-portal.md) | Fail-Closed `Measured` Airlock & Two-Room Public/NDA Customer Portal | Accepted | `tests/test_contracts_and_airlock.py` |
| [ADR-0006](ADR-0006-hardware-offload-rtl-and-chip-factory-handoff.md) | Hardware Pacer RTL/C99 Emitters & Silicon Startup Factory Handoff | Accepted | `tests/test_silicon_emitters.py` |
| [ADR-0007](ADR-0007-shadow-diff-hitl-and-tamper-evident-ledger.md) | Shadow-Diff Parity, HITL 409 Halt Guards & Hash-Chained Audit Ledger | Accepted | `tests/test_kernel_and_shadow_diff.py` |
| [ADR-0008](ADR-0008-agentic-surfaces-cli-mcp-and-eval-receipts.md) | Agentic Surfaces: Unified CLI, JSON-RPC 2.0 MCP & 3-Channel `EvalReceipt` | Accepted | `tests/test_portal_and_mcp.py` |
| [ADR-0009](ADR-0009-pareto-co-optimization-chaos-and-hil-airlock.md) | Autonomous Pareto Co-Optimization, Tier-D Chaos & HIL Airlock Bridge | Accepted | `tests/test_milestone2_pareto_chaos_hil.py` |
| [ADR-0010](ADR-0010-cluster-scale-out-openapi-and-container-deployment.md) | 64-to-1,024 GPU Scale-Out Benchmarking, OpenAPI 3.1.0 & Container Deployment | Accepted | `scripts/export_openapi.py --check` |
| [ADR-0011](ADR-0011-observability-prometheus-metrics-and-release-v1.md) | Prometheus Observability, Multi-Workload Matrix & v1.0.0 Release Standard | Accepted | `tests/test_milestone2_pareto_chaos_hil.py` |
| [ADR-0012](ADR-0012-horizon-a-ebpf-10k-fattree-formal-sva-and-12-attack-critic.md) | Horizon A (`v2.0.0`): Linux eBPF EDT, 10,240-GPU Fat-Tree, Formal SVA & 12-Attack Critic | Accepted | `tests/test_horizon_a_v2.py` |
| [ADR-0013](ADR-0013-supernic-axistream-openlane2-ihp-sg13g2.md) | 400G/800G AXI-Stream SuperNIC Top, CSR Map & OpenLane 2 IHP SG13G2 Flow | Accepted | `tests/test_horizon_b_v3.py` |
| [ADR-0014](ADR-0014-coupled-spice-pdn-transient-and-linux-hil-collector.md) | Coupled 48V/800V SPICE PDN Transient Solver & Linux HIL Collector | Accepted | `tests/test_horizon_b_v3.py` |
| [ADR-0015](ADR-0015-horizon-c-production-cutover-grid-bess-and-dataroom.md) | Horizon C (`v4.0.0`): 4-Specialist Canary Cutover, 800V Grid/BESS & Executive Data Room | Accepted | `tests/test_horizon_c_v4.py` |
| [ADR-0016](ADR-0016-horizon-d-metro-optical-rdma.md) | Horizon D (`v5.0`): Metro & Wide-Area Deterministic Optical RDMA | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0017](ADR-0017-horizon-e-constrained-safe-rl-scheduler.md) | Horizon E (`v6.0`): Constrained Safe Continual-RL Fabric Scheduler | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0018](ADR-0018-horizon-f-cpo-ocs-coscheduling.md) | Horizon F (`v7.0`): Co-Packaged Optics (CPO) & OCS Co-Scheduling | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0019](ADR-0019-horizon-g-cxl-pooled-kv-fabric.md) | Horizon G (`v8.0`): CXL 3.1 / Ultra-Ethernet Pooled-Memory KV-Cache Fabric | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0020](ADR-0020-horizon-h-3dic-thermal-reliability.md) | Horizon H (`v9.0`): 3D-IC Thermal & Reliability-Aware Traffic Shaping | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0021](ADR-0021-horizon-i-sovereign-isolation.md) | Horizon I (`v10.0`): Sovereign Multi-Tenant & Timing-Side-Channel-Free Fabric | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0022](ADR-0022-horizon-j-gw-utility-codispatch.md) | Horizon J (`v11.0`): GW-Scale Utility Electron-FLOP Co-Dispatch | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0023](ADR-0023-horizon-k-recursive-silicon-evolution.md) | Horizon K (`v12.0`): Self-Driving Fab-to-Rack Recursive Silicon Evolution | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0024](ADR-0024-horizon-l-gpu-spv-financialization.md) | Horizon L (`v13.0`): SLA-Backed GPU-SPV Financialization & Compute Derivatives | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0025](ADR-0025-horizon-m-comatrixbench-open-standard.md) | Horizon M (`v14.0`): Open Deterministic Compute Standard (`ComatrixBench`) | Accepted | `tests/test_horizons_d_to_m.py` |
| [ADR-0026](ADR-0026-horizons-n-to-z-planetary-deterministic-compute-os.md) | Horizons N → Z (`v15.0–v27.0`): Full 26-Horizon Planetary Deterministic Compute OS | Accepted | `tests/test_horizons_n_to_z.py` |
| [ADR-0027](ADR-0027-production-hardening-sqlite-wal-security-and-live-e2e.md) | Production Hardening: SQLite WAL, Fail-Closed Security & Live TCP/Browser E2E | Accepted | `tests/test_production_e2e.py` |
