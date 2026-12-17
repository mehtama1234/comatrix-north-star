# ADR-0008: Agentic Surfaces: Unified CLI, JSON-RPC 2.0 MCP & 3-Channel `EvalReceipt`

**In short.** Expose the entire CoMatrix North Star lifecycle (`DEFINE -> EVALUATE -> CERTIFY -> MONITOR -> IMPROVE`) through a zero-dependency CLI, a JSON-RPC 2.0 MCP server for coding/ops agents, and 3-channel `EvalReceipt` records compatible with `mystuff`.

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Agentic Platform & Developer Experience
- **Enforcing CI Check:** `tests/test_portal_and_mcp.py`

## Context
Consistent with `mystuff` (ADR-0007, ADR-0018) and `ai-hardware-analysis` (ADR-006), both human engineers and autonomous AI agents need typed, scriptable, non-flaky interfaces to propose fabric genomes, run 4-tier verification, inspect physics/FinOps tradeoffs, and export hardware artifacts.

## Decision
1. **3-Channel `EvalReceipt` (`packages/comatrix_contracts/receipts.py`):** Every verification run emits a structured receipt capturing:
   - Channel 1: **Deterministic Metrics** (MFU uplift, barrier reduction, p99 tail, queue depth, `di/dt` droop)
   - Channel 2: **Physics & Safety Verdicts** (4-tier status + 7-attack Adversarial Critic results)
   - Channel 3: **Provenance & Epistemic Metadata** (genome SHA-256, evidence label, `eligible_for_measured`, audit hash)
2. **Unified CLI (`cli/comatrix_cli.py`):** Commands `demo`, `verify`, `emit-hardware`, `promote-measured`, `serve`, and `mcp`.
3. **JSON-RPC 2.0 MCP Server (`packages/comatrix_mcp/server.py`):** Exposes 8 tools (`simulate_cluster`, `verify_genome`, `check_physics_guard`, `emit_hardware_bundle`, `run_shadow_diff`, `request_hitl_cutover`, `verify_audit_ledger`, `promote_measured_airlock`) and 3 read-only resources (`comatrix://vision`, `comatrix://adrs`, `comatrix://venture-spec`).

## Alternatives Considered
- **Ad-hoc shell scripts without typed receipts:** Rejected; breaks agent composability and regression benchmarking.

## Consequences
- Any MCP-capable agent (Antigravity, Claude Code, Codex, `mystuff` runners) can autonomously drive the full Sense-to-Fabric-to-Silicon optimization loop while remaining strictly bounded by Layer-0 contracts and the Adversarial Critic.

## Verification
- `tests/test_portal_and_mcp.py`
