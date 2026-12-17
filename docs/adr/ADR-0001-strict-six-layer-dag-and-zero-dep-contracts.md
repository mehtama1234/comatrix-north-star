# ADR-0001: Strict 6-Layer Package DAG & Zero-Dependency `comatrix_contracts`

**In short.** Every fabric coordination configuration is stored as an immutable, SHA-256-fingerprinted `FabricCoordinationGenome v1` inside a zero-dependency Layer-0 contract package. Dependencies across all six layers point strictly downward and are enforced by an AST check in CI.

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Core Architecture & Silicon Systems
- **Enforcing CI Check:** `python scripts/check_layer_boundaries.py` & `tests/test_layer_boundaries.py`

## Context
Coordinating multi-rack GPU clusters spans software schedulers, discrete-event simulators, thermal/PDN physics solvers, hardware RTL/C99 emitters, enterprise governance kernels, and customer-facing web portals. Without strict layer isolation, simulation logic leaks into governance, UI code mutates contracts, and air-gapped lab/NIC hosts break due to heavy third-party dependencies.

This decision directly adapts `ai-hardware-analysis` ADR-001 (`hw_contracts`), `silicon-startup-factory` ADR-001 (6-layer AST isolation), and `mystuff` ADR-0002 (strict package tier DAG).

## Decision
1. Organize all runtime code into a strict 6-layer downward-only DAG under `packages/`:
   - **Layer 0:** `comatrix_contracts` (Python stdlib only; zero imports from higher layers or third-party packages).
   - **Layer 1:** `comatrix_kernel` (audit ledger, policy gate, HITL queue, shadow diff, release gate, SQLite WAL DAG store).
   - **Layer 2:** `comatrix_engine` (deterministic coordination scheduler & cluster simulator).
   - **Layer 3:** `comatrix_physics` (`di/dt` PDN/thermal co-pacer, GPU-SPV FinOps, 4-tier verification pyramid, 7-attack adversarial critic).
   - **Layer 4:** `comatrix_silicon` (SystemVerilog RTL emitter, C99 zero-malloc NIC firmware emitter, `ChipVentureGenome v1` exporter).
   - **Layer 5:** `comatrix_portal`, `comatrix_mcp` (Two-Room HTTP portal, 16:9 deck, JSON-RPC 2.0 MCP server).
2. Anchor every experiment, schedule, and hardware build to an immutable, canonical-JSON SHA-256-fingerprinted `FabricCoordinationGenome v1`.
3. Enforce layer isolation automatically in CI via `scripts/check_layer_boundaries.py` using Python's `ast` module.

## Alternatives Considered
- **Monolithic flat Python package:** Rejected; makes unbundling for SmartNIC hosts, air-gapped clusters, and `silicon-startup-factory` handoff impossible.
- **Pydantic / FastAPI inside Layer 0:** Rejected; breaks zero-dependency portability across air-gapped HPC clusters and minimal CI runners.

## Consequences
- Every package can be audited, tested, and extracted independently.
- Any upward or cyclic import immediately fails CI.

## Verification
- `python scripts/check_layer_boundaries.py`
- `tests/test_layer_boundaries.py`
