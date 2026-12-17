# ADR-0010: 64-to-1,024 GPU Scale-Out Benchmarking, OpenAPI 3.1.0 & Container Deployment

**In short.** Quantify how uncoordinated ECMP incast degrades super-linearly from 64 to 1,024 GPUs while CoMatrix stays flat, lock the Two-Room HTTP API behind a CI-checked OpenAPI 3.1.0 contract, and package the runtime as a non-root container (`Dockerfile` + `render.yaml`).

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Platform Engineering & Production Readiness
- **Enforcing CI Check:** `python scripts/export_openapi.py --check` & `tests/test_milestone2_pareto_chaos_hil.py`

## Context
Single-size 64-GPU benchmarks do not show hyperscalers how barrier latency behaves as fan-in scales to 256, 512, and 1,024 GPUs. Furthermore, deploying the Two-Room Portal to cloud infrastructure (Render / Kubernetes) requires a reproducible, non-root container image with fail-closed `COMATRIX_NDA_TOKEN` generation and a drift-checked OpenAPI 3.1.0 schema.

## Decision
1. **Scale-Out Sweep (`packages/comatrix_engine/scale_sweep.py`):** Provide `run_scale_sweep()` across `64`, `128`, `256`, `512`, and `1,024` GPUs, surfaced via `comatrix scale` and `GET /api/scale-sweep` and rendered in Step 2 of the Signal Desk workbench.
2. **OpenAPI 3.1.0 Contract (`scripts/export_openapi.py` → `docs/openapi.json`):** Enforce contract freshness via `--check` in CI.
3. **Production Deployment Kit (`Dockerfile`, `render.yaml`, `Makefile`):** Zero-bloat `python:3.12-slim` image running as non-root UID `10001` with `/health` probes and auto-generated `COMATRIX_NDA_TOKEN`.

## Verification
- `python scripts/export_openapi.py --check`
- `python cli/comatrix_cli.py scale`
- `tests/test_milestone2_pareto_chaos_hil.py`
