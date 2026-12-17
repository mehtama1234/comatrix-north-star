# ADR-0011: Prometheus Observability, Multi-Workload Matrix & v1.0.0 Release Standard

**In short.** Expose standard Prometheus `/metrics` gauges for barrier latency, queue depth, 48V PDN droop, audit-ledger integrity, and HITL halt state, alongside a `/api/workloads` 3-workload comparison matrix and `v1.0.0` release lock.

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** SRE, Observability & Release Engineering
- **Enforcing CI Check:** `tests/test_milestone2_pareto_chaos_hil.py` & `scripts/export_openapi.py --check`

## Context
Consistent with `mystuff` ADR-0017 and `gridcompute-os`, production AI cluster control planes must expose scrapeable Prometheus metrics so SREs can alert immediately on `comatrix_hitl_halted == 1`, `comatrix_audit_ledger_valid == 0`, or `comatrix_pdn_droop_pct > 5.0`.

## Decision
1. Serve `GET /metrics` (`text/plain; version=0.0.4`) emitting gauges for `comatrix_barrier_us`, `comatrix_max_queue_depth`, `comatrix_pdn_droop_pct`, `comatrix_audit_ledger_valid`, `comatrix_hitl_halted`, and `comatrix_physical_execution_authorized`.
2. Serve `GET /api/workloads` returning side-by-side results across AllReduce, MoE All-to-All, and Disaggregated KV-Cache, paired with instant workload switcher pills in Step 1 of the Signal Desk UI.
3. Freeze the 6-layer DAG, 11 MADR ADRs, OpenAPI 3.1.0 contract, and 19+ automated tests as **`v1.0.0`**.

## Verification
- `tests/test_milestone2_pareto_chaos_hil.py::test_prometheus_metrics_and_workloads_matrix`
- `python scripts/export_openapi.py --check`
