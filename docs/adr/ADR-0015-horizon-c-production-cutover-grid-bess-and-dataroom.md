# ADR-0015: Horizon C (`v4.0.0`) — 4-Specialist Canary Cutover, 800V Grid/BESS & Executive Data Room

**In short.** Complete Horizon C of the long-term swarm roadmap: enforce a 4-specialist signed quorum canary cutover state machine with instant auto-rollback, co-orchestrate 800V DC 600 kW rack power smoothing with FERC 2222 / SuperCap CapEx avoidance, and export an HMAC-SHA256-signed Executive & Foundry Data Room.

- **Status:** Accepted
- **Date:** 2026-12-17
- **Deciders:** Production SRE, Energy Systems & Foundry Commercialization
- **Enforcing CI Check:** `tests/test_horizon_c_v4.py`

## Decision
1. **Production Cutover State Machine (`ProductionCutoverOrchestrator`):** Requires all 4 specialist stamps (`network_fabric_architect`, `rack_power_thermal_engineer`, `silicon_smartnic_lead`, `cluster_ops_lead`), zero `HitlQueue` 409 halts, and passing shadow parity + 12-attack critic to advance `SHADOW_ONLY -> CANARY_10PCT -> CANARY_50PCT -> ACTIVE_PACED`. Any PTP drift `> 250 ns` or PDN droop `> 5%` triggers instant rollback to `SHADOW_ONLY` + `HitlQueue` 409 halt.
2. **800V DC 600 kW Grid/BESS Co-Orchestrator (`GridBessCoOrchestrator`):** Quantifies SuperCap shelf CapEx avoided, annual utility demand-charge savings, and FERC 2222 VPP ancillary revenue across 160-rack (10,240-GPU / 96 MW) frontier pods.
3. **HMAC-Signed Executive & Foundry Data Room (`export_executive_data_room()`):** Compiles a self-contained `.zip` archive with SHA-256 file hashes + HMAC-SHA256 manifest spanning executive verification, 10k-GPU scaling, chaos, Grid/BESS FinOps, SuperNIC RTL, SPICE netlists, and OpenLane 2 IHP SG13G2 foundry configs.

## Verification
- `tests/test_horizon_c_v4.py`
- `python cli/comatrix_cli.py data-room --out exports/comatrix_v4_data_room.zip`
