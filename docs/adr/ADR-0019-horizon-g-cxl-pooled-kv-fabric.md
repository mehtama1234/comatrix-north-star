# ADR-0019: Horizon G (`v8.0`) — CXL 3.1 / Ultra-Ethernet Pooled-Memory KV-Cache Fabric

- **Status:** Accepted | **Date:** 2026-12-17 | **Enforcing CI Check:** `tests/test_horizons_d_to_m.py::test_horizon_g_cxl_pooled_kv_fabric`

## Decision
Implement `CxlPooledKvFabric` in Layer 2 (`packages/comatrix_engine/horizons_fabric.py`) modeling deterministic CXL 3.1 / UEC pooled KV-cache across 100k+ GPUs, achieving `~37–40%` HBM CapEx reduction while meeting 128k-context p99 TTFT SLAs (`<= 150 ms`).
