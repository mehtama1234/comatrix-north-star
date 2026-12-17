# CoMatrix North Star — Agent & Engineer Repository Guide

Canonical runner-neutral guide for coding agents and engineers working in `comatrix-north-star`.

## Architecture & Orientation

- Portfolio synthesis & CoMatrix.io teardown: [`PORTFOLIO_SYNTHESIS.md`](PORTFOLIO_SYNTHESIS.md)
- North Star vision & invariants: [`NORTH_STAR_VISION.md`](NORTH_STAR_VISION.md)
- 8 Canonical MADR ADRs: [`docs/adr/README.md`](docs/adr/README.md)
- Silicon Startup Factory venture spec: [`ventures/comatrix-coord-nic/venture_spec.json`](ventures/comatrix-coord-nic/venture_spec.json)

## Rules

1. **Strict 6-Layer Downward-Only DAG:**
   - Layer 0: `comatrix_contracts` (zero third-party imports, stdlib only)
   - Layer 1: `comatrix_kernel` (may import Layer 0)
   - Layer 2: `comatrix_engine` (may import Layers 0–1)
   - Layer 3: `comatrix_physics` (may import Layers 0–2)
   - Layer 4: `comatrix_silicon` (may import Layers 0–3)
   - Layer 5: `comatrix_portal`, `comatrix_mcp` (may import Layers 0–4)
   Enforced by `python scripts/check_layer_boundaries.py`.
2. **Epistemic Honesty & Fail-Closed `Measured` Airlock:**
   - Never label simulated, analytical, or emulated outputs as `Measured`.
   - Every pre-silicon / simulation result MUST carry `eligible_for_measured = False`.
3. **Physical Execution Safety:**
   - `physical_execution_authorized` defaults to `False`.
   - Any live cluster cutover must pass `ReleaseEvalGate`, `AdversarialCritic`, and `HitlQueue` RBAC approval.
4. **Zero External Runtime Dependencies:**
   - All `packages/*` runtime code uses Python 3.12 standard library only.

## Validation Commands

```bash
python scripts/check_layer_boundaries.py
python cli/comatrix_cli.py demo
python -m pytest tests -q
```
